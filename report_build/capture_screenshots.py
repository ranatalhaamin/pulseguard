import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
outDir = Path(__file__).resolve().parent / "screenshots"
outDir.mkdir(parents=True, exist_ok=True)
sampleCsv = root / "samples" / "samplerecord.csv"


def findFreePort():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def startServer(portNum):
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run", str(root / "app.py"),
            "--server.headless", "true",
            "--server.address", "127.0.0.1",
            "--server.port", str(portNum),
            "--browser.gatherUsageStats", "false",
        ],
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    url = f"http://127.0.0.1:{portNum}"
    for _ in range(45):
        if proc.poll() is not None:
            raise RuntimeError(f"Streamlit exited early: {proc.stdout.read()}")
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return proc, url
        except Exception:
            time.sleep(0.4)
    proc.terminate()
    raise RuntimeError("Timed out starting Streamlit")


def waitReady(page, extraMs=1500):
    page.wait_for_selector(".heroTitle", timeout=25000)
    page.wait_for_timeout(extraMs)


portNum = findFreePort()
proc, baseUrl = startServer(portNum)
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1024})
        page = context.new_page()

        # 1. Load Test patient light & search p000203, then advance slider track for multi-hour stay
        page.goto(f"{baseUrl}/?embed_options=light_theme", wait_until="domcontentloaded")
        waitReady(page, 2000)
        searchInput = page.locator("[data-testid='stSidebar'] input[placeholder='e.g. p000203']")
        searchInput.fill("p000203")
        searchInput.press("Enter")
        page.wait_for_selector("text=Patient p000203", timeout=15000)
        page.wait_for_timeout(1200)

        sliderBar = page.locator("[data-testid='stSidebar'] [data-testid='stSlider']").first
        box = sliderBar.bounding_box()
        if box:
            # Click ~92% across the slider track (~hour 74)
            page.mouse.click(box["x"] + box["width"] * 0.92, box["y"] + box["height"] * 0.65)
            page.wait_for_timeout(2000)
        page.screenshot(path=str(outDir / "testpatientmultihourlight.png"), full_page=False)

        # 2. Scroll to dual Plotly charts + Why this score? section
        page.locator("text=Risk score over the stay").scroll_into_view_if_needed()
        page.wait_for_timeout(1200)
        page.screenshot(path=str(outDir / "chartsandshaplight.png"), full_page=False)

        # 3. Scroll down to How reliable are the levels? (open by default)
        relHeader = page.locator("summary", has_text="How reliable are the levels?")
        relHeader.scroll_into_view_if_needed()
        page.wait_for_timeout(800)
        page.screenshot(path=str(outDir / "howreliablelight.png"), full_page=False)

        # 4. Scroll back up, open Read before use
        page.evaluate("() => { const m = document.querySelector('[data-testid=stMain]'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
        page.wait_for_timeout(500)
        readExp = page.locator("summary", has_text="Read before use")
        readExp.click()
        page.wait_for_timeout(900)
        page.screenshot(path=str(outDir / "readbeforeuselight.png"), full_page=False)
        readExp.click()
        page.wait_for_timeout(500)

        # 5. Open What if? Change the latest vitals & modify Temp
        whatIfExp = page.locator("summary", has_text="What if? Change the latest vitals")
        whatIfExp.click()
        page.wait_for_timeout(900)
        tempInput = page.locator("[data-testid='stExpander'] input[aria-label='Temp']")
        if tempInput.count() > 0:
            tempInput.first.fill("39.2")
            tempInput.first.press("Enter")
            page.wait_for_timeout(1500)
        page.screenshot(path=str(outDir / "whatifopenlight.png"), full_page=False)

        # 6. Switch to Upload CSV, upload samplerecord.csv and capture scored view
        page.evaluate("() => { const m = document.querySelector('[data-testid=stMain]'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
        page.locator(".st-key-modePicker button", has_text="Upload CSV").click()
        page.wait_for_timeout(1200)
        fileInput = page.locator(".st-key-csvUpload input[type=file]")
        fileInput.set_input_files(str(sampleCsv))
        page.wait_for_selector(".successBanner", timeout=20000)
        page.wait_for_timeout(1800)
        page.screenshot(path=str(outDir / "uploadcsvscoredlight.png"), full_page=False)

        browser.close()
    print("Captured all extra screenshots successfully!")
finally:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
