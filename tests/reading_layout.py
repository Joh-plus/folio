"""Run against a local Folio server with Chromium, Playwright and ReportLab."""
from io import BytesIO
from shutil import which

from playwright.sync_api import sync_playwright
from reportlab.pdfgen.canvas import Canvas


def sample(title, width):
    output = BytesIO()
    pdf = Canvas(output, pagesize=(width, 400))
    pdf.setTitle(title)
    for n in range(1, 6):
        pdf.bookmarkPage(str(n))
        pdf.addOutlineEntry(f"Chapter {n}", str(n))
        for x in range(0, width, 300):
            pdf.rect(x + 10, 10, 280, 380)
            pdf.drawString(x + 24, 350, f"PDF page {n}   Plate {(n-1)*(width//300)+x//300+1}")
            pdf.drawString(x + 24, 300, f"Contour{n}")
        pdf.showPage()
    pdf.save()
    return dict(name=title + ".pdf", mimeType="application/pdf", buffer=output.getvalue())


def exercise(browser):
    context = browser.new_context(viewport={"width": 800, "height": 480}, has_touch=True,
                                  device_scale_factor=0.4)
    page = context.new_page()
    page.set_default_timeout(120000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    evaluate = page.evaluate

    def wait(condition):
        try:
            page.wait_for_function("() => {const r = folio.reader; return " + condition + "}")
        except Exception:
            print(condition, evaluate("""() => {
              const r = folio.reader;
              return [r.phase, r.s, r.side, r.solo, r.meta?.title, r.flights.length, r.zoomTarget];
            }"""), errors)
            raise

    def at(n):
        print("Checking page", n)
        wait(f"r.solo && r.arrowPage == null && !r.flights.length && !r.fan && !r.riding && r.pageHere() === {n} && !r.nearing")

    def layout(value):
        evaluate("folio.ui.openDetails(folio.reader.meta)")
        field = page.get_by_label("Reading layout")
        field.select_option(value)
        wait("!folio.savingLayout")
        assert field.input_value() == value
        evaluate("folio.ui.closePanel()")

    page.goto("http://127.0.0.1:3000/?dev")
    wait("r && folio.lastRenderT")
    page.locator("#file-input").set_input_files([sample("Normal", 300), sample("Wide", 600)])
    wait("folio.metas.length === 2")
    evaluate("folio.openBookById(folio.metas.find(m => m.title === 'Wide').id, 2)")
    wait("r.phase === 'reading' && !r.flights.length && !r.fan && !!r.doc")
    assert not evaluate("folio.reader.solo")
    layout("single")
    at(2)
    assert evaluate("!folio.metas.find(m => m.title === 'Normal').readingLayout")
    print("Per-book layout OK")
    # A failed write must leave the current view and selector unchanged.
    evaluate("folio.ui.openDetails(folio.reader.meta)")
    evaluate("folio.originalUpdate = folio.updateMeta; folio.updateMeta = async () => { throw Error('test') }; void 0")
    field = page.get_by_label("Reading layout")
    field.select_option("auto")
    wait("!folio.savingLayout")
    assert field.input_value() == "single"
    evaluate("folio.updateMeta = folio.originalUpdate; folio.ui.closePanel()")
    at(2)

    wait("r.outline?.length === 5")
    evaluate("folio.reader.goToPage(folio.reader.outline[3].page)")
    at(4)
    page.keyboard.press("r")
    at(2)

    for key, n in [("ArrowRight", 3), ("PageDown", 4), ("End", 5), ("ArrowRight", 5),
                   ("Home", 1), ("ArrowLeft", 1), ("PageDown", 2)]:
        page.keyboard.press(key)
        at(n)
    assert evaluate("folio.reader.zoomTarget === folio.reader.alone * 0.85")
    page.keyboard.press("-")
    assert evaluate("folio.reader.zoomTarget < folio.reader.rest.z && folio.reader.solo")
    evaluate("folio.reader.setZoom(0.01); folio.reader.settleView()")
    at(2)
    assert evaluate("folio.reader.zoomTarget === folio.reader.alone * 0.5")
    for key, n in [("ArrowRight", 3), ("ArrowRight", 4), ("ArrowLeft", 3), ("ArrowLeft", 2)]:
        page.keyboard.press(key)
        at(n)
        wait("r.pan.distanceTo(r.panTarget) < 0.005")
        assert evaluate("""() => {
          const r = folio.reader;
          const bounds = r.pageBounds();
          const left = r.pagePx(r.pageHere(), 0, .5)[0];
          const right = r.pagePx(r.pageHere(), 1, .5)[0];
          return r.zoomTarget === r.minZoom && Math.abs(left + right - innerWidth) < innerWidth * .03
            && (r.side ? Math.abs(bounds.x - left) : Math.abs(bounds.width - right)) < 1;
        }""")
    page.keyboard.press("0")
    assert evaluate("folio.reader.zoomTarget === folio.reader.rest.z")
    page.keyboard.press("=")
    assert evaluate("folio.reader.zoomed")
    page.keyboard.press("0")
    page.set_viewport_size({"width": 420, "height": 680})
    wait("folio.width === 420 && r.zoomTarget === r.rest.z")
    at(2)
    page.set_viewport_size({"width": 800, "height": 480})
    wait("folio.width === 800")
    at(2)
    print("Navigation, edges, zoom and resize OK")

    evaluate("folio.reader.lookFor('Contour3')")
    wait("r.text.ready")
    evaluate("folio.reader.lookFor('Contour3'); folio.reader.goToFind(0)")
    at(3)
    evaluate("folio.reader.endSearch()")
    print("Outline, return and search OK")

    evaluate("""() => {
      const r = folio.reader;
      r.ink.begin(3, 'pen', .2, .4);
      r.ink.extend(.4, .6);
      r.ink.end();
      r.goToPage(2);
      r.undo();
    }""")
    at(3)
    evaluate("folio.reader.undo(true); folio.reader.saveNow()")
    assert evaluate("""async () => {
      const {exportAnnotated} = await import('/js/library.js');
      const {count, blob} = await exportAnnotated(folio.reader.meta);
      return count === 1 && blob.size > 0;
    }""")
    print("Same-spread undo, redo and annotated export OK")
    layout("auto")
    assert not evaluate("folio.reader.solo")
    layout("single")
    at(3)
    evaluate("folio.reader.close()")
    wait("!r.isOpen")
    page.reload()
    wait("folio.lastRenderT && folio.metas.length === 2")
    evaluate("folio.openBookById(folio.metas.find(m => m.title === 'Wide').id)")
    at(3)
    wait("r.ink.marks.get(3)?.length === 1")
    print("Layout, side and mark after reload OK")
    assert evaluate("""async () => {
      const backup = await import('/js/backup.js');
      const m = folio.reader.meta;
      const data = await backup.openBackup(await backup.makeBackup([m]));
      const local = {...m, readingLayout:'auto', side:0, openedAt:0};
      const joined = await backup.restoreBackup(data, [local]);
      if (joined.joined !== 1 || local.readingLayout !== 'auto' || local.side !== 1) return false;
      const restored = await backup.restoreBackup(data, []);
      return restored.added[0].readingLayout === 'single';
    }""")
    print("Backup and merge OK")
    for rtl in [False, True]:
        if rtl:
            evaluate("folio.turnBook(folio.reader.meta.id)")
        at(3)
        assert evaluate("!!folio.reader.meta.rtl") == rtl
        forward, back = ("ArrowLeft", "ArrowRight") if rtl else ("ArrowRight", "ArrowLeft")
        for key, physical in [(forward, 4), (forward, 5), (back, 4), (back, 3)]:
            page.keyboard.press(key)
            at(6 - physical if rtl else physical)
        for key, count, physical in [(back, 2, 1), (forward, 4, 5), (back, 4, 1), (forward, 2, 3)]:
            for _ in range(count):
                page.keyboard.press(key)
            at(6 - physical if rtl else physical)
    assert not errors, errors
    print("Single presses and consecutive arrows in both directions OK")
    context.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
        exercise(chromium)
        chromium.close()
