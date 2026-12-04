# timecheck.py - Phase 10 Step 2: check how much XGBoost depends on ICULOS (validation only)
import json
import os
import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from xgboost import XGBClassifier
from config import dataProcessed, modelsDir, outputsDir, seed, target


def loadPart(partName, featureNames):
    table = pd.read_parquet(os.path.join(dataProcessed, partName + "features.parquet"))
    return table[featureNames], table[target]


if __name__ == "__main__":
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)

    trainFeatures, trainLabels = loadPart("train", featureNames)
    validFeatures, validLabels = loadPart("val", featureNames)
    ratio = float((trainLabels == 0).sum() / (trainLabels == 1).sum())

    # 1. Saved XGBoost with all 38 features (read only)
    savedModel = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))
    savedChance = savedModel.predict_proba(validFeatures)[:, 1]

    # 2. Temporary XGBoost without ICULOS (same settings, seed and split)
    noTimeCols = [col for col in featureNames if col != "ICULOS"]
    noTimeModel = XGBClassifier(
        n_estimators=400, max_depth=6, learning_rate=0.1,
        scale_pos_weight=ratio, tree_method="hist",
        eval_metric="aucpr", early_stopping_rounds=30, random_state=seed)
    noTimeModel.fit(
        trainFeatures[noTimeCols], trainLabels,
        eval_set=[(validFeatures[noTimeCols], validLabels)], verbose=False)
    noTimeChance = noTimeModel.predict_proba(validFeatures[noTimeCols])[:, 1]

    # 3. Simple model using ICULOS alone
    onlyTimeModel = LogisticRegression(class_weight="balanced", max_iter=500)
    onlyTimeModel.fit(trainFeatures[["ICULOS"]], trainLabels)
    onlyTimeChance = onlyTimeModel.predict_proba(validFeatures[["ICULOS"]])[:, 1]

    rows = [
        {
            "model": "Saved XGBoost (all 38 features)",
            "features": len(featureNames),
            "rocAuc": round(roc_auc_score(validLabels, savedChance), 4),
            "prAuc": round(average_precision_score(validLabels, savedChance), 4),
        },
        {
            "model": "XGBoost without ICULOS",
            "features": len(noTimeCols),
            "rocAuc": round(roc_auc_score(validLabels, noTimeChance), 4),
            "prAuc": round(average_precision_score(validLabels, noTimeChance), 4),
        },
        {
            "model": "ICULOS alone (Logistic Regression)",
            "features": 1,
            "rocAuc": round(roc_auc_score(validLabels, onlyTimeChance), 4),
            "prAuc": round(average_precision_score(validLabels, onlyTimeChance), 4),
        },
    ]

    resultTable = pd.DataFrame(rows)
    outPath = os.path.join(outputsDir, "timecheck.csv")
    resultTable.to_csv(outPath, index=False)
    print("VALIDATION ICULOS CHECK")
    print(resultTable.to_string(index=False))
    print("Random baseline PR-AUC on validation:", round(float(validLabels.mean()), 4))
    print("\nSaved:", outPath)
