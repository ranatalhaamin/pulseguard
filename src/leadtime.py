# leadtime.py - Phase 10 Step 3: alarm timing and false alarm share on test data
import json
import os
import joblib
import numpy as np
import pandas as pd
from config import dataProcessed, modelsDir, outputsDir, target


def summarizeTier(sepsisTable, normalTable, cut, tierName):
    labelledAtStart = 0
    alarmedBefore = 0
    alarmedAtOrAfter = 0
    neverAlarmed = 0
    earlyWarnings = []

    for patientId, stay in sepsisTable.groupby("patientId", sort=False):
        stay = stay.sort_values("hour")
        if int(stay[target].iloc[0]) == 1:
            labelledAtStart += 1
            continue

        firstLabelHour = int(stay.loc[stay[target] == 1, "hour"].iloc[0])
        alarmHours = stay.loc[stay["score"] >= cut, "hour"]
        if len(alarmHours) == 0:
            neverAlarmed += 1
        else:
            firstAlarmHour = int(alarmHours.iloc[0])
            if firstAlarmHour < firstLabelHour:
                alarmedBefore += 1
                earlyWarnings.append(firstLabelHour - firstAlarmHour)
            else:
                alarmedAtOrAfter += 1

    normalPatients = normalTable["patientId"].nunique()
    normalAlarmed = int((normalTable.groupby("patientId")["score"].max() >= cut).sum())
    normalAlarmShare = round(normalAlarmed / normalPatients, 4)

    over48Early = sum(1 for hours in earlyWarnings if hours > 48)
    medWarning = round(float(np.median(earlyWarnings)), 1) if earlyWarnings else None
    minWarning = int(min(earlyWarnings)) if earlyWarnings else None
    maxWarning = int(max(earlyWarnings)) if earlyWarnings else None

    return {
        "threshold": tierName,
        "cut": round(float(cut), 4),
        "sepsisPatients": labelledAtStart + alarmedBefore + alarmedAtOrAfter + neverAlarmed,
        "labelledAtStart": labelledAtStart,
        "laterSepsis": alarmedBefore + alarmedAtOrAfter + neverAlarmed,
        "alarmedBefore": alarmedBefore,
        "alarmedAtOrAfter": alarmedAtOrAfter,
        "neverAlarmed": neverAlarmed,
        "medianWarning": medWarning,
        "minWarning": minWarning,
        "maxWarning": maxWarning,
        "over48HoursEarly": over48Early,
        "normalPatientsAlarmedShare": normalAlarmShare,
    }


if __name__ == "__main__":
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)
    with open(os.path.join(modelsDir, "risktiers.json")) as file:
        tiers = json.load(file)

    model = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))
    testTable = pd.read_parquet(os.path.join(dataProcessed, "testfeatures.parquet"))
    testTable["score"] = model.predict_proba(testTable[featureNames])[:, 1]

    everSick = testTable.groupby("patientId")[target].max()
    sickIds = set(everSick[everSick == 1].index)
    sepsisTable = testTable[testTable["patientId"].isin(sickIds)].copy()
    normalTable = testTable[~testTable["patientId"].isin(sickIds)].copy()

    rows = [
        summarizeTier(sepsisTable, normalTable, tiers["medium"], "Medium"),
        summarizeTier(sepsisTable, normalTable, tiers["high"], "High"),
    ]
    resultTable = pd.DataFrame(rows)
    outPath = os.path.join(outputsDir, "leadtime.csv")
    resultTable.to_csv(outPath, index=False)

    print("TEST SEPSIS LEAD TIME (XGBoost)")
    print(resultTable.to_string(index=False))
    print("\nNote: SepsisLabel starts 6 hours before clinical sepsis onset.")
    print("Warning hours above are relative to the first SepsisLabel = 1 hour (add 6 hours for onset).")
    print("Saved:", outPath)
