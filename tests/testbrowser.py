import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

rootDir = Path(__file__).resolve().parent.parent


def findFreePort():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def startServer(portNum):
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(rootDir / "app.py"),
        "--server.headless",
        "true",
        "--server.address",
        "127.0.0.1",
        "--server.port",
        str(portNum),
        "--browser.gatherUsageStats",
        "false",
    ]
    proc = subprocess.Popen(cmd, cwd=str(rootDir), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    url = f"http://127.0.0.1:{portNum}"
    for unusedAttempt in range(45):
        if proc.poll() is not None:
            outText = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"Streamlit exited early ({proc.returncode}): {outText}")
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return proc, url
        except Exception:
            time.sleep(0.4)
    proc.terminate()
    raise RuntimeError("Timed out waiting for Streamlit server startup")


def stopServer(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()


def waitReady(page):
    page.wait_for_selector(".heroTitle", timeout=20000)
    page.wait_for_timeout(500)


def checkDisclaimer(page, contextName):
    banner = page.locator(".amberBanner", has_text="Research use only")
    assert banner.count() >= 1, f"Missing research disclaimer in {contextName}"
    assert banner.first.is_visible(), f"Disclaimer not visible in {contextName}"


def clickMode(page, modeLabel):
    page.evaluate("() => { const m = document.querySelector('[data-testid=stMain]'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    btn = page.locator(".st-key-modePicker button", has_text=modeLabel)
    btn.click(timeout=5000)
    page.wait_for_timeout(1200)


def clickMenuTheme(page, labelText):
    page.locator("[data-testid=stMainMenu] button").click(timeout=5000)
    page.wait_for_timeout(400)
    btn = page.locator("[data-testid=stMainMenuPopover] button", has_text=labelText)
    if btn.count() == 0:
        btn = page.locator("[role=menu] button", has_text=labelText)
    btn.first.click(timeout=5000)
    page.wait_for_timeout(1200)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)


def buildTestInputs(tempDir):
    validHeader = "ICULOS,Age,Gender,HR,O2Sat,Temp,SBP,MAP,DBP,Resp\n"
    validRow = "1,63,1,86,98,37.0,120,80,65,16\n"
    cases = []

    p1 = tempDir / "missingResp.csv"
    p1.write_text("ICULOS,Age,Gender,HR,O2Sat,Temp,SBP,MAP,DBP\n1,63,1,86,98,37.0,120,80,65\n", encoding="utf-8")
    cases.append(("missingColumn", p1, "Missing required column: Resp."))

    p2 = tempDir / "extraCol.csv"
    p2.write_text(validHeader.strip() + ",Extra\n" + validRow.strip() + ",1\n", encoding="utf-8")
    cases.append(("extraColumn", p2, "Unexpected column: Extra."))

    p3 = tempDir / "badRange.csv"
    p3.write_text(validHeader + "1,63,1,999,98,37.0,120,80,65,16\n", encoding="utf-8")
    cases.append(("outOfRange", p3, "outside 20 to 250"))

    p4 = tempDir / "badText.csv"
    p4.write_text(validHeader + "1,63,1,abc,98,37.0,120,80,65,16\n", encoding="utf-8")
    cases.append(("textInVital", p4, "not a number"))

    p5 = tempDir / "empty.csv"
    p5.write_bytes(b"")
    cases.append(("emptyFile", p5, "Missing required column"))

    p6 = tempDir / "headerOnly.csv"
    p6.write_text(validHeader, encoding="utf-8")
    cases.append(("headerOnly", p6, "Record has 0 rows"))

    p7 = tempDir / "fakeBinary.csv"
    p7.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\xff\xfe\x00\x01")
    cases.append(("binaryAsCsv", p7, "Missing required column"))

    p8 = tempDir / "wrong.txt"
    p8.write_text(validHeader + validRow, encoding="utf-8")
    cases.append(("txtRejected", p8, "not allowed"))

    p9 = tempDir / "wrong.xlsx"
    p9.write_bytes(b"PK\x03\x04\x14\x00\x00\x00")
    cases.append(("xlsxRejected", p9, "not allowed"))

    p10 = tempDir / "tooLarge.csv"
    with open(p10, "w", encoding="utf-8") as handle:
        handle.write(validHeader)
        for hourVal in range(1, 66001):
            handle.write(f"{hourVal},63,1,86,98,37.0,120,80,65,16\n")
    cases.append(("over2Mb", p10, "larger than 2 MB"))
    return cases


def runBrowserTests():
    passedChecks = []
    portNum = findFreePort()
    proc, baseUrl = startServer(portNum)
    consoleErrors = []
    pageErrors = []

    try:
        with tempfile.TemporaryDirectory() as tmpName:
            tempDir = Path(tmpName)
            badCases = buildTestInputs(tempDir)

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                ctx = browser.new_context(viewport={"width": 1440, "height": 1024}, accept_downloads=True)
                page = ctx.new_page()
                page.on("console", lambda msg: consoleErrors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: pageErrors.append(str(err)))

                # 1. Test patient loads cleanly with disclaimer
                page.goto(baseUrl, wait_until="domcontentloaded")
                waitReady(page)
                expect(page.locator(".resultCard")).to_have_count(3, timeout=15000)
                assert page.locator(".shapRow").count() == 8, "Expected 8 SHAP rows in Test patient"
                checkDisclaimer(page, "Test patient light")
                passedChecks.append("testPatientLoadLight")

                # 2. Switch to Upload CSV, download template, upload template file, verify score
                clickMode(page, "Upload CSV")
                checkDisclaimer(page, "Upload CSV light")
                with page.expect_download() as dlInfo:
                    page.locator(".st-key-downloadTemplate button").click()
                dl = dlInfo.value
                tplPath = tempDir / dl.suggested_filename
                dl.save_as(str(tplPath))
                assert tplPath.exists() and tplPath.stat().st_size > 100, "Template download failed"

                fileInput = page.locator(".st-key-csvUpload input[type=file]")
                fileInput.set_input_files(str(tplPath))
                page.wait_for_selector(".successBanner", timeout=15000)
                page.wait_for_timeout(500)
                assert "12 hours loaded" in page.locator(".successBanner").inner_text()
                expect(page.locator(".resultCard")).to_have_count(3, timeout=15000)
                assert "First positive label" not in page.locator("body").inner_text()
                passedChecks.append("uploadTemplateAndScore")

                # 3. Upload each bad-file case and check friendly message + no traceback
                for caseName, filePath, expectedText in badCases:
                    # Start wrong file types on a fresh page so no old message is left
                    if filePath.suffix != ".csv":
                        page.goto(baseUrl, wait_until="domcontentloaded")
                        waitReady(page)
                        clickMode(page, "Upload CSV")
                    delBtn = page.locator("[data-testid=stFileUploaderDeleteBtn]")
                    while delBtn.count() > 0:
                        delBtn.first.click()
                        page.wait_for_timeout(600)
                    fileInput.set_input_files(str(filePath))
                    page.wait_for_timeout(1400)
                    bodyText = page.locator("body").inner_text()
                    assert "Traceback" not in bodyText, f"Traceback shown for {caseName}"
                    assert page.locator("[data-testid=stException]").count() == 0, f"Exception shown for {caseName}"
                    # The uploader blocks wrong file types, so nothing should be read or scored
                    if filePath.suffix != ".csv":
                        assert page.locator(".successBanner").count() == 0, f"{caseName} was scored"
                        assert page.locator(".resultCard").count() == 0, f"{caseName} showed results"
                        assert page.locator(".errorBanner").count() == 0, f"{caseName} was read"
                        passedChecks.append(f"badFile_{caseName}")
                        continue
                    errText = page.evaluate("""(() => {
                      const b = document.querySelector('.errorBanner')?.innerText || '';
                      const u = document.querySelector('[data-testid=stFileUploaderFileErrorMessage]')?.innerText || '';
                      return b + ' ' + u;
                    })()""")
                    assert expectedText.lower() in errText.lower(), f"{caseName}: expected '{expectedText}' in '{errText}'"
                    passedChecks.append(f"badFile_{caseName}")

                # Clear uploader before switching mode
                delBtn = page.locator("[data-testid=stFileUploaderDeleteBtn]")
                while delBtn.count() > 0:
                    delBtn.first.click()
                    page.wait_for_timeout(500)

                # 4. Manual entry Score works and keeps disclaimer
                clickMode(page, "Manual entry")
                checkDisclaimer(page, "Manual entry light")
                page.locator(".st-key-scoreButton button").click()
                page.wait_for_selector(".successBanner", timeout=15000)
                page.wait_for_timeout(500)
                assert "6 hours loaded" in page.locator(".successBanner").inner_text()
                expect(page.locator(".resultCard")).to_have_count(3, timeout=15000)
                passedChecks.append("manualEntryScore")

                # 5. Theme switching in both directions via Settings menu across modes
                clickMenuTheme(page, "Dark")
                darkBg = page.evaluate("getComputedStyle(document.querySelector('.stApp')).backgroundColor")
                assert darkBg == "rgb(10, 16, 24)", f"Expected dark bg rgb(10, 16, 24), got {darkBg}"
                checkDisclaimer(page, "Manual entry dark menu")
                clickMode(page, "Upload CSV")
                checkDisclaimer(page, "Upload CSV dark menu")
                clickMode(page, "Test patient")
                checkDisclaimer(page, "Test patient dark menu")
                passedChecks.append("themeMenuDarkAllModes")

                clickMenuTheme(page, "Light")
                lightBg = page.evaluate("getComputedStyle(document.querySelector('.stApp')).backgroundColor")
                assert lightBg == "rgb(244, 247, 250)", f"Expected light bg rgb(244, 247, 250), got {lightBg}"
                checkDisclaimer(page, "Test patient light menu")
                passedChecks.append("themeMenuLight")

                # 6. Theme switching via URL embed_options
                page.goto(baseUrl + "/?embed_options=dark_theme", wait_until="domcontentloaded")
                waitReady(page)
                urlDarkBg = page.evaluate("getComputedStyle(document.querySelector('.stApp')).backgroundColor")
                assert urlDarkBg == "rgb(10, 16, 24)", f"Expected URL dark bg rgb(10, 16, 24), got {urlDarkBg}"
                checkDisclaimer(page, "URL dark theme")
                passedChecks.append("themeUrlDark")

                page.goto(baseUrl + "/?embed_options=light_theme", wait_until="domcontentloaded")
                waitReady(page)
                urlLightBg = page.evaluate("getComputedStyle(document.querySelector('.stApp')).backgroundColor")
                assert urlLightBg == "rgb(244, 247, 250)", f"Expected URL light bg rgb(244, 247, 250), got {urlLightBg}"
                checkDisclaimer(page, "URL light theme")
                passedChecks.append("themeUrlLight")

                browser.close()

        assert len(consoleErrors) == 0, f"Browser console errors: {consoleErrors}"
        assert len(pageErrors) == 0, f"Browser page errors: {pageErrors}"
        print(f"ALL BROWSER CHECKS PASSED ({len(passedChecks)}/{len(passedChecks)}): {', '.join(passedChecks)}")
    finally:
        stopServer(proc)


if __name__ == "__main__":
    runBrowserTests()
