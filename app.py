# app.py - PulseGuard dashboard (run with: streamlit run app.py)
import csv
import io
import json
import os
import joblib
import numpy as np
import pandas as pd
import streamlit as st
from config import baseDir, dataProcessed, limits, modelsDir, outputsDir, target, vitals, windowHours
from src.explain import getBooster, getShapValues, topReasons
from src.features import addWindowFeatures
from src.newrecord import checkrecord, makesample, preparerecord, scorerecord
from src.uicharts import buildRiskChart, buildVitalChart, buildVitalLegend, getChartConfig
from src.uiparts import (
    buildAmberAlertBanner,
    buildBrandHeader,
    buildErrorBanner,
    buildIcon,
    buildIculosBanner,
    buildInfoNoteBanner,
    buildPageFooter,
    buildPageHero,
    buildResearchBanner,
    buildResultCards,
    buildRiskBadge,
    buildSearchHelper,
    buildShapCard,
    buildSidebarFooter,
    buildSidebarInfoBox,
    buildSliderHead,
    buildSliderRange,
    buildStatusPill,
    buildSuccessBanner,
    buildSummaryLine,
    buildTableHtml,
    safeText,
)
from src.uistyle import getThemeTokens, injectStyles

st.set_page_config(
    page_title="PulseGuard",
    page_icon=":material/monitor_heart:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Stitch theme & tokens ----------
themeMode = injectStyles()
tokens = getThemeTokens(themeMode)
isDark = themeMode == "dark"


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
def renderHeader(includeTopGroup=True):
    st.html(buildPageHero())
    st.html(buildResearchBanner())
    if includeTopGroup:
        with st.container(key="topAccordions"):
            with st.expander("Read before use", expanded=False):
                st.markdown("\n".join("- " + line for line in buildReadBeforeUse()))


# shared what-if panel limited to config.limits
def renderWhatIf(stay, originalRow, recordKey):
    with st.expander("What if? Change the latest vitals", expanded=False):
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


# shared risk score chart and vital trend chart styled to Stitch design
def renderCharts(hours, scores, featureTable, tiers, chartKey, firstLabelHour, labelVisible, isCustom):
    leftChart, rightChart = st.columns(2, gap="medium")
    chartConfig = getChartConfig()
    firstMedHour = firstHourAt(hours, scores, tiers["medium"])
    firstHighHour = firstHourAt(hours, scores, tiers["high"])
    currentLevel = findLevel(float(scores[-1]), tiers)

    with leftChart:
        with st.container(key="riskChartCard"):
            st.html("<h2 class='chartTitle'>Risk score over the stay</h2>")
            riskFigure = buildRiskChart(
                hours,
                scores,
                tiers,
                currentLevel,
                firstMedHour,
                firstHighHour,
                firstLabelHour,
                labelVisible,
                isCustom,
                tokens,
                isDark,
            )
            st.plotly_chart(riskFigure, width="stretch", config=chartConfig, theme=None)
            st.html(buildInfoNoteBanner(buildChartBanner(firstHighHour, firstLabelHour, labelVisible)))
            if isCustom:
                footText = "Custom record: no sepsis label is available. Early alarms are not all true warnings."
            else:
                footText = (
                    "Selected test set example, not typical performance. Early alarms are not all true warnings. "
                    "SepsisLabel starts 6 hours before clinical onset."
                )
            st.html("<p class='chartFootNote'>" + safeText(footText) + "</p>")

    with rightChart:
        with st.container(key="vitalChartCard"):
            with st.container(
                horizontal=True,
                horizontal_alignment="distribute",
                vertical_alignment="center",
                width="stretch",
            ):
                st.html("<h2 class='chartTitle'>Vital sign over the stay</h2>", width="content")
                vitalChoice = st.selectbox(
                    "Vital sign to plot",
                    vitals,
                    key="vital" + chartKey,
                    label_visibility="collapsed",
                )
            st.html(buildVitalLegend(vitalChoice))
            vitalFigure = buildVitalChart(
                hours,
                vitalChoice,
                list(featureTable[vitalChoice]),
                list(featureTable[vitalChoice + "mean"]),
                tokens,
                isDark,
            )
            st.plotly_chart(vitalFigure, width="stretch", config=chartConfig, theme=None)
            st.html(
                "<p class='chartFootNote'>Missing readings use the last known value. At the start of a stay "
                "they use the training median, so early jumps may not be real.</p>"
            )


# shared output flow for validated custom records (Upload CSV or Manual entry)
def renderCustomResults(cleanTable, warningsList, fillInfo, recordLabel, recordKey, medians, model, booster, featureNames, tiers, sliderSlot, infoSlot, modeChoice):
    if warningsList:
        st.html(buildAmberAlertBanner(warningsList))
    if len(cleanTable) < 6:
        st.html(buildInfoNoteBanner("This record has fewer than 6 hours. The 6-hour window features are based on limited history."))

    st.html(buildSuccessBanner(
        str(len(cleanTable)) + " hours loaded. " + str(fillInfo["ffill"])
        + " values filled by last known value, " + str(fillInfo["median"]) + " by training median."
    ))

    stayAllCustom = prepareCustomStay(cleanTable, medians)
    lastCustomHour = len(stayAllCustom) - 1
    if lastCustomHour > 0:
        customHour = st.session_state.get(recordKey + "Hour", lastCustomHour)
        if customHour > lastCustomHour or customHour < 0:
            customHour = lastCustomHour
        with sliderSlot:
            st.html(buildSliderHead(customHour))
            customHour = st.slider(
                "Hour of ICU stay",
                0,
                lastCustomHour,
                customHour,
                label_visibility="collapsed",
                key=recordKey + "Hour",
            )
            st.html(buildSliderRange(lastCustomHour))
    else:
        customHour = 0

    infoSlot.html(buildSidebarInfoBox(modeChoice, customHour))

    stay = stayAllCustom.iloc[: customHour + 1].copy()
    originalRow = stayAllCustom.iloc[customHour]
    stay, edited = renderWhatIf(stay, originalRow, recordKey + str(customHour))

    featureTable = addWindowFeatures(stay)
    scores = model.predict_proba(featureTable[featureNames])[:, 1]
    score = float(scores[-1])
    level = findLevel(score, tiers)
    peakIdx = int(np.argmax(scores))
    peakLevel = findLevel(float(scores[peakIdx]), tiers)
    peakHour = int(featureTable["hour"].iloc[peakIdx])

    row = featureTable[featureNames].iloc[[-1]]
    values, start = getShapValues(booster, row)
    reasons = topReasons(values[0], row.iloc[0], 8)

    labelNote = "Custom record has no true sepsis label."
    if edited:
        labelNote += " Vitals were edited, so the score is a what if."
    st.html(buildSummaryLine(peakLevel, peakHour))
    st.html(buildResultCards(score, level, customHour, tiers, "Not available", labelNote, True))
    st.html(buildIculosBanner())
    renderCharts(list(featureTable["hour"]), scores, featureTable, tiers, recordKey, None, False, True)
    st.html(buildShapCard(reasons))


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

# ---------- top mode row: INPUT MODE + segmented control + right status pill ----------
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    with st.container(horizontal=True, vertical_alignment="center", gap="medium", width="content"):
        st.html("<span class='modeLabelInline'>INPUT MODE</span>", width="content")
        modeChoice = st.segmented_control(
            "Input mode",
            ["Test patient", "Upload CSV", "Manual entry"],
            default="Test patient",
            label_visibility="collapsed",
            width="content",
            key="modePicker",
        )
    statusPillSlot = st.empty()
if modeChoice is None:
    modeChoice = "Test patient"

# ---------- sidebar branding and controls ----------
everSick = table.groupby("patientId")[target].max()
stayLengths = table.groupby("patientId").size()
idLookup = {str(pid).lower(): pid for pid in everSick.index}

st.sidebar.html(buildBrandHeader())
isTestMode = modeChoice == "Test patient"

searchText = st.sidebar.text_input(
    "Search patient ID",
    placeholder="e.g. p000203",
    disabled=not isTestMode,
    key="searchPatientId",
)
st.sidebar.html(buildSearchHelper())

if isTestMode:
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
            st.sidebar.html(buildAmberAlertBanner(["Patient not found in the test set (3,051 patients)."]))
    else:
        st.session_state["lastSearchId"] = ""

group = st.sidebar.radio(
    "Patient group",
    ["Developed sepsis", "Did not develop sepsis"],
    disabled=not isTestMode,
    key="patientGroup",
)
wanted = 1 if group == "Developed sepsis" else 0
patientIds = sorted(everSick[everSick == wanted].index)
if st.session_state.get("selectedPatient") not in patientIds:
    st.session_state["selectedPatient"] = patientIds[0]
patientId = st.sidebar.selectbox(
    "Patient ID",
    patientIds,
    format_func=lambda one: one + " (" + str(int(stayLengths[one])) + "h stay)",
    disabled=not isTestMode,
    key="selectedPatient",
)

sidebarSliderSlot = st.sidebar.container(key="sidebarSlider")
sidebarInfoSlot = st.sidebar.empty()
with st.sidebar.container(key="sidebarFooter"):
    st.html(buildSidebarFooter(qualityText))

# ==============================================================================
# MODE 1: TEST PATIENT (existing behaviour kept identical)
# ==============================================================================
if isTestMode:
    stayAll = table[table["patientId"] == patientId].sort_values("hour").reset_index(drop=True)
    lastHour = len(stayAll) - 1
    sickHours = stayAll.index[stayAll[target] == 1]
    defaultHour = int(sickHours[0]) if len(sickHours) > 0 else lastHour
    if lastHour > 0:
        hourKey = "hour" + patientId
        if hourKey not in st.session_state:
            st.session_state[hourKey] = defaultHour
        with sidebarSliderSlot:
            currentHourVal = st.session_state[hourKey]
            st.html(buildSliderHead(currentHourVal))
            hour = st.slider(
                "Hour of ICU stay",
                0,
                lastHour,
                label_visibility="collapsed",
                key=hourKey,
            )
            st.html(buildSliderRange(lastHour))
    else:
        hour = 0
    sidebarInfoSlot.html(buildSidebarInfoBox(modeChoice, hour))
    statusPillSlot.html(buildStatusPill("Patient " + patientId + " · Hour " + str(hour)))

    st.html(buildPageHero())
    st.html(buildResearchBanner())
    with st.container(key="topAccordions"):
        with st.expander("Read before use", expanded=False):
            st.markdown("\n".join("- " + line for line in buildReadBeforeUse()))
        stay = stayAll.iloc[: hour + 1].copy()
        originalRow = stayAll.iloc[hour]
        stay, edited = renderWhatIf(stay, originalRow, patientId + str(hour))

    featureTable = addWindowFeatures(stay)
    scores = model.predict_proba(featureTable[featureNames])[:, 1]
    score = float(scores[-1])
    level = findLevel(score, tiers)
    peakIdx = int(np.argmax(scores))
    peakLevel = findLevel(float(scores[peakIdx]), tiers)
    peakHour = int(featureTable["hour"].iloc[peakIdx])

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

    st.html(buildSummaryLine(peakLevel, peakHour))
    st.html(buildResultCards(score, level, hour, tiers, labelText, labelNote, False))
    st.html(buildIculosBanner())

    firstLabelHour = int(stayAll.loc[stayAll[target] == 1, "hour"].iloc[0]) if len(sickHours) > 0 else None
    labelVisible = (firstLabelHour is not None) and (firstLabelHour <= hour)
    renderCharts(list(featureTable["hour"]), scores, featureTable, tiers, patientId, firstLabelHour, labelVisible, False)
    st.html(buildShapCard(reasons))

    # ---------- how reliable (open by default) ----------
    with st.expander("How reliable are the levels?", expanded=True):
        tierFile = os.path.join(outputsDir, "risktiers.csv")
        highRate = ""
        if os.path.exists(tierFile):
            reliability = pd.read_csv(tierFile)
            bodyRows = ""
            for r in reliability.itertuples():
                tierName = str(r.tier)
                bodyRows += (
                    "<tr><td>" + buildRiskBadge(tierName, iconSize=16) + "</td>"
                    "<td class='numCol'>" + format(float(r.shareOfHours), ".1f") + "%</td>"
                    "<td class='numCol'>" + format(float(r.sepsisRate), ".2f") + "%</td></tr>"
                )
                if tierName == "High":
                    highRate = format(float(r.sepsisRate), ".2f") + "%"
            st.html(
                "<p class='tableSectionNote'>Results on the sealed test data.</p>"
                + buildTableHtml(
                    ["Level", "Share of hours", "Sepsis hours inside the level"],
                    {1, 2},
                    bodyRows,
                )
            )
        sentence = "Most High alarms are still false alarms"
        if highRate:
            sentence += ": only " + highRate + " of hours in the High level are sepsis hours"
        st.html(
            "<p class='tableNote'>" + safeText(sentence)
            + ". Medium catches about 60 percent of sepsis hours on validation data. This tool can support "
            "a clinician, never replace one.</p>"
        )

    # ---------- model performance (collapsed by default) ----------
    def renderStyledTable(titleText, noteText, headers, numericCols, rowsHtml):
        st.html(
            "<p class='tableSectionHead'>" + safeText(titleText) + "</p>"
            "<p class='tableSectionNote'>" + safeText(noteText) + "</p>"
            + buildTableHtml(headers, numericCols, rowsHtml)
        )

    with st.expander("Model performance", expanded=False):
        valFile = os.path.join(outputsDir, "validationdetails.csv")
        if os.path.exists(valFile):
            valTable = pd.read_csv(valFile)
            valRows = ""
            for r in valTable.itertuples():
                valRows += (
                    "<tr><td class='modelName'>" + safeText(r.model) + "</td>"
                    "<td class='numCol'>" + format(float(r.alarmLevel), ".3f") + "</td>"
                    "<td class='numCol'>" + format(float(r.accuracy), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.precision), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.recall), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.f1), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.rocAuc), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.prAuc), ".4f") + "</td>"
                    "<td class='numCol'>" + format(int(r.tn), ",") + " / " + format(int(r.fp), ",") + " / "
                    + format(int(r.fn), ",") + " / " + format(int(r.tp), ",") + "</td></tr>"
                )
            renderStyledTable(
                "Validation results — 3 models (threshold tuning split)",
                "Validation set (3,050 patients, 117,473 hours). Alarm levels were chosen on this split only.",
                ["Model", "Alarm cut", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "PR-AUC", "TN / FP / FN / TP"],
                {1, 2, 3, 4, 5, 6, 7, 8},
                valRows,
            )

        timeFile = os.path.join(outputsDir, "timecheck.csv")
        if os.path.exists(timeFile):
            timeTable = pd.read_csv(timeFile)
            timeRows = ""
            for r in timeTable.itertuples():
                timeRows += (
                    "<tr><td class='modelName'>" + safeText(r.model) + "</td>"
                    "<td class='numCol'>" + str(int(r.features)) + "</td>"
                    "<td class='numCol'>" + format(float(r.rocAuc), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.prAuc), ".4f") + "</td></tr>"
                )
            renderStyledTable(
                "Validation results — ICULOS check (validation split only)",
                "Compares the saved XGBoost against a temporary XGBoost without ICULOS and a simple ICULOS-only model on validation data.",
                ["Model", "Features", "ROC-AUC", "PR-AUC"],
                {1, 2, 3},
                timeRows,
            )

        testPerfFile = os.path.join(outputsDir, "testscores.csv")
        if os.path.exists(testPerfFile):
            testPerfTable = pd.read_csv(testPerfFile)
            testRows = ""
            for r in testPerfTable.itertuples():
                testRows += (
                    "<tr><td class='modelName'>" + safeText(r.model) + "</td>"
                    "<td class='numCol'>" + format(float(r.alarmLevel), ".3f") + "</td>"
                    "<td class='numCol'>" + format(float(r.accuracy), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.precision), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.recall), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.f1), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.rocAuc), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.prAuc), ".4f") + "</td>"
                    "<td class='numCol'>" + format(float(r.sepsisPatientsCaught) * 100, ".1f") + "%</td>"
                    "<td class='numCol'>" + format(float(r.normalPatientsAlarmed) * 100, ".1f") + "%</td></tr>"
                )
            renderStyledTable(
                "Test results — 3 models (sealed test set)",
                "Sealed test set (3,051 patients, 118,675 hours). Thresholds from validation were applied unchanged.",
                ["Model", "Alarm cut", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "PR-AUC", "Sepsis caught", "Normal alarmed"],
                {1, 2, 3, 4, 5, 6, 7, 8, 9},
                testRows,
            )

        leadFile = os.path.join(outputsDir, "leadtime.csv")
        if os.path.exists(leadFile):
            leadTable = pd.read_csv(leadFile)
            leadRows = ""
            for r in leadTable.itertuples():
                leadRows += (
                    "<tr><td>" + buildRiskBadge(str(r.threshold), iconSize=16) + "</td>"
                    "<td class='numCol'>" + format(float(r.cut), ".4f") + "</td>"
                    "<td class='numCol'>" + str(int(r.labelledAtStart)) + "</td>"
                    "<td class='numCol'>" + str(int(r.alarmedBefore)) + "</td>"
                    "<td class='numCol'>" + str(int(r.alarmedAtOrAfter)) + "</td>"
                    "<td class='numCol'>" + str(int(r.neverAlarmed)) + "</td>"
                    "<td class='numCol'>" + str(round(float(r.medianWarning), 1)) + "h ("
                    + str(int(r.minWarning)) + "–" + str(int(r.maxWarning)) + "h)</td>"
                    "<td class='numCol'>" + str(int(r.over48HoursEarly)) + "</td>"
                    "<td class='numCol'>" + format(float(r.normalPatientsAlarmedShare) * 100, ".2f") + "%</td></tr>"
                )
            renderStyledTable(
                "Test results — Alarm lead time for sepsis patients (XGBoost, sealed test set)",
                "Out of 293 test sepsis patients, those already labelled 1 at their first hour are counted separately; timing covers the remaining 265 patients.",
                ["Level", "Cut", "At start", "Early", "At/after", "Never", "Early median (min–max)", "Over 48h early", "Normal alarmed"],
                {1, 2, 3, 4, 5, 6, 7, 8},
                leadRows,
            )
            st.html(
                "<p class='tableNote'>Note: Early alarms are not all true warnings (some occur over 48 hours early or on non-sepsis stays), "
                "and SepsisLabel starts 6 hours before clinical sepsis onset.</p>"
            )

        st.html(
            "<p class='tableNote'>Accuracy is misleading here. Always predicting no sepsis would score about 97.9% on validation and 97.6% on test.</p>"
            "<p class='tableSectionHead'>Test results — Evaluation curves and global SHAP importance</p>"
        )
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
    sidebarInfoSlot.html(buildSidebarInfoBox(modeChoice, 0))
    statusPillSlot.html(buildStatusPill("Custom CSV · Upload"))
    renderHeader()

    templatePath = os.path.join(baseDir, "samples", "samplerecord.csv")
    if os.path.exists(templatePath):
        with open(templatePath, "rb") as file:
            templateBytes = file.read()
    else:
        templateBytes = makesample().to_csv(index=False).encode("utf-8")

    with st.container(key="uploadCsvCard"):
        with st.container(
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            width="stretch",
        ):
            st.html(
                "<div class='cardHeaderCopy'>"
                "<h2 class='chartTitle'>Upload patient stay CSV</h2>"
                "<p class='cardHelper'>Required columns: "
                "<span class='monoColsList'>HR, O2Sat, Temp, SBP, MAP, DBP, Resp, Age, Gender, ICULOS</span></p>"
                "<p class='cardHelper'>1 to 336 rows, maximum 2 MB. Gender is 0 female or 1 male. "
                "Uploaded data stays in memory only.</p>"
                "</div>"
            )
            st.download_button(
                "Download template",
                data=templateBytes,
                file_name="samplerecord.csv",
                mime="text/csv",
                icon=":material/download:",
                key="downloadTemplate",
            )
        uploadedFile = st.file_uploader(
            "Upload patient CSV (max 2 MB)",
            type=["csv"],
            label_visibility="collapsed",
            key="csvUpload",
        )

    if uploadedFile is not None:
        if uploadedFile.size > 2 * 1024 * 1024:
            st.html(buildErrorBanner("File is larger than 2 MB", "Please upload a CSV file under 2 MB."))
        else:
            try:
                rawTable = readCsvBytes(uploadedFile.getvalue())
            except Exception:
                st.html(buildErrorBanner(
                    "Could not read this file as a valid CSV",
                    "Check that it uses comma-separated columns."
                ))
                rawTable = None

            if rawTable is not None:
                cleanTable, recordErrors, recordWarnings = checkrecord(rawTable)
                if recordErrors:
                    st.html(buildErrorBanner(
                        "Please fix these issues in your CSV file:",
                        "Check the template headers and re-upload your CSV file.",
                        recordErrors,
                    ))
                else:
                    ignoredStay, fillInfo = preparerecord(cleanTable)
                    statusPillSlot.html(buildStatusPill("Custom CSV · " + str(len(cleanTable)) + " rows"))
                    renderCustomResults(
                        cleanTable, recordWarnings, fillInfo, "Uploaded CSV",
                        "uploadCsv", medians, model, booster, featureNames, tiers,
                        sidebarSliderSlot, sidebarInfoSlot, modeChoice,
                    )

# ==============================================================================
# MODE 3: MANUAL ENTRY
# ==============================================================================
else:
    sidebarInfoSlot.html(buildSidebarInfoBox(modeChoice, 0))
    renderHeader()

    with st.container(key="manualEntryCard"):
        with st.container(
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            width="stretch",
        ):
            st.html(
                "<div class='cardHeaderCopy'>"
                "<h2 class='chartTitle'>Manual hourly vital signs</h2>"
                "<p class='cardHelper'>Edit any cell below, then select Score to evaluate risk and SHAP attributions.</p>"
                "</div>"
            )
            scoreClicked = st.button("Score", type="primary", key="scoreButton")

        manualStarter = makeManualStarter()
        columnFormatting = {col: st.column_config.NumberColumn(col) for col in manualStarter.columns}
        editedTable = st.data_editor(
            manualStarter,
            num_rows="dynamic",
            width="stretch",
            column_config=columnFormatting,
            key="manualEditor",
        )
    statusPillSlot.html(buildStatusPill("Custom entry · " + str(len(editedTable)) + " rows"))

    if scoreClicked:
        cleanTable, recordErrors, recordWarnings = checkrecord(editedTable)
        if recordErrors:
            st.session_state.pop("manualScored", None)
            st.html(buildErrorBanner(
                "Please fix these issues in your table:",
                "Review each row against the required column rules.",
                recordErrors,
            ))
        else:
            ignoredStay, fillInfo = preparerecord(cleanTable)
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
            sidebarSliderSlot, sidebarInfoSlot, modeChoice,
        )

# ---------- page footer ----------
st.html(buildPageFooter(qualityText))
