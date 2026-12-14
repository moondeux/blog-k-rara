# blog.k-rara.com (static mirror)

ケイララ公式ブログ（WordPress, 2017-12〜2019-01, 382記事）の静的コピーです。
GitHub Pages で `blog.k-rara.com` として公開しています（無料SSL / Let's Encrypt）。

- 公開URL: https://blog.k-rara.com/ （ショップ経由: https://www.k-rara.com/blog/）
- DNS: ムームーDNS（k-rara.com カスタム設定）で `blog CNAME moondeux.github.io`
- 元のWordPress: ロリポップ！サーバーに残しています（2026-12-14 時点）

## ファイル構成

- `/<slug>/index.html` … 記事ページ（例: `/winter-insulation-diy/`）
- `/category/…`, `/tag/…`, `/2019/01/…`, `/page/N/` … 一覧ページ
- `/wp-content/uploads/…` … 画像
- `CNAME` … カスタムドメイン（消さないこと）
- `.nojekyll` … Jekyll 処理を無効化
- `_tools/mirror_blog.py` … WordPress から静的コピーを作り直すスクリプト

## 新しい記事を追加するとき

1. 既存の記事フォルダ（例: `winter-insulation-diy/`）をコピーして新しいスラッグ名にする
2. タイトル・本文・画像・`<link rel="canonical">`・OGP を書き換える
3. 画像は `wp-content/uploads/YYYY/MM/` に置く
4. トップ（`index.html`）とカテゴリ一覧に記事カードを追加する
5. `git add -A && git commit && git push` → 1〜2分で公開

## 作り直し（WordPress 側を直した場合）

```
python -I _tools/mirror_blog.py <出力フォルダ>
```

ロリポップ！側の WordPress に直接アクセスする必要があります（DNS が GitHub を向いているため、hosts で `157.7.107.35 blog.k-rara.com` を一時的に指定）。
