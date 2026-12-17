# -*- coding: utf-8 -*-
"""全ページの旧 UA (analytics.js) タグを GA4 (gtag.js) タグに置き換える。

使い方: python -I _tools/set_ga4.py SITE_DIR
- localhost / 127.0.0.1 では送信しない(プレビューの計測混入防止)
- ショップ(www.k-rara.com の商品・カテゴリ等、/blog 以外)へのリンククリックを
  イベント shop_click として送る(link_url, article)
"""
import re, sys
from pathlib import Path

GA_ID = "G-PJ9J08YEQ3"
NEW = f"""<!-- Google tag (GA4) -->
<script>
  if (!/^(localhost|127\\.0\\.0\\.1|\\[::1\\])$/.test(location.hostname)) {{
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id={GA_ID}';
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function(){{dataLayer.push(arguments);}};
    gtag('js', new Date());
    gtag('config', '{GA_ID}');
    document.addEventListener('click', function(e) {{
      var a = e.target.closest && e.target.closest('a[href]');
      if (!a) return;
      var u;
      try {{ u = new URL(a.href, location.href); }} catch (x) {{ return; }}
      if (/(^|\\.)k-rara\\.com$/.test(u.hostname) && u.hostname !== 'blog.k-rara.com'
          && !/^\\/blog(\\/|$)/.test(u.pathname)) {{
        gtag('event', 'shop_click', {{
          link_url: u.href,
          article: location.pathname,
          transport_type: 'beacon'
        }});
      }}
    }}, true);
  }}
</script>"""

OLD = re.compile(
    r"<script>\s*\(function\(i,s,o,g,r,a,m\)\{i\['GoogleAnalyticsObject'\].*?"
    r"ga\('send', 'pageview'\);\s*</script>", re.S)

site = Path(sys.argv[1])
done = skipped = 0
for f in site.rglob("*.html"):
    if ".git" in f.parts:
        continue
    h = f.read_text(encoding="utf-8")
    if GA_ID in h:
        skipped += 1
        continue
    h2, n = OLD.subn(NEW, h, count=1)
    if n:
        f.write_text(h2, encoding="utf-8")
        done += 1
    else:
        print("no UA tag:", f)
print(f"replaced {done}, already {skipped}")
