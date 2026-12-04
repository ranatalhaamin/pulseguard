# validationreport.py - Phase 10 Step 1: full validation metrics and confusion counts
import json
import os
import joblib
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from config import dataProcessed, modelsDir, outputsDir, target


def loadPart(partName, featureNames):
    table = pd.read_parquet(os.path.join(dataProcessed, partName + "features.parquet"))
    return table[featureNames], table[target]


if __name__ == "__main__":
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)
    with open(os.path.join(modelsDir, "bestcuts.json")) as file:
        bestCuts = json.load(file)

    validFeatures, validLabels = loadPart("val", featureNames)

    modelFiles = [("Logistic Regression", "logisticmodel"),
                  ("Random Forest", "forestmodel"),
                  ("XGBoost", "boostmodel")]

    rows = []
    for modelName, fileName in modelFiles:
        model = joblib.load(os.path.join(modelsDir, fileName + ".joblib"))
        chance = model.predict_proba(validFeatures)[:, 1]
        cut = bestCuts[modelName]
        guess = (chance >= cut).astype(int)
        tn, fp, fn, tp = confusion_matrix(validLabels, guess).ravel()

        rows.append({
            "model": modelName,
            "alarmLevel": round(cut, 3),
            "accuracy": round(accuracy_score(validLabels, guess), 4),
            "precision": round(precision_score(validLabels, guess), 4),
            "recall": round(recall_score(validLabels, guess), 4),
            "f1": round(f1_score(validLabels, guess), 4),
            "rocAuc": round(roc_auc_score(validLabels, chance), 4),
            "prAuc": round(average_precision_score(validLabels, chance), 4),
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        })

    resultTable = pd.DataFrame(rows)
    outPath = os.path.join(outputsDir, "validationdetails.csv")
    resultTable.to_csv(outPath, index=False)
    print("VALIDATION DETAILS")
    print(resultTable.to_string(index=False))
    print("\nSaved:", outPath)
