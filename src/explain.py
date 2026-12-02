# explain.py - Phase 6b: show WHY the model gives a high risk score (SHAP)
import json
import os
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
import xgboost
from config import dataProcessed, modelsDir, outputsDir, seed, target


def getBooster(model):
    # keep only the trees the model really uses (early stopping can leave extra ones)
    booster = model.get_booster()
    if getattr(model, "best_iteration", None) is not None:
        booster = booster[: model.best_iteration + 1]
    return booster


def getShapValues(booster, features):
    # one number per feature per row (plus the starting value of the model)
    try:
        explainer = shap.TreeExplainer(booster)
        values = explainer.shap_values(features)
        start = float(np.ravel(explainer.expected_value)[0])
    except Exception as problem:
        print("SHAP library problem, using XGBoost's own TreeSHAP instead:", problem)
        raw = booster.predict(xgboost.DMatrix(features), pred_contribs=True)
        values, start = raw[:, :-1], float(raw[0, -1])
    return np.array(values), start


def topReasons(values, rowFeatures, count=8):
    # the features that pushed this one row up or down the most
    table = pd.DataFrame({"feature": list(rowFeatures.index),
                          "value": list(rowFeatures.values),
                          "push": list(values)})
    table["size"] = table["push"].abs()
    return table.sort_values("size", ascending=False).head(count).drop(columns="size")


if __name__ == "__main__":
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)
    with open(os.path.join(modelsDir, "risktiers.json")) as file:
        tiers = json.load(file)

    model = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))
    booster = getBooster(model)
    print("Trees used by the model:", booster.num_boosted_rounds())

    testTable = pd.read_parquet(os.path.join(dataProcessed, "testfeatures.parquet"))
    testFeatures = testTable[featureNames]

    # PART 1: which features matter most overall (3000 random test hours)
    sample = testFeatures.sample(3000, random_state=seed)
    sampleValues, start = getShapValues(booster, sample)
    importance = pd.Series(np.abs(sampleValues).mean(axis=0), index=featureNames)
    importance = importance.sort_values(ascending=False)
    importance.to_csv(os.path.join(outputsDir, "shapimportance.csv"), header=["importance"])
    print("\nTop 10 features overall (average push on the risk score):")
    print(importance.head(10).round(4).to_string())

    top = importance.head(15)[::-1]
    plt.figure(figsize=(7, 5))
    plt.barh(list(top.index), list(top.values), color="#1976d2")
    plt.xlabel("Average push on the risk score (SHAP)")
    plt.title("Most important features")
    plt.tight_layout()
    plt.savefig(os.path.join(outputsDir, "shapglobal.png"), dpi=150)
    plt.close()

    try:
        shap.summary_plot(sampleValues, sample, show=False, max_display=15)
        plt.tight_layout()
        plt.savefig(os.path.join(outputsDir, "shapbeeswarm.png"), dpi=150)
        plt.close()
    except Exception as problem:
        print("Beeswarm picture skipped:", problem)

    # PART 2: why did the model alarm for ONE patient hour?
    # example = the test sepsis hour with the highest risk score
    score = model.predict_proba(testFeatures)[:, 1]
    sickPlaces = np.where(testTable[target].to_numpy() == 1)[0]
    place = int(sickPlaces[np.argmax(score[sickPlaces])])
    row = testFeatures.iloc[[place]]
    rowValues, start = getShapValues(booster, row)
    rowValues = rowValues[0]

    riskScore = float(score[place])
    if riskScore >= tiers["high"]:
        tierName = "High"
    elif riskScore >= tiers["medium"]:
        tierName = "Medium"
    else:
        tierName = "Low"
    print("\nExample: patient", testTable["patientId"].iloc[place],
          "| hour", int(testTable["hour"].iloc[place]),
          "| risk score", round(riskScore, 3), "| level", tierName)

    reasons = topReasons(rowValues, row.iloc[0])
    print(reasons.round(3).to_string(index=False))
    print("(a positive push raises the risk, a negative push lowers it)")

    rawScore = float(booster.predict(xgboost.DMatrix(row), output_margin=True)[0])
    print("Check: start value + all pushes =", round(start + float(rowValues.sum()), 4),
          "| model raw score =", round(rawScore, 4))

    names = [str(r.feature) + " = " + str(round(float(r.value), 1)) for r in reasons.itertuples()]
    colors = ["#e53935" if push > 0 else "#1e88e5" for push in reasons["push"]]
    plt.figure(figsize=(7, 4))
    plt.barh(names[::-1], list(reasons["push"])[::-1], color=colors[::-1])
    plt.axvline(0, color="black", linewidth=0.8)
    plt.xlabel("Push on the risk score (red = raises risk, blue = lowers risk)")
    plt.title("Why this hour was flagged " + tierName)
    plt.tight_layout()
    plt.savefig(os.path.join(outputsDir, "shappatient.png"), dpi=150)
    plt.close()
    print("\nSaved: shapimportance.csv, shapglobal.png, shapbeeswarm.png, shappatient.png")
