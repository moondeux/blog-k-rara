# 블로그 자동 글쓰기 규칙 (blog.k-rara.com)

예약 작업이 하루 3번(1회 1글) 이 규칙대로 글을 쓰고 공개한다. 사람이 고칠 때도 이 문서를 기준으로 한다.

## 0. 미리 쓴 초안 먼저 공개 (2026-12-19~)
- 초안은 저장소 밖 `C:\Users\moon0\blog-k-rara\drafts\<slug>.json`. 1회 실행에 **1개만** 공개한다.
- `git pull` 후 `python -I C:\Users\moon0\blog-k-rara\drafts\next_draft.py <임시폴더>\post.json` 실행.
  - `READY`(종료 0): 새로 쓰지 말고 그 JSON을 그대로 4절의 3번부터 진행(주제 선정·본문 작성은 건너뜀). 공개 후 초안을 `drafts\_published\`로 옮긴다.
  - `SOLDOUT`(종료 3): 초안에서 재고 0 상품의 소개·사진·링크를 빼고 3절 기준을 맞춘 뒤 다시 실행. 남는 상품이 없으면 그 주제를 `status=hold`로 바꾸고 다음 초안으로.
  - `NO_DRAFT`·`NO_TODO`(종료 2): 초안이 없으므로 아래 1절부터 새로 쓴다.

## 1. 주제 고르기
- `_tools/seo_topics.tsv`에서 위에서부터 `status=todo`인 첫 줄 1개를 고른다.
- 같은 키워드·비슷한 내용의 기존 글이 있는지 `grep -rl`로 확인한다(예: 제목·폴더명). 있으면 **다른 각도**(賃貸, 子供部屋, 貼り方 등)로 쓰고, 그 기존 글로 내부 링크를 1개 건다.
- todo가 없으면 같은 형식으로 새 주제 10개를 추가한다(상품 페이지가 실제로 있는 것만, 기존 폴더명·주제와 겹치지 않게).

## 2. 상품 확인 (필수)
- tsv의 pids마다 `curl -s -L https://www.k-rara.com/?pid=<pid> | iconv -f EUC-JP -t UTF-8`로 상품 페이지를 연다.
  - `<title>`이 상품명이 아니라 상점 톱 제목(「ケイララ｜壁紙シール…」)이면 판매 종료 → 그 상품은 쓰지 않는다.
  - 사진: 페이지의 `og:image` URL에서 `?cmsp_timestamp=…`를 뗀 것(`https://img20.shop-pro.jp/PA01196/230/product/<pid>.jpg`).
  - **썸네일(eyecatch) 중복 금지**: 최근 2026년 글들의 eyecatch와 같은 사진은 쓰지 않는다. 확인: `grep -ho 'og:image" content="[^"]*' */index.html | sort | uniq -c`. 대표 사진이 이미 쓰였으면 상품 페이지에 있는 다른 사진(`<pid>_o1.jpg`, `_o2.jpg` …, 200 응답 확인) 중 글 주제에 맞는 것을 eyecatch로 쓴다. 본문 상품 사진은 대표 사진 그대로 둬도 된다.
  - **상품 설명은 상품 페이지에 실제로 적힌 내용만** 쓴다(사이즈·종류 수·특징). 페이지에 없는 효과·수치·인증은 쓰지 않는다.
- 쓸 수 있는 상품이 하나도 없으면 그 주제는 `status=skip`으로 바꾸고 다음 주제로 넘어간다.

## 3. SEO 작성 기준
- **제목(title)**: 28~40자. 타깃 키워드를 앞쪽에. 구체적인 이점(貼るだけ・賃貸OK・簡単 등)을 넣는다. 연도·「〇〇年度版」은 넣지 않는다.
- **설명문(description)**: 100~120자. 키워드를 포함하고, 독자의 고민 → 이 글에서 알 수 있는 것을 한 문장씩.
- **keywords**: 키워드와 관련어 6~10개, 마지막에 「ケイララ」.
- **본문**: 일본어 1,800~2,800자.
  - 시작은 「<p>こんにちは、ケイララです。</p>」, 첫 2~3문단 안에 타깃 키워드를 자연스럽게 넣는다.
  - `<h2>` 4~6개(마지막은 「まとめ」). 소제목에 키워드의 변형(관련어)을 넣는다.
  - 고민 → 원인/선택 기준 → 방법(순서·주의점) → 상품 소개 → まとめ 순서. 「貼り方」 주제는 순서를 `<ol>`로.
  - 상품마다: 사진(`<img loading="lazy" class="aligncenter" src=… alt="<키워드를 포함한 설명>" width="600" style="height:auto" />`를 상품 링크로 감쌈) + 설명 2~3문단 + `→ 〇〇はコチラ` 링크.
  - 내부 링크: 관련 기존 글 1~2개(`https://www.k-rara.com/blog/<slug>/`).
- **금지**: 가격·할인·송료 표기, 경쟁사명, 지어낸 후기·통계·「〇〇%」, 의학적·법적 단정, 같은 문장 반복으로 글자 수 채우기, 다른 사이트 문장 베끼기.
- 문체: 예전 글처럼 짧은 문단, 친근한 です・ます. 1문단 1~2문장.

## 4. 페이지 만들기·공개
1. `git pull` (main).
2. 글 1개를 JSON 배열(요소 1개)로 저장: 키 `slug,title,description,keywords,date(YYYY.MM.DD),iso(YYYY-MM-DDT09:00:00+09:00),cat(wall-diy|floor-diy|window-diy),eyecatch,excerpt,body_html`. `excerpt`는 본문 앞 2~3문장(60~90자). JSON은 저장소 밖(임시 폴더)에 둔다.
3. `python -I _tools/new_post.py . <json경로>` → 글 페이지·홈 목록·카테고리 목록·sitemap이 갱신된다.
4. 점검: 새 `index.html`에 `winter-insulation-diy`·`冬こそ断熱` 잔재 0, `<h2 id="outline` 4개 이상, `G-PJ9J08YEQ3` 있음, 이미지 URL이 200.
5. `seo_topics.tsv`의 그 줄을 `done`으로, `_tools/posts_log.tsv`에 한 줄 추가(날짜시각=실제 실행 시각 `date "+%Y-%m-%d %H:%M"`, slug, 키워드, 제목, 글자수, 결과).
6. `git add -A && git commit`(메시지 `Post: <slug>` + Co-Authored-By 줄) → `git push origin main`.
7. 1~3분 뒤 `https://blog.k-rara.com/<slug>/`이 200인지 확인. 실패하면 로그에 적는다.

## 5. 하지 않는 일
- 기존 글 내용 수정·삭제, 다른 설정 변경, 상점·DNS·GA 설정 변경.
- 문제가 있으면 공개하지 말고(커밋·푸시하지 않음) `posts_log.tsv`에 `ERROR` 줄만 남긴다.
