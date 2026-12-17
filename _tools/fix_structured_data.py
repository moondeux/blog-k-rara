# -*- coding: utf-8 -*-
"""構造化データの修正(全ページ)。new_post.py からも fix_page() を使う。

1. 記事の JSON-LD (Article) を作り直す
   - 旧 WordPress が description に HTML(AddThis)を混ぜて JSON が壊れていた
   - "@type": "Article " の余分な空白
2. パンくず: 廃止された data-vocabulary.org を schema.org BreadcrumbList(microdata)に置換
3. og:description に混ざった HTML を meta description に置換

使い方: python -I _tools/fix_structured_data.py SITE_DIR
"""
import html as htmlmod
import json
import re
import sys
from pathlib import Path

LD_RE = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
BC_RE = re.compile(r'<ul class="breadcrumb__list">(.*?)</ul>', re.S)


def _meta(h, name):
    m = re.search(r'<meta name="%s" content="([^"]*)"' % name, h)
    return m.group(1) if m else ""


def _field(block, key):
    m = re.search(r'"%s"\s*:\s*"([^"]*)"' % re.escape(key), block)
    return m.group(1) if m else None


def fix_ld(h):
    m = LD_RE.search(h)
    if not m:
        return h
    block = m.group(2)
    if '"Article' not in block:
        return h
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    title = re.search(r'<h1[^>]*>([^<]+)</h1>', h)
    img = re.search(r'"image"\s*:\s*\{.*?"url"\s*:\s*"([^"]+)".*?"height"\s*:\s*"(\d+)".*?"width"\s*:\s*"(\d+)"', block, re.S)
    data = {
        "@context": "https://schema.org",
        "@type": "Article",
        "mainEntityOfPage": {"@type": "WebPage", "@id": canon.group(1) if canon else _field(block, "@id")},
        "headline": htmlmod.unescape(title.group(1).strip()) if title else _field(block, "headline"),
        "description": htmlmod.unescape(_meta(h, "description")),
        "datePublished": _field(block, "datePublished"),
        "dateModified": _field(block, "dateModified") or _field(block, "datePublished"),
        "author": {"@type": "Organization", "name": "ケイララ", "url": "https://www.k-rara.com/"},
        "publisher": {
            "@type": "Organization",
            "name": "簡単DIYリフォームのケイララ",
            "logo": {"@type": "ImageObject",
                     "url": "https://blog.k-rara.com/wp-content/uploads/2018/05/logo_blog_680x80.png",
                     "width": 680, "height": 80},
        },
    }
    if img:
        data["image"] = {"@type": "ImageObject", "url": img.group(1),
                         "height": int(img.group(2)), "width": int(img.group(3))}
    data = {k: v for k, v in data.items() if v}
    body = "\n" + json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n"
    return h[:m.start(2)] + body + h[m.end(2):]


def fix_breadcrumb(h):
    def repl(m):
        inner = m.group(1)
        pos = [0]

        def li(mm):
            pos[0] += 1
            href, label_html = mm.group(1), mm.group(2)
            label_html = re.sub(r'\s*itemprop="title"', '', label_html)
            label_html = re.sub(r'<span([^>]*)>', r'<span\1 itemprop="name">', label_html, 1)
            return ('<li class="breadcrumb__item" itemprop="itemListElement" itemscope itemtype="https://schema.org/ListItem">'
                    f'<a href="{href}" itemprop="item">{label_html}</a>'
                    f'<meta itemprop="position" content="{pos[0]}"></li>')
        inner2 = re.sub(
            r'<li class="breadcrumb__item" itemscope itemtype="http://data-vocabulary\.org/Breadcrumb">'
            r'<a href="([^"]+)" itemprop="url">(.*?)</a></li>', li, inner, flags=re.S)
        return '<ul class="breadcrumb__list" itemscope itemtype="https://schema.org/BreadcrumbList">' + inner2 + '</ul>'
    if "data-vocabulary.org/Breadcrumb" not in h:
        return h
    return BC_RE.sub(repl, h, count=1)


def fix_og(h):
    desc = _meta(h, "description")
    return re.sub(r'<meta property="og:description" content="<div class=".*?" />',
                  lambda m: f'<meta property="og:description" content="{desc}" />' if desc else m.group(0),
                  h, count=1, flags=re.S)


def set_article_ld(h, date_iso, image_url):
    """新規記事用: JSON-LD の見出し・説明・日付・画像をこのページのものにする。"""
    h = fix_ld(h)
    m = LD_RE.search(h)
    if not m:
        return h
    data = json.loads(m.group(2))
    title = re.search(r'<h1[^>]*>([^<]+)</h1>', h)
    if title:
        data["headline"] = htmlmod.unescape(title.group(1).strip())
    data["description"] = htmlmod.unescape(_meta(h, "description"))
    data["datePublished"] = data["dateModified"] = date_iso
    data["image"] = {"@type": "ImageObject", "url": image_url}
    body = "\n" + json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n"
    return h[:m.start(2)] + body + h[m.end(2):]


def fix_page(h):
    return fix_og(fix_breadcrumb(fix_ld(h)))


if __name__ == "__main__":
    site = Path(sys.argv[1])
    n = 0
    for f in site.rglob("*.html"):
        if ".git" in f.parts:
            continue
        h = f.read_text(encoding="utf-8")
        h2 = fix_page(h)
        if h2 != h:
            f.write_text(h2, encoding="utf-8")
            n += 1
    print("fixed", n)
