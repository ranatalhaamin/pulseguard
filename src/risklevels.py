# risklevels.py - Phase 6a: turn the risk score into Low, Medium or High
import json
import os
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from config import dataProcessed, modelsDir, outputsDir, target

# the Medium level should catch about this share of sepsis hours on validation data
mediumRecall = 0.60


def loadPart(partName, featureNames):
    table = pd.read_parquet(os.path.join(dataProcessed, partName + "features.parquet"))
    return table[featureNames], table[target].to_numpy()


def cutForRecall(labels, score, wantedRecall):
    # the highest score level that still catches the wanted share of sepsis hours
    sickScores = np.sort(score[labels == 1])
    place = int(np.floor((1 - wantedRecall) * len(sickScores)))
    return float(sickScores[place])


def findTier(score, mediumCut, highCut):
    tier = np.where(score >= mediumCut, "Medium", "Low")
    return np.where(score >= highCut, "High", tier)


def tierTable(labels, tiers):
    rows = []
    for name in ["Low", "Medium", "High"]:
        inside = tiers == name
        count = int(inside.sum())
        rate = 100 * float(labels[inside].mean()) if count > 0 else 0.0
        rows.append({"tier": name,
                     "hours": count,
                     "shareOfHours": round(100 * float(inside.mean()), 1),
                     "sepsisRate": round(rate, 2),
                     "sepsisHoursInside": round(100 * float(labels[inside].sum() / labels.sum()), 1)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)
    with open(os.path.join(modelsDir, "bestcuts.json")) as file:
        highCut = json.load(file)["XGBoost"]      # High = best balance level from Phase 5

    model = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))
    validFeatures, validLabels = loadPart("val", featureNames)
    testFeatures, testLabels = loadPart("test", featureNames)
    validScore = model.predict_proba(validFeatures)[:, 1]
    testScore = model.predict_proba(testFeatures)[:, 1]

    print("Choices for the Medium level (validation data only):")
    for wanted in [0.5, 0.6, 0.7]:
        cut = cutForRecall(validLabels, validScore, wanted)
        flagged = 100 * float((validScore >= cut).mean())
        print("  catches", int(wanted * 100), "% of sepsis hours -> level", round(cut, 3),
              "-> flags", round(flagged, 1), "% of all hours")

    mediumCut = cutForRecall(validLabels, validScore, mediumRecall)
    assert mediumCut < highCut, "The Medium level must be lower than the High level"
    print("\nChosen Medium level:", round(mediumCut, 3), "| High level:", round(highCut, 3))

    testResult = None
    for name, labels, score in [("VALIDATION", validLabels, validScore),
                                ("TEST", testLabels, testScore)]:
        table = tierTable(labels, findTier(score, mediumCut, highCut))
        print("\n" + name + " DATA")
        print(table.to_string(index=False))
        print("Sepsis rate rises from Low to High:",
              bool(table["sepsisRate"].is_monotonic_increasing))
        if name == "TEST":
            testResult = table

    testResult.to_csv(os.path.join(outputsDir, "risktiers.csv"), index=False)
    with open(os.path.join(modelsDir, "risktiers.json"), "w") as file:
        json.dump({"medium": mediumCut, "high": highCut, "mediumRecall": mediumRecall}, file)

    plt.figure(figsize=(5, 4))
    plt.bar(testResult["tier"], testResult["sepsisRate"],
            color=["#4caf50", "#ffb300", "#e53935"])
    for place, value in enumerate(testResult["sepsisRate"]):
        plt.text(place, value, str(value) + "%", ha="center", va="bottom")
    plt.ylabel("Sepsis hours inside the tier (%)")
    plt.title("Sepsis rate by risk level (test data)")
    plt.tight_layout()
    plt.savefig(os.path.join(outputsDir, "risktiers.png"), dpi=150)
    plt.close()
    print("\nSaved: risktiers.json, risktiers.csv, risktiers.png")
