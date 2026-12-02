# train.py - Phase 4: train three models and compare them on validation data
import json
import os
import time
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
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

    # how many normal hours there are for every sepsis hour
    ratio = float((trainLabels == 0).sum() / (trainLabels == 1).sum())
    print("Training rows:", len(trainFeatures), "| normal hours per sepsis hour:", round(ratio, 1))

    # student 1: simple and fast, needs scaled numbers
    logisticModel = make_pipeline(
        StandardScaler(),
        LogisticRegression(class_weight="balanced", max_iter=500))

    # student 2: many decision trees voting together
    forestModel = RandomForestClassifier(
        n_estimators=100, max_depth=12, min_samples_leaf=50,
        class_weight="balanced_subsample", n_jobs=-1, random_state=seed)

    # student 3: trees that learn from each other's mistakes
    boostModel = XGBClassifier(
        n_estimators=400, max_depth=6, learning_rate=0.1,
        scale_pos_weight=ratio, tree_method="hist",
        eval_metric="aucpr", early_stopping_rounds=30, random_state=seed)

    allModels = [("Logistic Regression", "logisticmodel", logisticModel),
                 ("Random Forest", "forestmodel", forestModel),
                 ("XGBoost", "boostmodel", boostModel)]

    scoreRows = []
    for modelName, fileName, model in allModels:
        print("\nTraining", modelName, "...")
        startTime = time.time()
        if modelName == "XGBoost":
            model.fit(trainFeatures, trainLabels,
                      eval_set=[(validFeatures, validLabels)], verbose=False)
        else:
            model.fit(trainFeatures, trainLabels)

        chance = model.predict_proba(validFeatures)[:, 1]
        scoreRow = {"model": modelName,
                    "rocAuc": round(roc_auc_score(validLabels, chance), 4),
                    "prAuc": round(average_precision_score(validLabels, chance), 4),
                    "minutes": round((time.time() - startTime) / 60, 1)}
        scoreRows.append(scoreRow)
        print(scoreRow)
        joblib.dump(model, os.path.join(modelsDir, fileName + ".joblib"))

    scoreTable = pd.DataFrame(scoreRows)
    scoreTable.to_csv(os.path.join(outputsDir, "validationscores.csv"), index=False)
    print("\nValidation scores:")
    print(scoreTable.to_string(index=False))
    print("Random model PR-AUC for comparison:", round(float(validLabels.mean()), 4))
