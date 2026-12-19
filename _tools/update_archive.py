# -*- coding: utf-8 -*-
"""2026年以降の記事について、月別・年別・日別アーカイブページと
サイドバーの「アーカイブ」「カレンダー」を作り直す。

- 記事は JSON-LD(Article)の datePublished から集める
- 記事カードは index.html / category/*/index.html の <article class="archiveItem"> から取る
- ページの型は 2019/01/index.html(旧 WordPress の月別アーカイブ)
new_post.py の最後に自動で呼ばれる。手動: python -I _tools/update_archive.py SITE_DIR
"""
import calendar
import json
import re
import sys
from pathlib import Path

MIN_YEAR = 2026
BASE = "https://www.k-rara.com/blog/"
LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
CARD_RE = re.compile(r'<article class="archiveItem.*?</article>', re.S)
CAL_RE = re.compile(r'<table id="wp-calendar".*?</nav>', re.S)
ARC_RE = re.compile(r'(<h2 class="heading heading-widget">アーカイブ</h2>\s*<ul>\n)(.*?)(\t*</ul>)', re.S)
NEW_LI_RE = re.compile(r"\t*<li><a href='%s(?:202[6-9]|20[3-9]\d)/\d{2}/'>[^<]*</a></li>\n" % re.escape(BASE))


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
        if d.get("@type") != "Article":
            continue
        dp = d.get("datePublished", "")
        if len(dp) < 10 or int(dp[:4]) < MIN_YEAR:
            continue
        posts.append({"dt": dp[:19], "y": int(dp[:4]), "m": int(dp[5:7]), "d": int(dp[8:10]),
                      "slug": f.parent.name})
    posts.sort(key=lambda p: (p["dt"], p["slug"]), reverse=True)
    return posts


def collect_cards(site):
    cards = {}
    for f in [site / "index.html"] + sorted(site.glob("category/*/index.html")):
        if not f.exists():
            continue
        for c in CARD_RE.findall(f.read_text(encoding="utf-8")):
            m = re.search(r'href="%s([a-z0-9-]+)/"' % re.escape(BASE), c.split('class="eyecatch__cat')[-1])
            if m and m.group(1) not in cards:
                cards[m.group(1)] = c
    return cards


def month_url(y, m):
    return f"{BASE}{y}/{m:02d}/"


def build_calendar(y, m, posts, old_prev):
    days = {p["d"] for p in posts if p["y"] == y and p["m"] == m}
    months = sorted({(p["y"], p["m"]) for p in posts})
    prev = [x for x in months if x < (y, m)]
    nxt = [x for x in months if x > (y, m)]
    rows = []
    for week in calendar.Calendar(firstweekday=0).monthdayscalendar(y, m):
        cells, pad = [], 0
        for d in week:
            if d == 0:
                pad += 1
                continue
            if pad:
                cells.append(f'<td colspan="{pad}" class="pad">&nbsp;</td>')
                pad = 0
            if d in days:
                cells.append(f'<td><a href="{BASE}{y}/{m:02d}/{d:02d}/" aria-label="{y}年{m}月{d}日 に投稿を公開">{d}</a></td>')
            else:
                cells.append(f"<td>{d}</td>")
        if pad:
            cells.append(f'<td class="pad" colspan="{pad}">&nbsp;</td>')
        rows.append("\t<tr>\n\t\t" + "".join(cells) + "\n\t</tr>")
    th = "".join(f'\t\t<th scope="col" title="{t}曜日">{t}</th>\n' for t in "月火水木金土日")
    if prev:
        py, pm = prev[-1]
        prev_html = f'<a href="{month_url(py, pm)}">&laquo; {pm}月</a>'
    else:
        prev_html = old_prev
    next_html = f'<a href="{month_url(*nxt[0])}">{nxt[0][1]}月 &raquo;</a>' if nxt else "&nbsp;"
    return (f'<table id="wp-calendar" class="wp-calendar-table">\n\t<caption>{y}年{m}月</caption>\n'
            f"\t<thead>\n\t<tr>\n{th}\t</tr>\n\t</thead>\n\t<tbody>\n" + "\n".join(rows) +
            f'\n\t</tbody>\n\t</table><nav aria-label="前と次の月" class="wp-calendar-nav">\n'
            f'\t\t<span class="wp-calendar-nav-prev">{prev_html}</span>\n\t\t<span class="pad">&nbsp;</span>\n'
            f'\t\t<span class="wp-calendar-nav-next">{next_html}</span>\n\t</nav>')


def breadcrumb(crumbs):
    """crumbs: [(label, url)...] 最後は現在ページ(url=None)。"""
    items = ['<li class="breadcrumb__item" itemprop="itemListElement" itemscope itemtype="https://schema.org/ListItem">'
             f'<a href="{BASE}" itemprop="item"><span class="icon-home" itemprop="name">HOME</span></a>'
             '<meta itemprop="position" content="1"></li>']
    for i, (label, url) in enumerate(crumbs[:-1], start=2):
        items.append('<li class="breadcrumb__item" itemprop="itemListElement" itemscope itemtype="https://schema.org/ListItem">'
                     f'<a href="{url}" itemprop="item"><span itemprop="name">{label}</span></a>'
                     f'<meta itemprop="position" content="{i}"></li>')
    items.append(f'<li class="breadcrumb__item">{crumbs[-1][0]}</li>')
    return '<ul class="breadcrumb__list" itemscope itemtype="https://schema.org/BreadcrumbList">' + "".join(items) + "</ul>"


def build_page(tpl, url, label_h1, label_title, cards_html, cal_html, crumbs):
    h = tpl
    h = re.sub(r"<title>[^<]*</title>", f"<title>{label_title} | 簡単DIYリフォームのケイララ</title>", h, 1)
    h = re.sub(r'<meta property="og:title" content="[^"]*" />',
               f'<meta property="og:title" content="{label_title} | 簡単DIYリフォームのケイララ" />', h, 1)
    h = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', h, 1)
    h = re.sub(r'<meta property="og:url" content="[^"]*" />', f'<meta property="og:url" content="{url}" />', h, 1)
    h = re.sub(r'<link rel="(?:next|prev)" href="[^"]*">\n', "", h)
    h = re.sub(r'<h1 class="heading heading-first">[^<]*</h1>',
               f'<h1 class="heading heading-first">{label_h1}</h1>', h, 1)
    h = re.sub(r'<div class="subPager">.*?</div>(\s*</header>)', r"\1", h, 1, flags=re.S)
    i = h.index('<div class="archive">') + len('<div class="archive">')
    j = h.index('<div class="pager">')
    h = h[:i] + "\n" + cards_html + "\n\t\t</div>\n\t  \n\t  " + h[j:]
    h = re.sub(r'<div class="pager">.*?</div>', "", h, 1, flags=re.S)
    h = CAL_RE.sub(lambda _: cal_html, h, 1)
    h = re.sub(r'<ul class="breadcrumb__list".*?</ul>', lambda _: breadcrumb(crumbs), h, 1, flags=re.S)
    return h


def update_all(site):
    site = Path(site)
    posts = collect(site)
    if not posts:
        return 0
    cards = collect_cards(site)
    tpl_path = site / "2019" / "01" / "index.html"
    tpl = tpl_path.read_text(encoding="utf-8")
    old_prev = '<a href="%s2019/01/">&laquo; 1月</a>' % BASE  # 旧ブログ最後の月

    def cards_for(sel):
        return "\n".join(cards[p["slug"]] for p in sel if p["slug"] in cards)

    months = sorted({(p["y"], p["m"]) for p in posts}, reverse=True)
    written = 0
    # 月別・日別
    for (y, m) in months:
        cal = build_calendar(y, m, posts, old_prev)
        sel = [p for p in posts if (p["y"], p["m"]) == (y, m)]
        out = site / str(y) / f"{m:02d}" / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(build_page(tpl, month_url(y, m), f"{y}年{m}月", f"{m}月, {y}", cards_for(sel), cal,
                                  [(f"{y}年", f"{BASE}{y}/"), (f"{m}月", None)]),
                       encoding="utf-8")
        written += 1
        for d in sorted({p["d"] for p in sel}):
            dsel = [p for p in sel if p["d"] == d]
            out = site / str(y) / f"{m:02d}" / f"{d:02d}" / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(build_page(tpl, f"{BASE}{y}/{m:02d}/{d:02d}/", f"{y}年{m}月{d}日",
                                      f"{m}月 {d}, {y}", cards_for(dsel), cal,
                                      [(f"{y}年", f"{BASE}{y}/"), (f"{m}月", month_url(y, m)), (f"{d}日", None)]), encoding="utf-8")
            written += 1
    # 年別
    latest_cal = build_calendar(months[0][0], months[0][1], posts, old_prev)
    for y in sorted({p["y"] for p in posts}):
        sel = [p for p in posts if p["y"] == y]
        out = site / str(y) / "index.html"
        out.write_text(build_page(tpl, f"{BASE}{y}/", f"{y}年", str(y), cards_for(sel), latest_cal,
                                  [(f"{y}年", None)]),
                       encoding="utf-8")
        written += 1

    # サイドバー: アーカイブ一覧とカレンダー(2026年以降の月を表示しているページ)
    lis = "".join(f"\t<li><a href='{month_url(y, m)}'>{y}年{m}月</a></li>\n" for (y, m) in months)
    gen_root = {str(y) for y in {p["y"] for p in posts}}
    n = 0
    for f in site.rglob("*.html"):
        if ".git" in f.parts:
            continue
        rel = f.relative_to(site).parts
        h = f.read_text(encoding="utf-8")

        def arc(mm):
            body = NEW_LI_RE.sub("", mm.group(2))
            body = re.sub(r"^\t*(<li>)", r"\t\1", body, count=1)
            return mm.group(1) + lis + body + mm.group(3)
        h2 = ARC_RE.sub(arc, h, 1)
        cap = re.search(r"<caption>(\d{4})年(\d{1,2})月</caption>", h2)
        if cap and int(cap.group(1)) >= MIN_YEAR and not (rel[0] in gen_root and len(rel) > 2):
            h2 = CAL_RE.sub(lambda _: latest_cal, h2, 1)
        if h2 != h:
            f.write_text(h2, encoding="utf-8")
            n += 1
    return written, n


if __name__ == "__main__":
    print("archive", update_all(sys.argv[1]))
