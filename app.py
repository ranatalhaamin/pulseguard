# app.py - PulseGuard dashboard (run with: streamlit run app.py)
import csv
import io
import json
import os
import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from config import baseDir, dataProcessed, limits, modelsDir, outputsDir, target, vitals, windowHours
from src.explain import getBooster, getShapValues, topReasons
from src.features import addWindowFeatures
from src.newrecord import checkrecord, makesample, preparerecord, scorerecord

st.set_page_config(page_title="PulseGuard", page_icon="🫀", layout="wide")

# ---------- theme: follows .streamlit/config.toml (base = light or dark) ----------
themeName = st.get_option("theme.base") or "light"
isDark = themeName == "dark"

lightColors = {
    "canvas": "#F8F9FC", "sidebar": "#F2F4F6", "card": "#FFFFFF", "border": "#D0D7DD",
    "text": "#191C1E", "muted": "#40484D", "accent": "#00435A", "outline": "#70787D",
    "hover": "#F2F4F6", "inputBg": "#F2F4F6", "chip": "#E1F3FF", "chipText": "#003547",
    "pill": "#CBE3F2", "pillText": "#1D333E", "shadow": "0 1px 3px rgba(0,30,43,0.05)",
    "bannerBg": "#FFF8E6", "bannerText": "#5C3800", "bannerBorder": "#E5C17B",
    "Low": ("#0B4F39", "#E6F4EF", "#0F6B4E"),
    "Medium": ("#6B3800", "#FFF3DC", "#8A4B00"),
    "High": ("#7D1010", "#FDEAEA", "#A81818"),
    "up": "#C93B2B", "down": "#1A659E", "line": "#00435A", "grid": "#E7E8EB",
    "headFont": "Libre Franklin", "bodyFont": "Source Sans 3", "monoFont": "Source Code Pro",
    "fontLink": "family=Libre+Franklin:wght@600;700&family=Source+Sans+3:wght@400;600&family=Source+Code+Pro:wght@500;700",
}
darkColors = {
    "canvas": "#101416", "sidebar": "#161B1E", "card": "#1C2226", "border": "#2F3940",
    "text": "#E0E3E5", "muted": "#B4BFC6", "accent": "#88D0F4", "outline": "#5C676E",
    "hover": "#252C31", "inputBg": "#161B1E", "chip": "#1F3A48", "chipText": "#88D0F4",
    "pill": "#2B3A44", "pillText": "#CBE3F2", "shadow": "none",
    "bannerBg": "#2D2312", "bannerText": "#FAD084", "bannerBorder": "#6E521F",
    "Low": ("#8CE6C3", "#123328", "#5CD6A9"),
    "Medium": ("#FAD084", "#36260B", "#F5B851"),
    "High": ("#FFB4AB", "#3D1719", "#FF7B72"),
    "up": "#F07167", "down": "#64B5F6", "line": "#88D0F4", "grid": "#252C31",
    "headFont": "Albert Sans", "bodyFont": "PT Sans", "monoFont": "PT Mono",
    "fontLink": "family=Albert+Sans:wght@600;700&family=PT+Sans:wght@400;700&family=PT+Mono",
}
c = darkColors if isDark else lightColors
levelIcons = {"Low": "check_circle", "Medium": "warning", "High": "error"}

cssTemplate = """
<style>
@import url('https://fonts.googleapis.com/css2?@fontLink@&display=swap');
html, body, .stApp, [data-testid="stMarkdownContainer"] { font-family: '@bodyFont@', sans-serif; }
h1, h2, h3, .headfont { font-family: '@headFont@', sans-serif !important; }
.monofont { font-family: '@monoFont@', monospace; font-variant-numeric: tabular-nums; }
.icon { font-family: 'Material Symbols Rounded'; text-transform: none; white-space: nowrap; font-weight: normal; font-style: normal;
        font-size: 20px; line-height: 1; vertical-align: middle; letter-spacing: normal; }
.stApp { background: @canvas@; color: @text@; }
[data-testid="stHeader"] { background: transparent; }
.stAppDeployButton, [data-testid="stToolbar"] { display: none; }
.block-container { max-width: 1140px; padding: 24px 32px 32px 32px; }
[data-testid="stSidebar"] { background: @sidebar@; border-right: 1px solid @border@; }
[data-testid="stSidebar"] > div:first-child { padding-top: 8px; }

/* cards */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: @card@; border: 1px solid @border@ !important; border-radius: 12px;
  box-shadow: @shadow@; }
.card { background: @card@; border: 1px solid @border@; border-radius: 12px; padding: 20px;
        box-shadow: @shadow@; height: 100%; box-sizing: border-box; }
.resultcard { min-height: 156px; display: flex; flex-direction: column; justify-content: space-between; }
[data-testid="stHorizontalBlock"]:has(.resultcard) [data-testid="stColumn"] > div,
[data-testid="stHorizontalBlock"]:has(.resultcard) [data-testid="stElementContainer"],
[data-testid="stHorizontalBlock"]:has(.resultcard) [data-testid="stMarkdown"] { height: 100%; }
.cardlabel { display: flex; justify-content: space-between; align-items: center;
             font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase;
             color: @muted@; }
.cardnote { font-size: 13px; color: @muted@; margin-top: 6px; }
.cardtitle { font-family: '@headFont@', sans-serif; font-size: 16px; font-weight: 600; color: @text@; margin: 0; }
.cardsub { font-size: 13px; color: @muted@; margin: 2px 0 0 0; }
.bigscore { font-family: '@monoFont@', monospace; font-size: 32px; font-weight: 700;
            font-variant-numeric: tabular-nums; color: @text@; margin: 10px 0 4px 0; }
.pill { display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; font-weight: 700; }
.levelrow { display: flex; align-items: center; gap: 12px; margin: 10px 0 8px 0; }
.legendrow { display: flex; gap: 12px; font-size: 12px; color: @muted@; flex-wrap: wrap; align-items: center; }
.legendrow .icon { font-size: 15px; }

/* header */
.pagetitle { font-family: '@headFont@', sans-serif; font-size: 36px; font-weight: 700;
             letter-spacing: -0.5px; line-height: 44px; margin: 0; color: @text@; }
.pagesub { font-size: 15px; color: @muted@; margin: 4px 0 0 0; }
.patientpill { padding: 4px 12px; border-radius: 999px; background: @sidebar@; border: 1px solid @border@;
               font-family: '@monoFont@', monospace; font-size: 12px; color: @muted@; white-space: nowrap; }
.banner { display: flex; align-items: center; gap: 12px; padding: 12px 16px; border-radius: 8px;
          background: @bannerBg@; color: @bannerText@; border: 1px solid @bannerBorder@;
          font-weight: 600; font-size: 14px; margin: 16px 0 20px 0; }

/* sidebar parts */
.brandrow { display: flex; align-items: center; justify-content: space-between; padding: 8px 0 16px 0;
            border-bottom: 1px solid @border@; margin-bottom: 16px; }
.brandleft { display: flex; align-items: center; gap: 10px; }
.brandicon { width: 32px; height: 32px; border-radius: 4px; background: @accent@; color: @canvas@;
             display: flex; align-items: center; justify-content: center; }
.brandname { font-family: '@headFont@', sans-serif; font-weight: 600; font-size: 16px; line-height: 20px; color: @text@; }
.brandsub { font-size: 13px; color: @muted@; line-height: 16px; }
.chip { padding: 2px 8px; border-radius: 999px; background: @chip@; color: @chipText@; font-size: 12px; font-weight: 600; }
.notebox { display: flex; gap: 10px; padding: 14px; border-radius: 8px; background: @card@;
           border: 1px solid @border@; font-size: 13px; color: @muted@; margin-top: 8px; }
.notebox .icon { color: @accent@; }
.sidefoot { border-top: 1px solid @border@; margin-top: 24px; padding-top: 14px; font-size: 13px; color: @muted@; }
.sidefoot p { margin: 0 0 4px 0; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { font-size: 12px; font-weight: 600;
    letter-spacing: 0.08em; text-transform: uppercase; color: @muted@; }
[data-testid="stSidebar"] div[role="radiogroup"] { gap: 8px; }
[data-testid="stSidebar"] div[role="radiogroup"] > label { background: @card@; border: 1px solid @border@;
    border-radius: 8px; padding: 10px; width: 100%; transition: border-color 120ms ease-out; }
[data-testid="stSidebar"] div[role="radiogroup"] > label:hover { border-color: @outline@; }
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) { border-color: @accent@; }

/* expanders */
[data-testid="stExpander"] { background: @card@; border: 1px solid @border@; border-radius: 12px;
                             box-shadow: @shadow@; overflow: hidden; }
[data-testid="stExpander"] details { border: none; }
[data-testid="stExpander"] summary { padding: 14px 20px; transition: background 120ms ease-out; }
[data-testid="stExpander"] summary:hover { background: @hover@; }
[data-testid="stExpander"] summary p { font-family: '@headFont@', sans-serif; font-size: 16px; font-weight: 600; }
[data-testid="stExpander"] [data-testid="stWidgetLabel"] p { font-size: 12px; font-weight: 600; color: @muted@; }
[data-testid="stNumberInput"] input { font-family: '@monoFont@', monospace; font-variant-numeric: tabular-nums; }

/* shap rows */
.shaprow { display: grid; grid-template-columns: 34% 50% 12%; align-items: center; gap: 12px; margin-bottom: 10px; }
.shaplabel { text-align: right; font-size: 13px; color: @text@; }
.shaptrack { display: grid; grid-template-columns: 1fr 1fr; height: 24px; background: @sidebar@; border-radius: 4px; }
.shapleft { border-right: 1px solid @outline@; display: flex; justify-content: flex-end; align-items: center; padding-right: 2px; }
.shapright { display: flex; align-items: center; padding-left: 2px; }
.barup { height: 16px; background: @up@; border-radius: 0 4px 4px 0; }
.bardown { height: 16px; background: @down@; border-radius: 4px 0 0 4px; }
.shapvalue { font-family: '@monoFont@', monospace; font-size: 12px; font-variant-numeric: tabular-nums; }
.keybox { border-top: 1px solid @border@; padding-top: 12px; margin-top: 8px; font-size: 13px; color: @muted@; }
.keybox ul { margin: 6px 0 0 0; padding-left: 18px; }
.keybox li { margin-bottom: 4px; }
.keybox strong { color: @text@; }
.keylegend { display: flex; gap: 16px; font-size: 12px; font-weight: 600; }
.swatch { width: 12px; height: 12px; border-radius: 2px; display: inline-block; margin-right: 6px; vertical-align: middle; }

/* reliability table */
.reltable { width: 100%; border-collapse: collapse; text-align: left; }
.reltable th { font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase;
               color: @muted@; padding: 8px 16px 8px 0; border-bottom: 1px solid @border@; }
.reltable td { padding: 10px 16px 10px 0; border-bottom: 1px solid @border@; color: @text@; }
.reltable td.num { font-family: '@monoFont@', monospace; font-variant-numeric: tabular-nums; }
.footline { border-top: 1px solid @border@; margin-top: 24px; padding-top: 12px; display: flex;
            justify-content: space-between; flex-wrap: wrap; gap: 8px; font-size: 13px; color: @muted@; }
</style>
"""
css = cssTemplate
for key, value in c.items():
    if isinstance(value, str):
        css = css.replace("@" + key + "@", value)
st.markdown(css, unsafe_allow_html=True)

# ---------- words a nurse can read ----------
suffixWords = {"mean": "6h mean",
               "min": "lowest in last " + str(windowHours) + " hours",
               "max": "highest in last " + str(windowHours) + " hours",
               "change": "change over " + str(windowHours) + " hours"}


def friendlyName(feature):
    if feature == "ICULOS":
        return "Hours in ICU"
    for vital in vitals:
        if feature == vital:
            return vital + " (now)"
        if feature.startswith(vital) and feature[len(vital):] in suffixWords:
            return vital + " " + suffixWords[feature[len(vital):]]
    return feature


def niceNumber(value):
    value = float(value)
    return str(int(round(value))) if abs(value - round(value)) < 0.05 else str(round(value, 1))


def icon(name, extra=""):
    return "<span class='icon' " + extra + ">" + name + "</span>"


@st.cache_resource
def loadEverything():
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)
    with open(os.path.join(modelsDir, "risktiers.json")) as file:
        tiers = json.load(file)
    medians = pd.read_csv(os.path.join(modelsDir, "trainmedians.csv"), index_col=0).iloc[:, 0]
    model = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))
    booster = getBooster(model)
    table = pd.read_parquet(os.path.join(dataProcessed, "test.parquet"))
    return model, booster, featureNames, tiers, medians, table


def findLevel(score, tiers):
    if score >= tiers["high"]:
        return "High"
    if score >= tiers["medium"]:
        return "Medium"
    return "Low"


def badge(level):
    text, back, line = c[level]
    return ("<span class='pill' style='padding:6px 14px;background:" + back + ";color:" + text
            + ";border:1px solid " + line + "'>" + icon(levelIcons[level]) + level.upper() + "</span>")


def chartLayout(height):
    return dict(paper_bgcolor=c["card"], plot_bgcolor=c["card"], height=height,
                font=dict(family=c["bodyFont"] + ", sans-serif", size=13, color=c["text"]),
                margin=dict(l=44, r=96, t=30, b=36), hovermode="x unified",
                xaxis=dict(showgrid=False, linecolor=c["grid"], tickfont=dict(color=c["muted"]),
                           title=dict(text="Hour of stay", font=dict(color=c["muted"]))),
                yaxis=dict(showgrid=True, gridcolor=c["grid"], zeroline=False,
                           tickfont=dict(color=c["muted"])),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))


chartConfig = {"displayModeBar": False}


def readTextValue(table, filterCol, filterText, valueCol, digits=4):
    try:
        if filterCol not in table.columns or valueCol not in table.columns:
            return "not available"
        match = table[table[filterCol].astype(str).str.contains(filterText, regex=False)]
        if len(match) == 0:
            return "not available"
        val = match[valueCol].iloc[0]
        if pd.isna(val):
            return "not available"
        if digits == 0:
            return str(int(val))
        return format(float(val), "." + str(digits) + "f")
    except Exception:
        return "not available"


def buildReadBeforeUse():
    timePath = os.path.join(outputsDir, "timecheck.csv")
    testPath = os.path.join(outputsDir, "testscores.csv")
    leadPath = os.path.join(outputsDir, "leadtime.csv")

    allPr, noTimePr, onlyTimePr = "not available", "not available", "not available"
    if os.path.exists(timePath):
        try:
            timeTable = pd.read_csv(timePath)
            allPr = readTextValue(timeTable, "model", "Saved XGBoost", "prAuc", 4)
            noTimePr = readTextValue(timeTable, "model", "without ICULOS", "prAuc", 4)
            onlyTimePr = readTextValue(timeTable, "model", "ICULOS alone", "prAuc", 4)
        except Exception:
            pass

    testPrec, testRec = "not available", "not available"
    if os.path.exists(testPath):
        try:
            scoreTbl = pd.read_csv(testPath)
            testPrec = readTextValue(scoreTbl, "model", "XGBoost", "precision", 4)
            testRec = readTextValue(scoreTbl, "model", "XGBoost", "recall", 4)
        except Exception:
            pass

    highBefore, highNever, medBefore, medNever = "not available", "not available", "not available", "not available"
    if os.path.exists(leadPath):
        try:
            leadTbl = pd.read_csv(leadPath)
            highBefore = readTextValue(leadTbl, "threshold", "High", "alarmedBefore", 0)
            highNever = readTextValue(leadTbl, "threshold", "High", "neverAlarmed", 0)
            medBefore = readTextValue(leadTbl, "threshold", "Medium", "alarmedBefore", 0)
            medNever = readTextValue(leadTbl, "threshold", "Medium", "neverAlarmed", 0)
        except Exception:
            pass

    return [
        "Research prototype on recorded, de-identified data. Not for diagnosis, triage or treatment.",
        "The score is not a percent chance of sepsis.",
        "Hours in ICU (ICULOS) strongly affects the score. **Validation** PR-AUC: all features = "
        + allPr + ", without ICULOS = " + noTimePr + ", ICULOS alone = " + onlyTimePr + ".",
        "Precision is low: on the sealed **test** set, XGBoost precision = " + testPrec
        + " and recall = " + testRec + ". Many High and Medium hours are false alarms.",
        "Lead time on the sealed **test** set: at the High threshold, " + highBefore
        + " sepsis patients had an alarm before the label and " + highNever
        + " never did (at Medium: " + medBefore + " before and " + medNever
        + " never). Early alarms are not all true warnings, and SepsisLabel starts 6 hours before clinical sepsis onset.",
        "Trained and tested on one dataset (PhysioNet 2019, Training Set A only). It has not been tested on other hospitals.",
        "Missing readings are filled with the last known value or the training median.",
    ]


def firstHourAt(hours, scores, cut):
    for h, s in zip(hours, scores):
        if float(s) >= cut:
            return int(h)
    return None


def buildChartBanner(firstHighHour, firstLabelHour, labelVisible):
    if firstLabelHour == 0:
        if firstHighHour is not None:
            return ("First High alarm at hour " + str(firstHighHour)
                    + ". This patient was already positive at the first recorded hour (hour 0).")
        return "No High alarm up to this hour. This patient was already positive at the first recorded hour (hour 0)."

    if labelVisible and firstLabelHour is not None:
        if firstHighHour is not None:
            if firstHighHour < firstLabelHour:
                diff = firstLabelHour - firstHighHour
                unit = "hour" if diff == 1 else "hours"
                return ("First High alarm at hour " + str(firstHighHour) + ", first positive label at hour "
                        + str(firstLabelHour) + ", " + str(diff) + " " + unit + " earlier.")
            return ("First High alarm at hour " + str(firstHighHour)
                    + ", at or after first positive label at hour " + str(firstLabelHour) + ".")
        return "No High alarm up to this hour. First positive label at hour " + str(firstLabelHour) + "."

    if firstHighHour is not None:
        return "First High alarm at hour " + str(firstHighHour) + "."
    return "No High alarm up to this hour."


def boldList(items):
    return ", ".join("<strong>" + friendlyName(r.feature) + " = " + niceNumber(r.value) + "</strong>"
                     for r in items)


# read uploaded csv in memory without mangling duplicate header names
def readCsvBytes(rawBytes):
    try:
        text = rawBytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = rawBytes.decode("latin-1")
    if not text.strip():
        return pd.DataFrame()
    firstRow = next(csv.reader([text.splitlines()[0]]))
    rawTable = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    if len(firstRow) == len(rawTable.columns):
        rawTable.columns = firstRow
    return rawTable


# build a 6-row starter table for manual entry so users can score right away
def makeManualStarter():
    sample = makesample().iloc[:6].copy()
    cols = vitals + ["Age", "Gender", "ICULOS"]
    return sample[cols].reset_index(drop=True)


# prepare a validated custom stay in memory using the same fill steps as training
def prepareCustomStay(cleanTable, medians):
    work = cleanTable.copy()
    work[vitals] = work[vitals].ffill()
    work[vitals] = work[vitals].fillna(medians[vitals])
    work["patientId"] = "newrecord"
    work["hour"] = range(len(work))
    return work


# shared header banner and limitations expander kept visible in every mode
def renderHeader(pillText):
    st.markdown(
        "<div style='display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap'>"
        "<div><h1 class='pagetitle'>PulseGuard</h1><p class='pagesub'>Explainable early warning prototype for ICU "
        "sepsis risk using XGBoost and SHAP feature attributions.</p></div>"
        "<span class='patientpill'>" + pillText + "</span></div>"
        "<div class='banner' role='alert'>" + icon("science", "style='font-size:22px'")
        + "<span>Research use only. Not for diagnosis, triage or treatment.</span></div>",
        unsafe_allow_html=True)
    st.caption("Please read the limitations before interpreting a score.")
    with st.expander("Read before use", expanded=False, icon=":material/menu_book:"):
        st.markdown("\n".join("- " + line for line in buildReadBeforeUse()))


# shared what-if panel limited to config.limits
def renderWhatIf(stay, originalRow, recordKey):
    with st.expander("What if? Change the latest vitals", expanded=False, icon=":material/tune:"):
        st.caption("Edit the values for the chosen hour and watch the risk change. Earlier hours stay as they are.")
        rowOne = st.columns(4)
        for box, vital in zip(rowOne, vitals[:4]):
            low, high = limits[vital]
            startValue = min(max(float(originalRow[vital]), float(low)), float(high))
            newValue = box.number_input(vital, min_value=float(low), max_value=float(high),
                                        value=startValue, format="%.1f", key=vital + recordKey)
            stay.loc[stay.index[-1], vital] = newValue
        rowTwo = st.columns(4)
        for box, vital in zip(rowTwo, vitals[4:]):
            low, high = limits[vital]
            startValue = min(max(float(originalRow[vital]), float(low)), float(high))
            newValue = box.number_input(vital, min_value=float(low), max_value=float(high),
                                        value=startValue, format="%.1f", key=vital + recordKey)
            stay.loc[stay.index[-1], vital] = newValue
    edited = any(float(stay.iloc[-1][vital]) != float(originalRow[vital]) for vital in vitals)
    return stay, edited


# shared three result cards
def renderCards(score, level, hour, tiers, labelText, labelNote):
    mediumText = format(tiers["medium"], ".2f")
    highText = format(tiers["high"], ".2f")
    first, second, third = st.columns(3)
    first.markdown(
        "<div class='card resultcard'><div class='cardlabel'><span>Risk score (0 to 1)</span>" + icon("analytics")
        + "</div><div class='bigscore'>" + format(score, ".3f") + "</div>"
        "<div class='cardnote'>Model ranking score at Hour " + str(hour) + " (not a probability)</div></div>",
        unsafe_allow_html=True)
    second.markdown(
        "<div class='card resultcard'><div class='cardlabel'><span>Risk level</span>" + icon("shield") + "</div>"
        "<div class='levelrow'>" + badge(level) + "<span class='cardnote' style='margin:0'>"
        + ("Score &ge; " + highText if level == "High" else
           "Score " + mediumText + " to " + highText if level == "Medium" else "Score &lt; " + mediumText)
        + "</span></div><div class='legendrow'>"
        "<span style='color:" + c["Low"][2] + "'>" + icon("check_circle") + " <span style='color:" + c["muted"]
        + "'>Low &lt; " + mediumText + "</span></span>"
        "<span style='color:" + c["Medium"][2] + "'>" + icon("warning") + " <span style='color:" + c["muted"]
        + "'>Med " + mediumText + "–" + highText + "</span></span>"
        "<span style='color:" + c["High"][2] + "'>" + icon("error") + " <span style='color:" + c["muted"]
        + "'>High &ge; " + highText + "</span></span></div></div>",
        unsafe_allow_html=True)
    third.markdown(
        "<div class='card resultcard'><div class='cardlabel'><span>Dataset label at this hour</span>" + icon("dataset")
        + "</div><div class='levelrow'><span class='pill' style='padding:6px 12px;background:" + c["pill"]
        + ";color:" + c["pillText"] + "'>" + icon("fact_check") + labelText + "</span></div>"
        "<div class='cardnote'>" + labelNote + "</div></div>", unsafe_allow_html=True)


# shared risk score chart and vital trend chart
def renderCharts(hours, scores, featureTable, tiers, chartKey, firstLabelHour, labelVisible, isCustom):
    mediumText = format(tiers["medium"], ".2f")
    highText = format(tiers["high"], ".2f")
    leftChart, rightChart = st.columns(2)

    with leftChart.container(border=True):
        st.markdown("<p class='cardtitle'>Risk score over the stay</p><p class='cardsub'>Hours "
                    + str(hours[0]) + " to " + str(hours[-1]) + " · Thresholds at " + mediumText
                    + " (Medium) and " + highText + " (High)</p>", unsafe_allow_html=True)
        firstMedHour = firstHourAt(hours, scores, tiers["medium"])
        firstHighHour = firstHourAt(hours, scores, tiers["high"])

        riskFigure = go.Figure()
        riskFigure.add_trace(go.Scatter(x=hours, y=list(scores), mode="lines+markers", name="Risk score",
                                        showlegend=False, line=dict(color=c["line"], width=2.5),
                                        marker=dict(size=5), hovertemplate="%{y:.3f}"))
        riskFigure.add_hline(y=tiers["medium"], line_dash="dash", line_color=c["Medium"][2],
                             annotation_text="Medium " + mediumText, annotation_position="right")
        riskFigure.add_hline(y=tiers["high"], line_dash="dash", line_color=c["High"][2],
                             annotation_text="High " + highText, annotation_position="right")

        if firstMedHour is not None:
            riskFigure.add_trace(go.Scatter(
                x=[firstMedHour, firstMedHour], y=[0, 1], mode="lines", name="First Medium",
                line=dict(color=c["Medium"][2], width=1.5, dash="dot"), hoverinfo="skip"))
        if firstHighHour is not None:
            riskFigure.add_trace(go.Scatter(
                x=[firstHighHour, firstHighHour], y=[0, 1], mode="lines", name="First High",
                line=dict(color=c["High"][2], width=2, dash="solid"), hoverinfo="skip"))
        if (not isCustom) and labelVisible and firstLabelHour > 0:
            riskFigure.add_trace(go.Scatter(
                x=[firstLabelHour, firstLabelHour], y=[0, 1], mode="lines", name="First positive label",
                line=dict(color=c["text"], width=2, dash="dash"), hoverinfo="skip"))

        riskFigure.update_layout(**chartLayout(330))
        riskFigure.update_layout(
            showlegend=True,
            margin=dict(l=44, r=96, t=54, b=36),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=12)))
        riskFigure.update_yaxes(range=[0, 1], title=dict(text="Risk score", font=dict(color=c["muted"])))
        st.plotly_chart(riskFigure, width="stretch", config=chartConfig)
        if isCustom:
            st.info(buildChartBanner(firstHighHour, None, False))
            st.caption("Custom record: no sepsis label is available. Early alarms are not all true warnings.")
        else:
            st.info(buildChartBanner(firstHighHour, firstLabelHour, labelVisible))
            st.caption("Selected test set example, not typical performance. Early alarms are not all true warnings. "
                       "SepsisLabel starts 6 hours before clinical onset.")

    with rightChart.container(border=True):
        titleBox, pickBox = st.columns([3, 2])
        vitalChoice = pickBox.selectbox("Vital sign to plot", vitals, key="vital" + chartKey,
                                        label_visibility="collapsed")
        titleBox.markdown("<p class='cardtitle'>Vital sign over the stay</p><p class='cardsub'>Hourly reading vs. "
                          + str(windowHours) + "-hour rolling average</p>", unsafe_allow_html=True)
        vitalFigure = go.Figure()
        vitalFigure.add_trace(go.Scatter(x=hours, y=list(featureTable[vitalChoice]), mode="lines+markers",
                                         name=vitalChoice, line=dict(color=c["line"], width=2.5),
                                         marker=dict(size=5)))
        vitalFigure.add_trace(go.Scatter(x=hours, y=list(featureTable[vitalChoice + "mean"]), mode="lines",
                                         name=str(windowHours) + "h avg",
                                         line=dict(color=c["muted"], dash="dot", width=2)))
        vitalFigure.update_layout(**chartLayout(330))
        vitalFigure.update_layout(
            margin=dict(l=44, r=24, t=48, b=36),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
        st.plotly_chart(vitalFigure, width="stretch", config=chartConfig)
        st.caption("Missing readings use the last known value. At the start of a stay they use the "
                   "training median, so early jumps may not be real.")


# shared SHAP card
def renderShapCard(reasons, hour):
    biggest = float(reasons["push"].abs().max()) or 1.0
    rowsHtml = ""
    for r in reasons.itertuples():
        width = str(round(100 * abs(float(r.push)) / biggest * 0.95, 1)) + "%"
        label = friendlyName(r.feature) + " = " + niceNumber(r.value)
        if r.push > 0:
            track = ("<div class='shapleft'></div><div class='shapright'><div class='barup' style='width:"
                     + width + "'></div></div>")
            color, sign = c["up"], "+"
        else:
            track = ("<div class='shapleft'><div class='bardown' style='width:" + width
                     + "'></div></div><div class='shapright'></div>")
            color, sign = c["down"], "-"
        rowsHtml += ("<div class='shaprow'><span class='shaplabel'>" + label + "</span><div class='shaptrack'>"
                     + track + "</div><span class='shapvalue' style='color:" + color + "'>" + sign
                     + format(abs(float(r.push)), ".2f") + "</span></div>")

    raisers = [r for r in reasons.itertuples() if r.push > 0][:4]
    lowerers = [r for r in reasons.itertuples() if r.push < 0][:3]

    keyHtml = "<ul>"
    if len(raisers) == 1:
        keyHtml += "<li>" + boldList(raisers) + " is the main signal pushing the score up.</li>"
    elif len(raisers) > 1:
        keyHtml += "<li>" + boldList(raisers) + " are the main signals pushing the score up.</li>"
    else:
        keyHtml += "<li>No top signals push the score up at this hour.</li>"
    if len(lowerers) == 1:
        keyHtml += "<li>" + boldList(lowerers) + " pushes the score down.</li>"
    elif len(lowerers) > 1:
        keyHtml += "<li>" + boldList(lowerers) + " push the score down.</li>"
    else:
        keyHtml += "<li>No top signals push the score down at this hour.</li>"
    keyHtml += ("<li>Hours in ICU is the strongest single signal in this model overall. It reflects that sepsis "
                "tends to appear later in a stay, and is not a bedside measurement.</li></ul>")

    st.markdown(
        "<div class='card'><div style='display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;"
        "margin-bottom:16px'><div><p class='cardtitle'>Why this score?</p><p class='cardsub'>Top 8 SHAP feature "
        "contributions at Hour " + str(hour) + "</p></div><div class='keylegend'><span style='color:" + c["up"]
        + "'><span class='swatch' style='background:" + c["up"] + "'></span>Raises risk</span><span style='color:"
        + c["down"] + "'><span class='swatch' style='background:" + c["down"] + "'></span>Lowers risk</span></div></div>"
        + rowsHtml + "<div class='keybox'><strong style='font-size:12px'>Key drivers in plain language</strong>"
        + keyHtml + "</div></div>", unsafe_allow_html=True)


# shared output flow for validated custom records (Upload CSV or Manual entry)
def renderCustomResults(cleanTable, warningsList, fillInfo, recordLabel, recordKey, medians, model, booster, featureNames, tiers):
    if warningsList:
        st.warning("\n".join("- " + w for w in warningsList))
    if len(cleanTable) < 6:
        st.info("This record has fewer than 6 hours. The 6-hour window features are based on limited history.")

    st.success(str(len(cleanTable)) + " hours loaded. " + str(fillInfo["ffill"])
               + " values filled by last known value, " + str(fillInfo["median"]) + " by training median.")

    # score all hours once to report the highest risk level reached across the record
    fullFeatures, _ = preparerecord(cleanTable)
    fullScored = scorerecord(fullFeatures)
    peakIdx = int(fullScored["score"].idxmax())
    peakLevel = str(fullScored.loc[peakIdx, "level"])
    peakHour = int(fullScored.loc[peakIdx, "hour"])

    st.warning("This model relies heavily on hours since ICU admission (ICULOS). Treat early-stay alerts with extra caution.")
    st.info("Highest risk level reached: " + peakLevel + " at hour " + str(peakHour) + ".")

    stayAllCustom = prepareCustomStay(cleanTable, medians)
    lastCustomHour = len(stayAllCustom) - 1
    if lastCustomHour > 0:
        customHour = st.sidebar.slider("Hour of ICU stay", 0, lastCustomHour, lastCustomHour, key=recordKey + "Hour")
    else:
        customHour = 0

    st.sidebar.markdown(
        "<div class='notebox'>" + icon("info") + "<span>Only vital signs recorded up to <strong>Hour "
        + str(customHour) + "</strong> are used for this prediction. The dashboard never looks ahead. "
        "The slider hour counts recorded rows from 0 and can differ from <strong>Hours in ICU</strong> (ICULOS).</span></div>",
        unsafe_allow_html=True)

    stay = stayAllCustom.iloc[: customHour + 1].copy()
    originalRow = stayAllCustom.iloc[customHour]
    stay, edited = renderWhatIf(stay, originalRow, recordKey + str(customHour))

    featureTable = addWindowFeatures(stay)
    scores = model.predict_proba(featureTable[featureNames])[:, 1]
    score = float(scores[-1])
    level = findLevel(score, tiers)
    row = featureTable[featureNames].iloc[[-1]]
    values, start = getShapValues(booster, row)
    reasons = topReasons(values[0], row.iloc[0], 8)

    labelNote = "Custom record has no true sepsis label."
    if edited:
        labelNote += " Vitals were edited, so the score is a what if."
    renderCards(score, level, customHour, tiers, "Not available", labelNote)
    st.write("")
    renderCharts(list(featureTable["hour"]), scores, featureTable, tiers, recordKey, None, False, True)
    st.write("")
    renderShapCard(reasons, customHour)


# ---------- load ----------
try:
    model, booster, featureNames, tiers, medians, table = loadEverything()
except Exception as problem:
    st.error("Some project files are missing. Run the earlier phases first. Details: " + str(problem))
    st.stop()

testFile = os.path.join(outputsDir, "testscores.csv")
rocText, prText = "", ""
if os.path.exists(testFile):
    scoreTable = pd.read_csv(testFile)
    boostRow = scoreTable[scoreTable["model"] == "XGBoost"]
    if len(boostRow) > 0:
        rocText = "ROC-AUC " + format(float(boostRow["rocAuc"].iloc[0]), ".2f")
        prText = "PR-AUC " + format(float(boostRow["prAuc"].iloc[0]), ".2f")
qualityText = rocText + " · " + prText if rocText else ""

# ---------- sidebar branding ----------
st.sidebar.markdown(
    "<div class='brandrow'><div class='brandleft'><div class='brandicon'>" + icon("monitor_heart")
    + "</div><div><div class='brandname'>PulseGuard</div><div class='brandsub'>ICU Sepsis Prototype</div></div></div>"
    "<span class='chip'>v1.0</span></div>", unsafe_allow_html=True)

# ---------- top mode selector ----------
modeChoice = st.segmented_control(
    "Input mode",
    ["Test patient", "Upload CSV", "Manual entry"],
    default="Test patient",
    key="inputMode",
)
if modeChoice is None:
    modeChoice = "Test patient"

# ==============================================================================
# MODE 1: TEST PATIENT (existing behaviour kept identical)
# ==============================================================================
if modeChoice == "Test patient":
    everSick = table.groupby("patientId")[target].max()
    stayLengths = table.groupby("patientId").size()
    idLookup = {str(pid).lower(): pid for pid in everSick.index}

    searchText = st.sidebar.text_input("Search patient ID", placeholder="e.g. p000203", key="searchPatientId")
    st.sidebar.caption("Only de-identified test set patients can be searched.")

    cleanQuery = searchText.strip().lower().replace(" ", "")
    if cleanQuery:
        if cleanQuery in idLookup:
            matchedId = idLookup[cleanQuery]
            matchedGroup = "Developed sepsis" if int(everSick[matchedId]) == 1 else "Did not develop sepsis"
            if st.session_state.get("lastSearchId") != cleanQuery:
                st.session_state["lastSearchId"] = cleanQuery
                st.session_state["patientGroup"] = matchedGroup
                st.session_state["selectedPatient"] = matchedId
                st.session_state["hour" + matchedId] = 0
        else:
            st.sidebar.warning("Patient not found in the test set (3,051 patients).")
    else:
        st.session_state["lastSearchId"] = ""

    group = st.sidebar.radio("Patient group", ["Developed sepsis", "Did not develop sepsis"], key="patientGroup")
    wanted = 1 if group == "Developed sepsis" else 0
    patientIds = sorted(everSick[everSick == wanted].index)
    if st.session_state.get("selectedPatient") not in patientIds:
        st.session_state["selectedPatient"] = patientIds[0]
    patientId = st.sidebar.selectbox("Patient ID", patientIds,
                                     format_func=lambda one: one + " (" + str(int(stayLengths[one])) + "h stay)",
                                     key="selectedPatient")

    stayAll = table[table["patientId"] == patientId].sort_values("hour").reset_index(drop=True)
    lastHour = len(stayAll) - 1
    sickHours = stayAll.index[stayAll[target] == 1]
    defaultHour = int(sickHours[0]) if len(sickHours) > 0 else lastHour
    if lastHour > 0:
        hourKey = "hour" + patientId
        if hourKey not in st.session_state:
            st.session_state[hourKey] = defaultHour
        hour = st.sidebar.slider("Hour of ICU stay", 0, lastHour, key=hourKey)
    else:
        hour = 0
    st.sidebar.markdown(
        "<div class='notebox'>" + icon("info") + "<span>Only vital signs recorded up to <strong>Hour "
        + str(hour) + "</strong> are used for this prediction. The dashboard never looks ahead. "
        "The slider hour counts recorded rows from 0 and can differ from <strong>Hours in ICU</strong> (ICULOS).</span></div>",
        unsafe_allow_html=True)

    renderHeader("Patient " + patientId + " · Hour " + str(hour))

    stay = stayAll.iloc[: hour + 1].copy()
    originalRow = stayAll.iloc[hour]
    stay, edited = renderWhatIf(stay, originalRow, patientId + str(hour))

    featureTable = addWindowFeatures(stay)
    scores = model.predict_proba(featureTable[featureNames])[:, 1]
    score = float(scores[-1])
    level = findLevel(score, tiers)
    row = featureTable[featureNames].iloc[[-1]]
    values, start = getShapValues(booster, row)
    reasons = topReasons(values[0], row.iloc[0], 8)

    labelText = "Sepsis" if int(originalRow[target]) == 1 else "No sepsis"
    if len(sickHours) > 0:
        firstPosHour = int(stayAll.loc[stayAll[target] == 1, "hour"].iloc[0])
        labelNote = ("First positive label at hour " + str(firstPosHour)
                     + ". Dataset label shown for comparison only. The model never sees it.")
    else:
        labelNote = "Dataset label shown for comparison only. The model never sees it."
    if edited:
        labelNote += " Vitals were edited, so the score is a what if."

    renderCards(score, level, hour, tiers, labelText, labelNote)
    st.write("")

    firstLabelHour = int(stayAll.loc[stayAll[target] == 1, "hour"].iloc[0]) if len(sickHours) > 0 else None
    labelVisible = (firstLabelHour is not None) and (firstLabelHour <= hour)
    renderCharts(list(featureTable["hour"]), scores, featureTable, tiers, patientId, firstLabelHour, labelVisible, False)
    st.write("")
    renderShapCard(reasons, hour)
    st.write("")

    # ---------- how reliable ----------
    with st.expander("How reliable are the levels?", expanded=False, icon=":material/fact_check:"):
        tierFile = os.path.join(outputsDir, "risktiers.csv")
        highRate = ""
        if os.path.exists(tierFile):
            reliability = pd.read_csv(tierFile)
            body = ""
            for r in reliability.itertuples():
                textColor = c[r.tier][0]
                body += ("<tr><td style='font-weight:700;color:" + textColor + "'>" + str(r.tier)
                         + "</td><td class='num'>" + format(float(r.shareOfHours), ".1f") + "%</td><td class='num'>"
                         + format(float(r.sepsisRate), ".2f") + "%</td></tr>")
                if r.tier == "High":
                    highRate = format(float(r.sepsisRate), ".2f") + "%"
            st.markdown("<p style='font-size:13px;color:" + c["muted"] + ";margin:0 0 8px 0'>Results on the sealed "
                        "test data.</p><table class='reltable'><thead><tr><th>Level</th><th>Share of hours</th>"
                        "<th>Sepsis hours inside the level</th></tr></thead><tbody>" + body + "</tbody></table>",
                        unsafe_allow_html=True)
        sentence = "Most High alarms are still false alarms"
        if highRate:
            sentence += ": only " + highRate + " of hours in the High level are sepsis hours"
        st.markdown("<p style='font-size:13px;color:" + c["muted"] + ";margin-top:12px'>" + sentence
                    + ". Medium catches about 60 percent of sepsis hours on validation data. This tool can support "
                    "a clinician, never replace one.</p>", unsafe_allow_html=True)

    st.write("")

    # ---------- model performance ----------
    def htmlTable(titleText, noteText, headers, rowsHtml):
        headHtml = "".join("<th>" + h + "</th>" for h in headers)
        return ("<p style='font-size:14px;font-weight:600;color:" + c["text"] + ";margin:14px 0 2px 0'>"
                + titleText + "</p><p style='font-size:13px;color:" + c["muted"] + ";margin:0 0 8px 0'>"
                + noteText + "</p><div style='overflow-x:auto'><table class='reltable'><thead><tr>"
                + headHtml + "</tr></thead><tbody>" + rowsHtml + "</tbody></table></div>")

    with st.expander("Model performance", expanded=False, icon=":material/monitoring:"):
        valFile = os.path.join(outputsDir, "validationdetails.csv")
        if os.path.exists(valFile):
            valTable = pd.read_csv(valFile)
            valRows = ""
            for r in valTable.itertuples():
                valRows += ("<tr><td><strong>" + str(r.model) + "</strong></td><td class='num'>"
                            + format(float(r.alarmLevel), ".3f") + "</td><td class='num'>"
                            + format(float(r.accuracy), ".4f") + "</td><td class='num'>"
                            + format(float(r.precision), ".4f") + "</td><td class='num'>"
                            + format(float(r.recall), ".4f") + "</td><td class='num'>"
                            + format(float(r.f1), ".4f") + "</td><td class='num'>"
                            + format(float(r.rocAuc), ".4f") + "</td><td class='num'>"
                            + format(float(r.prAuc), ".4f") + "</td><td class='num'>"
                            + format(int(r.tn), ",") + " / " + format(int(r.fp), ",") + " / "
                            + format(int(r.fn), ",") + " / " + format(int(r.tp), ",") + "</td></tr>")
            st.markdown(htmlTable(
                "Validation results — 3 models (threshold tuning split)",
                "Validation set (3,050 patients, 117,473 hours). Alarm levels were chosen on this split only.",
                ["Model", "Alarm cut", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "PR-AUC", "TN / FP / FN / TP"],
                valRows), unsafe_allow_html=True)

        timeFile = os.path.join(outputsDir, "timecheck.csv")
        if os.path.exists(timeFile):
            timeTable = pd.read_csv(timeFile)
            timeRows = ""
            for r in timeTable.itertuples():
                timeRows += ("<tr><td><strong>" + str(r.model) + "</strong></td><td class='num'>"
                             + str(int(r.features)) + "</td><td class='num'>"
                             + format(float(r.rocAuc), ".4f") + "</td><td class='num'>"
                             + format(float(r.prAuc), ".4f") + "</td></tr>")
            st.markdown(htmlTable(
                "Validation results — ICULOS check (validation split only)",
                "Compares the saved XGBoost against a temporary XGBoost without ICULOS and a simple ICULOS-only model on validation data.",
                ["Model", "Features", "ROC-AUC", "PR-AUC"],
                timeRows), unsafe_allow_html=True)

        testPerfFile = os.path.join(outputsDir, "testscores.csv")
        if os.path.exists(testPerfFile):
            testPerfTable = pd.read_csv(testPerfFile)
            testRows = ""
            for r in testPerfTable.itertuples():
                testRows += ("<tr><td><strong>" + str(r.model) + "</strong></td><td class='num'>"
                             + format(float(r.alarmLevel), ".3f") + "</td><td class='num'>"
                             + format(float(r.accuracy), ".4f") + "</td><td class='num'>"
                             + format(float(r.precision), ".4f") + "</td><td class='num'>"
                             + format(float(r.recall), ".4f") + "</td><td class='num'>"
                             + format(float(r.f1), ".4f") + "</td><td class='num'>"
                             + format(float(r.rocAuc), ".4f") + "</td><td class='num'>"
                             + format(float(r.prAuc), ".4f") + "</td><td class='num'>"
                             + format(float(r.sepsisPatientsCaught) * 100, ".1f") + "%</td><td class='num'>"
                             + format(float(r.normalPatientsAlarmed) * 100, ".1f") + "%</td></tr>")
            st.markdown(htmlTable(
                "Test results — 3 models (sealed test set)",
                "Sealed test set (3,051 patients, 118,675 hours). Thresholds from validation were applied unchanged.",
                ["Model", "Alarm cut", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "PR-AUC", "Sepsis caught", "Normal alarmed"],
                testRows), unsafe_allow_html=True)

        leadFile = os.path.join(outputsDir, "leadtime.csv")
        if os.path.exists(leadFile):
            leadTable = pd.read_csv(leadFile)
            leadRows = ""
            for r in leadTable.itertuples():
                textColor = c[r.threshold][0]
                leadRows += ("<tr><td style='font-weight:700;color:" + textColor + "'>" + str(r.threshold)
                             + "</td><td class='num'>" + format(float(r.cut), ".4f") + "</td><td class='num'>"
                             + str(int(r.labelledAtStart)) + "</td><td class='num'>"
                             + str(int(r.alarmedBefore)) + "</td><td class='num'>"
                             + str(int(r.alarmedAtOrAfter)) + "</td><td class='num'>"
                             + str(int(r.neverAlarmed)) + "</td><td class='num'>"
                             + str(round(float(r.medianWarning), 1)) + "h (" + str(int(r.minWarning))
                             + "–" + str(int(r.maxWarning)) + "h)</td><td class='num'>"
                             + str(int(r.over48HoursEarly)) + "</td><td class='num'>"
                             + format(float(r.normalPatientsAlarmedShare) * 100, ".2f") + "%</td></tr>")
            st.markdown(htmlTable(
                "Test results — Alarm lead time for sepsis patients (XGBoost, sealed test set)",
                "Out of 293 test sepsis patients, those already labelled 1 at their first hour are counted separately; timing covers the remaining 265 patients.",
                ["Level", "Cut", "At start", "Early", "At/after", "Never", "Early median (min–max)", "Over 48h early", "Normal alarmed"],
                leadRows), unsafe_allow_html=True)
            st.markdown("<p style='font-size:13px;color:" + c["muted"] + ";margin:8px 0 6px 0'>"
                        "Note: Early alarms are not all true warnings (some occur over 48 hours early or on non-sepsis stays), "
                        "and SepsisLabel starts 6 hours before clinical sepsis onset.</p>", unsafe_allow_html=True)

        st.markdown("<p style='font-size:13px;color:" + c["muted"] + ";margin:6px 0 16px 0'>"
                    "Accuracy is misleading here. Always predicting no sepsis would score about 97.9% on validation and 97.6% on test.</p>",
                    unsafe_allow_html=True)

        st.markdown("<p style='font-size:14px;font-weight:600;color:" + c["text"] + ";margin:16px 0 8px 0'>"
                    "Test results — Evaluation curves and global SHAP importance</p>", unsafe_allow_html=True)
        leftPlot, rightPlot = st.columns(2)
        rocPath = os.path.join(outputsDir, "roccurves.png")
        if os.path.exists(rocPath):
            leftPlot.image(rocPath, caption="ROC curves on sealed test data", width="stretch", alt="ROC curves on test data")
        prPath = os.path.join(outputsDir, "prcurves.png")
        if os.path.exists(prPath):
            rightPlot.image(prPath, caption="Precision-recall curves on sealed test data", width="stretch", alt="Precision recall curves on test data")

        matrixPath = os.path.join(outputsDir, "confusionmatrices.png")
        if os.path.exists(matrixPath):
            st.image(matrixPath, caption="Hourly confusion matrices on sealed test data", width="stretch", alt="Confusion matrices on test data")

        shapPath = os.path.join(outputsDir, "shapglobal.png")
        if os.path.exists(shapPath):
            st.image(shapPath, caption="Global SHAP importance (3,000 test hours)", width="stretch", alt="Global SHAP feature importance")

# ==============================================================================
# MODE 2: UPLOAD CSV
# ==============================================================================
elif modeChoice == "Upload CSV":
    renderHeader("Upload CSV · In-memory only")
    st.caption("Required columns: ICULOS, Age, Gender (0 female, 1 male), HR, O2Sat, Temp, SBP, MAP, DBP, Resp. "
               "1 to 336 rows, maximum 2 MB. Uploaded data stays in memory only.")

    templatePath = os.path.join(baseDir, "samples", "samplerecord.csv")
    if os.path.exists(templatePath):
        with open(templatePath, "rb") as file:
            templateBytes = file.read()
    else:
        templateBytes = makesample().to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download template",
        data=templateBytes,
        file_name="samplerecord.csv",
        mime="text/csv",
        icon=":material/download:",
    )

    uploadedFile = st.file_uploader("Upload patient CSV (max 2 MB)", type=["csv"], key="csvUpload")
    if uploadedFile is not None:
        if uploadedFile.size > 2 * 1024 * 1024:
            st.error("File is larger than 2 MB. Please upload a CSV file under 2 MB.")
        else:
            try:
                rawTable = readCsvBytes(uploadedFile.getvalue())
            except Exception:
                st.error("Could not read this file as a valid CSV. Check that it uses comma-separated columns.")
                rawTable = None

            if rawTable is not None:
                cleanTable, recordErrors, recordWarnings = checkrecord(rawTable)
                if recordErrors:
                    st.error("Please fix these issues in your CSV file:\n" + "\n".join("- " + err for err in recordErrors))
                else:
                    _, fillInfo = preparerecord(cleanTable)
                    renderCustomResults(cleanTable, recordWarnings, fillInfo, "Uploaded CSV",
                                        "uploadCsv", medians, model, booster, featureNames, tiers)

# ==============================================================================
# MODE 3: MANUAL ENTRY
# ==============================================================================
else:
    renderHeader("Manual entry · In-memory only")
    st.caption("Edit or add hourly rows below (1 to 336 rows). ICULOS must be whole numbers rising by 1 each row; "
               "Age (14–100) and Gender (0 female, 1 male) must stay the same on every row.")

    manualStarter = makeManualStarter()
    editedTable = st.data_editor(
        manualStarter,
        num_rows="dynamic",
        width="stretch",
        key="manualEditor",
    )

    if st.button("Score", type="primary", icon=":material/play_arrow:"):
        cleanTable, recordErrors, recordWarnings = checkrecord(editedTable)
        if recordErrors:
            st.session_state.pop("manualScored", None)
            st.error("Please fix these issues in your table:\n" + "\n".join("- " + err for err in recordErrors))
        else:
            _, fillInfo = preparerecord(cleanTable)
            st.session_state["manualScored"] = {
                "clean": cleanTable,
                "warnings": recordWarnings,
                "fill": fillInfo,
            }

    manualState = st.session_state.get("manualScored")
    if manualState is not None:
        renderCustomResults(
            manualState["clean"],
            manualState["warnings"],
            manualState["fill"],
            "Manual entry",
            "manualEntry",
            medians, model, booster, featureNames, tiers,
        )

# ---------- sidebar footer & page footer ----------
st.sidebar.markdown(
    "<div class='sidefoot'><p><strong>PhysioNet/CinC Challenge 2019</strong></p>"
    "<p>20,336 de-identified ICU patients</p><p class='monofont'>Test: " + qualityText + "</p></div>",
    unsafe_allow_html=True)

st.markdown("<div class='footline'><span>The risk score (0 to 1) is a model ranking score, not a percent "
            "chance of sepsis.</span><span class='monofont'>" + qualityText + " (sealed test set)</span></div>",
            unsafe_allow_html=True)
