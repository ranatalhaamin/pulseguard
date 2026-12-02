# evaluate.py - Phase 5: judge the three models on the sealed test set
import json
import os
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score,
                             confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score, roc_curve)
from config import dataProcessed, modelsDir, outputsDir, target


def loadPart(partName, featureNames):
    table = pd.read_parquet(os.path.join(dataProcessed, partName + "features.parquet"))
    return table[featureNames], table[target], table["patientId"]


def bestCut(labels, chance):
    # the alarm level that gives the best balance of precision and recall
    precision, recall, cuts = precision_recall_curve(labels, chance)
    balance = 2 * precision[:-1] * recall[:-1] / (precision[:-1] + recall[:-1] + 0.000001)
    return float(cuts[np.argmax(balance)])


if __name__ == "__main__":
    with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
        featureNames = json.load(file)

    validFeatures, validLabels, validIds = loadPart("val", featureNames)
    testFeatures, testLabels, testIds = loadPart("test", featureNames)

    modelFiles = [("Logistic Regression", "logisticmodel"),
                  ("Random Forest", "forestmodel"),
                  ("XGBoost", "boostmodel")]

    scoreRows = []
    bestCuts = {}
    allChances = {}
    allMatrices = {}

    for modelName, fileName in modelFiles:
        model = joblib.load(os.path.join(modelsDir, fileName + ".joblib"))
        validChance = model.predict_proba(validFeatures)[:, 1]
        testChance = model.predict_proba(testFeatures)[:, 1]

        cut = bestCut(validLabels, validChance)      # chosen on VALIDATION only
        testGuess = (testChance >= cut).astype(int)  # applied to TEST unchanged
        matrix = confusion_matrix(testLabels, testGuess)

        # patient level view: did the stay raise an alarm at least once?
        patients = pd.DataFrame({"patientId": testIds.values,
                                 "guess": testGuess, "sick": testLabels.values})
        perPatient = patients.groupby("patientId").agg(alarm=("guess", "max"),
                                                       sick=("sick", "max"))
        caught = perPatient.loc[perPatient["sick"] == 1, "alarm"].mean()
        falseAlarm = perPatient.loc[perPatient["sick"] == 0, "alarm"].mean()

        scoreRows.append({
            "model": modelName,
            "alarmLevel": round(cut, 3),
            "accuracy": round(accuracy_score(testLabels, testGuess), 4),
            "precision": round(precision_score(testLabels, testGuess), 4),
            "recall": round(recall_score(testLabels, testGuess), 4),
            "f1": round(f1_score(testLabels, testGuess), 4),
            "rocAuc": round(roc_auc_score(testLabels, testChance), 4),
            "prAuc": round(average_precision_score(testLabels, testChance), 4),
            "sepsisPatientsCaught": round(float(caught), 3),
            "normalPatientsAlarmed": round(float(falseAlarm), 3)})
        bestCuts[modelName] = cut
        allChances[modelName] = testChance
        allMatrices[modelName] = matrix

    scoreTable = pd.DataFrame(scoreRows)
    scoreTable.to_csv(os.path.join(outputsDir, "testscores.csv"), index=False)
    with open(os.path.join(modelsDir, "bestcuts.json"), "w") as file:
        json.dump(bestCuts, file)

    print("TEST SET RESULTS")
    print(scoreTable.to_string(index=False))
    print("\nRandom model PR-AUC:", round(float(testLabels.mean()), 4))
    print("Accuracy if a model always says 'no sepsis':", round(1 - float(testLabels.mean()), 4))

    # picture 1: ROC curves
    plt.figure(figsize=(6, 5))
    for modelName, chance in allChances.items():
        falseRate, trueRate, unused = roc_curve(testLabels, chance)
        plt.plot(falseRate, trueRate,
                 label=modelName + " (" + str(round(roc_auc_score(testLabels, chance), 3)) + ")")
    plt.plot([0, 1], [0, 1], "k--", label="Random guess")
    plt.xlabel("False alarm rate")
    plt.ylabel("Sepsis caught rate")
    plt.title("ROC curves on test data")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(outputsDir, "roccurves.png"), dpi=150)
    plt.close()

    # picture 2: precision recall curves
    plt.figure(figsize=(6, 5))
    for modelName, chance in allChances.items():
        precision, recall, unused = precision_recall_curve(testLabels, chance)
        plt.plot(recall, precision,
                 label=modelName + " (" + str(round(average_precision_score(testLabels, chance), 3)) + ")")
    plt.axhline(float(testLabels.mean()), color="k", linestyle="--", label="Random guess")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Precision recall curves on test data")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(outputsDir, "prcurves.png"), dpi=150)
    plt.close()

    # picture 3: confusion matrices
    figure, axes = plt.subplots(1, 3, figsize=(13, 4))
    for axis, (modelName, matrix) in zip(axes, allMatrices.items()):
        axis.imshow(matrix, cmap="Blues")
        for row in range(2):
            for column in range(2):
                textColor = "white" if matrix[row, column] > matrix.max() / 2 else "black"
                axis.text(column, row, format(int(matrix[row, column]), ","),
                          ha="center", va="center", color=textColor)
        axis.set_xticks([0, 1])
        axis.set_xticklabels(["No alarm", "Alarm"])
        axis.set_yticks([0, 1])
        axis.set_yticklabels(["No sepsis", "Sepsis"])
        axis.set_xlabel("Model said")
        axis.set_ylabel("Truth")
        axis.set_title(modelName)
    plt.tight_layout()
    plt.savefig(os.path.join(outputsDir, "confusionmatrices.png"), dpi=150)
    plt.close()
    print("\nSaved: testscores.csv, roccurves.png, prcurves.png, confusionmatrices.png")
