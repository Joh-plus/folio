# Folio · PDF reading layouts

[Open Folio on GitHub Pages](https://joh-plus.github.io/folio/)

## 見開きPDFの読み方

1. Web版にPDFを取り込み、本棚で書籍の詳細を開きます。
2. **The book itself** タブの **Reading layout** で **Single page (spread PDF)** を選びます。
   横長の画面でも、左右の紙面を収めたPDFの1ページが中央に表示されます。
3. 左綴じは **→**、右綴じは **←** で次のPDFページに進みます。反対のキーで戻ります。
4. 初期表示はページ全体が収まる最大倍率の85%です。**−**（マイナス）キーで50%まで縮小でき、**0** で初期表示に戻ります。

設定はこの端末に書籍ごとに保存されます。通常の表示に戻すには **Automatic** を選びます。

## Reading a spread PDF

Open a PDF’s details, choose **The book itself** on the shelf, then select **Reading layout**.
The setting also works while the book is open.

- **Automatic** uses Folio’s usual layout for the screen. This is the default for existing books.
- **Single page (spread PDF)** centers one complete PDF page, even on a landscape screen.
  Use it for scans with two printed pages on each PDF page. Move forward or back by one PDF
  page per arrow press. In right-to-left books, the left arrow advances.
  The starting size is 85% of the full-page fit. You can zoom out to 50% without
  revealing the neighbouring page. Press **0** to return to the starting size.

The setting stays with the book on this device. It is included in library backups. Restoring
a duplicate keeps the local layout. The original PDF, page numbers, cover rules and annotation
coordinates are unchanged. Bookmarks still refer to the physical spread, so the two PDF pages
on that spread share a bookmark. Text and EPUB books retain the automatic layout.

## Testing

Run `node --test tests/reading-layout.test.mjs` for the page and layout checks.
For the browser test, serve this directory with `python3 -m http.server 3000 --bind 127.0.0.1`.
Run `python3 tests/reading_layout.py` with Chromium, Python Playwright and ReportLab available.
It uses an isolated context and synthetic PDFs at `http://127.0.0.1:3000/?dev`.

## Offline cache updates

Run `node tools/update-sw-version.mjs` after changing cached files and commit the resulting
`sw.js` with the release. This checkout lacks the upstream generator. The command reuses the
existing `FILES` list and updates only the version. Check the list when adding or removing assets.
Deploy the assets before the worker. Once the new worker activates, reload open tabs to use
the updated modules. Test upgrades without `?dev`, which unregisters the worker.
