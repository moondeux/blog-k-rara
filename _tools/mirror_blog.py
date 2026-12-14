"""Mirror blog.k-rara.com (WordPress) into a static folder for GitHub Pages.
Usage: python -I mirror_blog.py OUTDIR
"""
import sys, os, re, json, time, threading, queue, urllib.request, urllib.parse, html

OUT = sys.argv[1]
ORIGIN = "http://blog.k-rara.com"
UA = "Mozilla/5.0 (static-mirror)"
HOST_RE = re.compile(r'(?:https?:)?//(?:blog\.k-rara\.com|www\.k-rara\.com/blog|k-rara\.com/blog)(?=[/"\'\s?#)]|$)')

seen = set()
q = queue.Queue()
lock = threading.Lock()
stats = {"html": 0, "asset": 0, "err": 0, "bytes": 0}
errors = []

def norm(u):
    """Return site-relative path (no query) if u belongs to the blog, else None."""
    u = html.unescape(u.strip())
    if u.startswith("//"):
        u = "http:" + u
    m = re.match(r'https?://(blog\.k-rara\.com|www\.k-rara\.com/blog|k-rara\.com/blog)(/[^#]*)?$', u)
    if not m:
        return None
    path = m.group(2) or "/"
    if "?" in path:
        p, qs = path.split("?", 1)
        # keep asset paths (drop ?ver=), skip query pages
        if re.search(r'\.[a-zA-Z0-9]{2,5}$', p):
            path = p
        else:
            return None
    path = urllib.parse.unquote(path)
    if re.search(r'/(wp-admin|wp-login\.php|xmlrpc\.php|wp-json|feed|comments/feed|trackback|wp-comments-post\.php)(/|$)', path):
        return None
    if path.endswith("/feed/") or "/embed/" in path:
        return None
    return path

def enqueue(path):
    with lock:
        if path in seen:
            return
        seen.add(path)
    q.put(path)

def local_file(path):
    p = path.lstrip("/")
    if p == "" or p.endswith("/"):
        p += "index.html"
    elif not re.search(r'\.[a-zA-Z0-9]{1,5}$', os.path.basename(p)):
        p += "/index.html"
    return os.path.join(OUT, *p.split("/"))

def fetch(path):
    url = ORIGIN + urllib.parse.quote(path, safe="/%:@&=+$,;~-._")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.headers.get("Content-Type", ""), r.read(), r.geturl()
        except urllib.error.HTTPError as e:
            return e.code, "", b"", url
        except Exception as e:
            err = e
            time.sleep(2 + attempt * 3)
    raise err

LINK_RE = re.compile(r'(?:href|src|data-src|content)\s*=\s*["\']([^"\']+)["\']', re.I)
SRCSET_RE = re.compile(r'srcset\s*=\s*["\']([^"\']+)["\']', re.I)
CSSURL_RE = re.compile(r'url\(\s*["\']?([^"\')]+)["\']?\s*\)', re.I)

def discover(text, base_path, is_css=False):
    found = []
    if is_css:
        for u in CSSURL_RE.findall(text):
            if u.startswith("data:"):
                continue
            if not re.match(r'(https?:)?//', u):
                u = urllib.parse.urljoin(ORIGIN + base_path, u)
            found.append(u)
    else:
        found += LINK_RE.findall(text)
        for ss in SRCSET_RE.findall(text):
            found += [part.strip().split(" ")[0] for part in ss.split(",") if part.strip()]
        for u in CSSURL_RE.findall(text):
            found.append(u)
    for u in found:
        if u.startswith("/") and not u.startswith("//"):
            u = ORIGIN + u
        p = norm(u)
        if p:
            enqueue(p)

def rewrite(text):
    # all blog URLs -> https; keep www.k-rara.com/blog links (shop proxy) but force https
    text = re.sub(r'http://blog\.k-rara\.com', 'https://blog.k-rara.com', text)
    text = re.sub(r'(?<![:/\w])//blog\.k-rara\.com', 'https://blog.k-rara.com', text)
    text = re.sub(r'http://(www\.)?k-rara\.com', r'https://\1k-rara.com', text)
    return text

def worker():
    while True:
        path = q.get()
        try:
            status, ctype, body, final = fetch(path)
            if status != 200:
                with lock:
                    stats["err"] += 1
                    errors.append(f"{status} {path}")
                continue
            fp = local_file(path)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            if "text/html" in ctype:
                t = body.decode("utf-8", "replace")
                discover(t, path)
                body = rewrite(t).encode("utf-8")
                k = "html"
            elif "css" in ctype or path.endswith(".css"):
                t = body.decode("utf-8", "replace")
                discover(t, path, is_css=True)
                body = rewrite(t).encode("utf-8")
                k = "asset"
            elif "javascript" in ctype or path.endswith(".js"):
                body = rewrite(body.decode("utf-8", "replace")).encode("utf-8")
                k = "asset"
            else:
                k = "asset"
            with open(fp, "wb") as f:
                f.write(body)
            with lock:
                stats[k] += 1
                stats["bytes"] += len(body)
                n = stats["html"] + stats["asset"]
                if n % 200 == 0:
                    print(f"[{time.strftime('%H:%M:%S')}] html={stats['html']} asset={stats['asset']} err={stats['err']} MB={stats['bytes']/1e6:.1f} queue={q.qsize()}", flush=True)
        except Exception as e:
            with lock:
                stats["err"] += 1
                errors.append(f"EXC {path} {e}")
        finally:
            q.task_done()

def seed_from_api():
    for kind in ("posts", "pages", "categories", "tags"):
        page = 1
        while True:
            url = f"{ORIGIN}/wp-json/wp/v2/{kind}?per_page=100&page={page}&_fields=link"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                    items = json.loads(r.read())
            except Exception:
                break
            if not items:
                break
            for it in items:
                p = norm(it["link"])
                if p:
                    enqueue(p)
            page += 1

def main():
    os.makedirs(OUT, exist_ok=True)
    for p in ("/", "/robots.txt", "/sitemap.xml"):
        enqueue(p)
    seed_from_api()
    print(f"seeded {len(seen)} urls", flush=True)
    for _ in range(4):
        threading.Thread(target=worker, daemon=True).start()
    q.join()
    with open(os.path.join(OUT, "CNAME"), "w") as f:
        f.write("blog.k-rara.com\n")
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    with open(os.path.join(os.path.dirname(OUT.rstrip("\\/")), "mirror_errors.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(errors))
    print(f"DONE html={stats['html']} asset={stats['asset']} err={stats['err']} MB={stats['bytes']/1e6:.1f}", flush=True)

main()
