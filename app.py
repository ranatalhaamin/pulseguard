# app.py - PulseGuard dashboard (run with: streamlit run app.py)
import json
import os
import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from config import dataProcessed, modelsDir, outputsDir, vitals, windowHours, target
from src.explain import getBooster, getShapValues, topReasons
from src.features import addWindowFeatures

st.set_page_config(page_title="PulseGuard", layout="wide")

levelColors = {"Low": "#2e7d32", "Medium": "#ef6c00", "High": "#c62828"}
suffixWords = {"mean": "average of last " + str(windowHours) + " hours",
               "min": "lowest in last " + str(windowHours) + " hours",
               "max": "highest in last " + str(windowHours) + " hours",
               "change": "change since " + str(windowHours - 1) + " hours ago"}


def friendlyName(feature):
    # turns names like HRmax into words a nurse can read
    if feature == "ICULOS":
        return "Hours in ICU"
    for vital in vitals:
        if feature == vital:
            return vital + " (now)"
        if feature.startswith(vital) and feature[len(vital):] in suffixWords:
            return vital + ": " + suffixWords[feature[len(vital):]]
    return feature


@st.cache_resource
def loadEverything():
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)
    with open(os.path.join(modelsDir, "risktiers.json")) as file:
        tiers = json.load(file)
    model = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))
    booster = getBooster(model)
    table = pd.read_parquet(os.path.join(dataProcessed, "test.parquet"))
    return model, booster, featureNames, tiers, table


def findLevel(score, tiers):
    if score >= tiers["high"]:
        return "High"
    if score >= tiers["medium"]:
        return "Medium"
    return "Low"


# ---------- top of the page ----------
st.title("PulseGuard")
st.caption("An explainable early warning prototype for patient deterioration (sepsis)")
st.warning("Research use only. This is a student prototype built on past ICU records. "
           "It is not for diagnosis, triage or treatment.")

try:
    model, booster, featureNames, tiers, table = loadEverything()
except Exception as problem:
    st.error("Some project files are missing. Run the earlier phases first. Details: " + str(problem))
    st.stop()

# ---------- sidebar: choose a patient and an hour ----------
st.sidebar.header("Choose a patient")
group = st.sidebar.radio("Patient group", ["Developed sepsis", "Did not develop sepsis"])
everSick = table.groupby("patientId")[target].max()
wanted = 1 if group == "Developed sepsis" else 0
patientIds = sorted(everSick[everSick == wanted].index)
patientId = st.sidebar.selectbox("Patient", patientIds)

stayAll = table[table["patientId"] == patientId].sort_values("hour").reset_index(drop=True)
lastHour = len(stayAll) - 1
sickHours = stayAll.index[stayAll[target] == 1]
defaultHour = int(sickHours[0]) if len(sickHours) > 0 else lastHour
if lastHour > 0:
    hour = st.sidebar.slider("Hour of ICU stay", 0, lastHour, defaultHour, key="hour" + patientId)
else:
    hour = 0
st.sidebar.caption("The dashboard only uses data up to the chosen hour. It never looks ahead.")

# ---------- what if: edit the latest vitals ----------
stay = stayAll.iloc[: hour + 1].copy()
originalRow = stayAll.iloc[hour]
with st.expander("What if? Change the latest vitals"):
    st.caption("Edit the values for the chosen hour and watch the risk change. Earlier hours stay as they are.")
    boxes = st.columns(len(vitals))
    for box, vital in zip(boxes, vitals):
        newValue = box.number_input(vital, value=float(originalRow[vital]),
                                    key=vital + patientId + str(hour))
        stay.loc[stay.index[-1], vital] = newValue
edited = any(float(stay.iloc[-1][vital]) != float(originalRow[vital]) for vital in vitals)

# ---------- the model works here ----------
featureTable = addWindowFeatures(stay)
scores = model.predict_proba(featureTable[featureNames])[:, 1]
score = float(scores[-1])
level = findLevel(score, tiers)
row = featureTable[featureNames].iloc[[-1]]
values, start = getShapValues(booster, row)
reasons = topReasons(values[0], row.iloc[0], 8)

# ---------- result ----------
first, second, third = st.columns(3)
first.metric("Risk score (0 to 1)", round(score, 3))
second.markdown("**Risk level**")
second.markdown("<div style='background:" + levelColors[level] + ";color:white;padding:14px;"
                "border-radius:8px;text-align:center;font-size:28px;font-weight:bold'>"
                + level.upper() + "</div>", unsafe_allow_html=True)
labelText = "Sepsis" if int(originalRow[target]) == 1 else "No sepsis"
third.metric("Dataset label at this hour", labelText)
third.caption("For comparison only. The model never sees this label."
              + (" Vitals were edited, so the score is a what if." if edited else ""))
st.caption("The risk score is a ranking score from a class weighted model. It is not a percent chance of sepsis.")

# ---------- charts ----------
hours = list(featureTable["hour"])
leftChart, rightChart = st.columns(2)

riskFigure = go.Figure()
riskFigure.add_trace(go.Scatter(x=hours, y=list(scores), mode="lines+markers", name="Risk score"))
riskFigure.add_hline(y=tiers["medium"], line_dash="dash", line_color=levelColors["Medium"],
                     annotation_text="Medium level")
riskFigure.add_hline(y=tiers["high"], line_dash="dash", line_color=levelColors["High"],
                     annotation_text="High level")
riskFigure.update_layout(title="Risk score over the stay", xaxis_title="Hour of stay",
                         yaxis_title="Risk score", yaxis_range=[0, 1], height=360,
                         margin=dict(l=10, r=10, t=50, b=10), showlegend=False)
leftChart.plotly_chart(riskFigure, width="stretch")

vitalChoice = rightChart.selectbox("Vital sign to plot", vitals, key="vital" + patientId)
vitalFigure = go.Figure()
vitalFigure.add_trace(go.Scatter(x=hours, y=list(featureTable[vitalChoice]),
                                 mode="lines+markers", name=vitalChoice))
vitalFigure.add_trace(go.Scatter(x=hours, y=list(featureTable[vitalChoice + "mean"]),
                                 mode="lines", line=dict(dash="dot"),
                                 name="average of last " + str(windowHours) + " hours"))
vitalFigure.update_layout(title=vitalChoice + " over the stay", xaxis_title="Hour of stay",
                          height=320, margin=dict(l=10, r=10, t=50, b=10),
                          legend=dict(orientation="h"))
rightChart.plotly_chart(vitalFigure, width="stretch")
rightChart.caption("Missing readings are filled with the last known value, the same way as in training.")

# ---------- why this score ----------
st.subheader("Why this score?")
names = [friendlyName(r.feature) + " = " + str(round(float(r.value), 1)) for r in reasons.itertuples()]
colors = ["#c62828" if push > 0 else "#1565c0" for push in reasons["push"]]
reasonFigure = go.Figure(go.Bar(x=list(reasons["push"])[::-1], y=names[::-1],
                                orientation="h", marker_color=colors[::-1]))
reasonFigure.update_layout(title="Biggest pushes on this risk score (red raises, blue lowers)",
                           xaxis_title="Push on the risk score (SHAP)", height=380,
                           margin=dict(l=10, r=10, t=50, b=10))
st.plotly_chart(reasonFigure, width="stretch")
for r in reasons.itertuples():
    direction = "raises" if r.push > 0 else "lowers"
    st.write("- **" + friendlyName(r.feature) + "** = " + str(round(float(r.value), 1))
             + " " + direction + " the risk")
st.caption("Hours in ICU is the strongest single signal in this model overall. "
           "It reflects that sepsis tends to appear later in a stay, and is not a bedside measurement.")

# ---------- how reliable ----------
with st.expander("How reliable are the levels?"):
    tierFile = os.path.join(outputsDir, "risktiers.csv")
    if os.path.exists(tierFile):
        reliability = pd.read_csv(tierFile).rename(columns={
            "tier": "Level", "hours": "Hours", "shareOfHours": "Share of hours (%)",
            "sepsisRate": "Sepsis hours inside the level (%)",
            "sepsisHoursInside": "Share of all sepsis hours (%)"})
        st.write("Results on the sealed test data:")
        st.dataframe(reliability, hide_index=True, width="stretch")
    st.write("Medium catches about 60 percent of sepsis hours on validation data. "
             "High is the level with the best balance of precision and recall. "
             "Most High alarms are still false alarms, so this tool can support a clinician, never replace one.")
