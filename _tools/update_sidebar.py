# -*- coding: utf-8 -*-
"""サイドバー「最新の記事はコチラ」を全ページで最新5記事に作り直す。

記事は JSON-LD(Article)の datePublished・headline・image から集める。
new_post.py の最後に自動で呼ばれる。手動: python -I _tools/update_sidebar.py SITE_DIR
"""
import html as htmlmod
import json
import re
import sys
from pathlib import Path

LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
OL_RE = re.compile(r'(<h2 class="heading heading-widget">最新の記事はコチラ</h2>\s*<ol class="imgListWidget">)(.*?)(</ol>)', re.S)


def collect(site):
    posts = []
    for f in site.glob("*/index.html"):
        h = f.read_text(encoding="utf-8")
        m = LD_RE.search(h)
        if not m:
            continue
        try:
            d = json.loads(m.group(1))
        except Exception:
            continue
        if d.get("@type") != "Article" or not d.get("datePublished"):
            continue
        url = d.get("mainEntityOfPage", {}).get("@id") or f"https://www.k-rara.com/blog/{f.parent.name}/"
        img = (d.get("image") or {}).get("url", "")
        posts.append((d["datePublished"][:19], url, d.get("headline", ""), img))
    posts.sort(reverse=True)
    return posts


def build(posts, n=5):
    items = []
    for date, url, title, img in posts[:n]:
        t = htmlmod.escape(title, quote=True)
        items.append(f'''
              <li class="imgListWidget__item">
                <a class="imgListWidget__borderBox" href="{url}" title="{t}"><span>
                                  <img width="150" height="150" src="{img}" class="attachment-thumbnail size-thumbnail wp-post-image" alt="{t}" loading="lazy" style="object-fit:cover" />                                </span></a>
                <h3 class="imgListWidget__title">
                  <a href="{url}">{htmlmod.escape(title)}</a>
                  <span class="post-date">{date[:10].replace('-', '.')}</span>                </h3>
              </li>''')
    return "".join(items) + "\n                          "


def update_all(site):
    site = Path(site)
    inner = build(collect(site))
    n = 0
    for f in site.rglob("*.html"):
        if ".git" in f.parts:
            continue
        h = f.read_text(encoding="utf-8")
        h2 = OL_RE.sub(lambda m: m.group(1) + inner + m.group(3), h, count=1)
        if h2 != h:
            f.write_text(h2, encoding="utf-8")
            n += 1
    return n


if __name__ == "__main__":
    print("updated", update_all(sys.argv[1]))
