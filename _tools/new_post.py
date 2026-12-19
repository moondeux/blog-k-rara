# -*- coding: utf-8 -*-
"""新しい記事ページを既存記事(winter-insulation-diy)をひな形にして作る。

使い方: python -I _tools/new_post.py SITE_DIR POSTS_JSON
POSTS_JSON: [{slug,title,description,keywords,date(YYYY.MM.DD),iso,cat,eyecatch,excerpt,body_html}]
- 記事ページ SITE_DIR/<slug>/index.html を作る
- トップ(index.html)とカテゴリ1ページ目の先頭にカードを足す
- sitemap.xml に URL を足す
"""
import importlib.util, json, re, sys, urllib.parse
_spec = importlib.util.spec_from_file_location("fsd", str(__import__("pathlib").Path(__file__).with_name("fix_structured_data.py")))
fsd = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fsd)
from pathlib import Path

site = Path(sys.argv[1])
posts = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))

CATS = {
    "window-diy": ("窓をDIY", "loyalblue"),
    "wall-diy": ("壁をDIY", "winered"),
    "floor-diy": ("床をDIY", "brown"),
}
TPL_SLUG = "winter-insulation-diy"
TPL_H1 = "冬こそ断熱DIYしよう！自分で簡単に出来る壁の断熱リフォームをご紹介します"
TPL_TITLE = "冬こそ断熱DIY！自分で簡単に出来る壁の断熱リフォーム材をご紹介！"
tpl = (site / TPL_SLUG / "index.html").read_text(encoding="utf-8")


def q(s):
    return urllib.parse.quote(s, safe="")


def outline(body):
    heads = re.findall(r"<h2>(.*?)</h2>", body)
    items = "".join(
        f'<li class="outline__item"><a class="outline__link" href="#outline__{i}"><span class="outline__number">{i}.</span> {h}</a></li>'
        for i, h in enumerate(heads, 1))
    n = iter(range(1, 100))
    body2 = re.sub(r"<h2>", lambda m: f'<h2 id="outline__{next(n)}">', body)
    box = ('\n\t\t<div class="outline">\n\t\t  <span class="outline__title">目次</span>\n'
           '\t\t  <input class="outline__toggle" id="outline__toggle" type="checkbox" checked>\n'
           '\t\t  <label class="outline__switch" for="outline__toggle"></label>\n'
           f'\t\t  <ul class="outline__list outline__list-2">{items}</ul>\n\t\t</div>')
    # 目次は最初の h2 の直前に入れる
    i = body2.find('<h2 id="outline__1">')
    return body2[:i] + box + body2[i:]


def make_page(p):
    catname, color = CATS[p["cat"]]
    h = tpl
    # head の不要リンク(WP API / AMP)
    h = "\n".join(l for l in h.split("\n")
                  if "wp-json" not in l and "amphtml" not in l)
    # 本文差し替え
    a = h.index("<p>こんにちは、ケイララです。</p>")
    b = h.index('<div class="cresta-box-class">')
    h = h[:a] + outline(p["body_html"]) + "\n" + h[b:]
    # タイトル類
    h = h.replace(q(TPL_H1), q(p["title"])).replace(TPL_H1, p["title"])
    h = h.replace(TPL_TITLE, p["title"])
    # 説明・キーワード・OGP
    h = re.sub(r'<meta name="description" content="[^"]*">',
               f'<meta name="description" content="{p["description"]}">', h, 1)
    h = re.sub(r'<meta name="keywords" content="[^"]*">',
               f'<meta name="keywords" content="{p["keywords"]}">', h, 1)
    h = re.sub(r'<meta property="og:description" content=".*?" />',
               f'<meta property="og:description" content="{p["description"]}" />', h, 1)
    h = h.replace("https://blog.k-rara.com/wp-content/uploads/2019/01/i-1.jpg", p["eyecatch"])
    # 日付(公開日のみ)・タグ削除
    h = h.replace('<li class="dateList__item icon-calendar">2019.01.10</li>',
                  f'<li class="dateList__item icon-calendar">{p["date"]}</li>')
    h = re.sub(r'\s*<li class="dateList__item icon-loop2">2019\.01\.08</li>', "", h, 1)
    h = re.sub(r'<li class="dateList__item icon-tag">.*?</ul>', "</ul>", h, 1, flags=re.S)
    # カテゴリ
    if p["cat"] != "wall-diy":
        h = h.replace('<a class="hc-winered" href="https://www.k-rara.com/blog/category/wall-diy/" rel="category">壁をDIY</a>',
                      f'<a class="hc-{color}" href="https://www.k-rara.com/blog/category/{p["cat"]}/" rel="category">{catname}</a>')
        h = h.replace('<a href="https://www.k-rara.com/blog/category/wall-diy/" itemprop="url"><span itemprop="title">壁をDIY</span>',
                      f'<a href="https://www.k-rara.com/blog/category/{p["cat"]}/" itemprop="url"><span itemprop="title">{catname}</span>')
    # 最後に slug (共有ボタン URL なども含む)
    h = h.replace(TPL_SLUG, p["slug"])
    h = fsd.set_article_ld(fsd.fix_page(h), p["iso"], p["eyecatch"])
    out = site / p["slug"] / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(h, encoding="utf-8")


def card(p, home):
    catname, color = CATS[p["cat"]]
    u = f'https://www.k-rara.com/blog/{p["slug"]}/'
    cls = "at-above-post-homepage" if home else "at-above-post-cat-page"
    return f'''<article class="archiveItem
	        ">

        <div class="eyecatch eyecatch-archive">
                    <span class="eyecatch__cat bgc-{color} u-txtShdw"><a href="https://www.k-rara.com/blog/category/{p["cat"]}/" rel="category tag">{catname}</a></span>
          <a href="{u}"><img width="640" height="410" src="{p["eyecatch"]}" class="attachment-icatch size-icatch wp-post-image" alt="{p["title"]}" loading="lazy" style="object-fit:cover;aspect-ratio:640/410" /></a>
        </div>

                <ul class="dateList dateList-archive">
                    <li class="dateList__item icon-calendar">{p["date"]}</li>
                  </ul>

        <h2 class="heading heading-archive">
          <a class=" hc-{color}" href="{u}">{p["title"]}</a>
        </h2>

        <p class="archiveItem__text">
		  <div class="{cls} addthis_tool" data-url="{u}"></div>{p["excerpt"]} [&hellip;]
        </p>

        <div class="btn btn-right">
          <a class="btn__link" href="{u}">続きを読む</a>
        </div>

      </article>
		  		  			                  '''


def add_cards(path, ps, home):
    f = site / path
    h = f.read_text(encoding="utf-8")
    i = h.index('<article class="archiveItem')
    h = h[:i] + "".join(card(p, home) for p in ps) + h[i:]
    f.write_text(h, encoding="utf-8")


for p in posts:
    make_page(p)
# 新しい順に並べる(リストの先頭が一番上)
add_cards("index.html", posts, True)
for c in CATS:
    ps = [p for p in posts if p["cat"] == c]
    if ps:
        add_cards(f"category/{c}/index.html", ps, False)

sm = site / "sitemap.xml"
s = sm.read_text(encoding="utf-8")
entries = "".join(
    f'\t<url>\n\t\t<loc><![CDATA[https://www.k-rara.com/blog/{p["slug"]}/]]></loc>\n'
    f'\t\t<lastmod><![CDATA[{p["iso"]}]]></lastmod>\n'
    f'\t\t<changefreq><![CDATA[weekly]]></changefreq>\n\t\t<priority><![CDATA[0.7]]></priority>\n\t</url>\n'
    for p in posts)
i = s.index("\t<url>")
s = s[:i] + entries + s[i:]
sm.write_text(s, encoding="utf-8")
print("ok", [p["slug"] for p in posts])

# 月別・日別・年別アーカイブとサイドバーのアーカイブ・カレンダーを更新
_spec3 = importlib.util.spec_from_file_location("uar", str(Path(__file__).with_name("update_archive.py")))
uar = importlib.util.module_from_spec(_spec3); _spec3.loader.exec_module(uar)
print("archive", uar.update_all(site))

# サイドバー「最新の記事はコチラ」を全ページ更新
_spec2 = importlib.util.spec_from_file_location("usb", str(Path(__file__).with_name("update_sidebar.py")))
usb = importlib.util.module_from_spec(_spec2); _spec2.loader.exec_module(usb)
print("sidebar", usb.update_all(site))
