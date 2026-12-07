from pathlib import Path
from streamlit.testing.v1 import AppTest

root = Path(__file__).resolve().parent.parent


def checkState(at, label):
    print(f"=== {label} ===")
    print("exceptions:", len(at.exception))
    for ex in at.exception:
        print("  EXCEPTION:", ex.value)
    allMd = "\n".join(m.value for m in at.markdown)
    allHtml = "\n".join(h.value for h in at.html)
    allCap = "\n".join(c.value for c in at.caption)
    allWarn = "\n".join(w.value for w in at.warning)
    allInfo = "\n".join(i.value for i in at.info)
    allSucc = "\n".join(s.value for s in at.success)
    allErr = "\n".join(e.value for e in at.error)
    hasDisclaimer = "research" in (allMd + allHtml + allCap + allWarn).lower()
    print("hasDisclaimer:", hasDisclaimer)
    if at.success:
        print("success:", [s.value for s in at.success])
    if at.warning:
        print("warning:", [w.value for w in at.warning])
    if at.info:
        print("info:", [i.value for i in at.info])
    if at.error:
        print("error:", [e.value for e in at.error])
    return {
        "md": allMd,
        "cap": allCap,
        "warn": allWarn,
        "info": allInfo,
        "succ": allSucc,
        "err": allErr,
        "hasDisclaimer": hasDisclaimer,
    }


def runModeTests():
    # 1. Test patient mode
    at = AppTest.from_file(str(root / "app.py"), default_timeout=30).run()
    stDefault = checkState(at, "Test patient default (p000056)")
    assert len(at.exception) == 0
    assert stDefault["hasDisclaimer"]
    assert "0.377" in stDefault["md"], "Expected p000056 score 0.377"
    print("verified p000056 score 0.377 in cards:", True)

    searchInputs = [ti for ti in at.text_input if "Search patient ID" in ti.label]
    assert len(searchInputs) == 1
    searchInputs[0].set_value("p000203").run()
    at.slider[0].set_value(71).run()
    st203 = checkState(at, "Test patient p000203 hour 71")
    assert len(at.exception) == 0
    assert st203["hasDisclaimer"]
    assert "0.842" in st203["md"], "Expected p000203 hour 71 score 0.842"
    print("verified p000203 hour 71 score 0.842 in cards:", True)

    # 2. Upload CSV mode
    at = AppTest.from_file(str(root / "app.py"), default_timeout=30).run()
    at.segmented_control[0].set_value("Upload CSV").run()
    stUpInit = checkState(at, "Upload CSV initial")
    assert len(at.exception) == 0
    assert stUpInit["hasDisclaimer"]
    assert len(at.download_button) >= 1

    sampleBytes = (root / "samples" / "samplerecord.csv").read_bytes()
    at.file_uploader[0].upload("samplerecord.csv", sampleBytes, "text/csv").run()
    stUpValid = checkState(at, "Upload CSV valid sample")
    assert len(at.exception) == 0
    assert stUpValid["hasDisclaimer"]
    assert "Not available" in stUpValid["md"], "Expected Not available label card"
    assert "First positive label" not in stUpValid["md"], "Label marker text should not appear"
    assert "Highest risk level reached:" in stUpValid["info"]
    assert "hours since ICU admission (ICULOS)" in stUpValid["warn"]

    shortCsv = (
        "ICULOS,Age,Gender,HR,O2Sat,Temp,SBP,MAP,DBP,Resp\n"
        "1,55,1,82,98,37.0,118,84,70,18\n"
        "2,55,1,88,97,37.2,115,82,68,20\n"
        "3,55,1,95,96,37.5,110,78,65,22\n"
    ).encode("utf-8")
    at.file_uploader[0].upload("short.csv", shortCsv, "text/csv").run()
    stShort = checkState(at, "Upload CSV 3 rows")
    assert len(at.exception) == 0
    assert "fewer than 6 hours" in stShort["info"]

    badCsv = (
        "ICULOS,Age,Gender,HR,O2Sat,Temp,SBP,MAP,DBP\n"
        "1,55,1,82,98,37.0,118,84,70\n"
    ).encode("utf-8")
    at.file_uploader[0].upload("bad.csv", badCsv, "text/csv").run()
    stBad = checkState(at, "Upload CSV missing Resp")
    assert len(at.exception) == 0
    assert "Missing required column: Resp." in stBad["err"]

    # 3. Manual entry mode
    at = AppTest.from_file(str(root / "app.py"), default_timeout=30).run()
    at.segmented_control[0].set_value("Manual entry").run()
    stManInit = checkState(at, "Manual entry initial")
    assert len(at.exception) == 0
    assert stManInit["hasDisclaimer"]
    scoreButtons = [b for b in at.button if b.label == "Score"]
    assert len(scoreButtons) == 1
    scoreButtons[0].click().run()
    stManScored = checkState(at, "Manual entry after Score")
    assert len(at.exception) == 0
    assert stManScored["hasDisclaimer"]
    assert "Not available" in stManScored["md"]
    assert "Highest risk level reached:" in stManScored["info"]
    assert "hours since ICU admission (ICULOS)" in stManScored["warn"]

    print("ALL APPTEST CHECKS PASSED")


if __name__ == "__main__":
    runModeTests()
