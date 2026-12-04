# newrecord.py - Phase 11: validate, prepare and score uploaded or manual patient records
import json
import math
import os
import joblib
import numpy as np
import pandas as pd
from config import baseDir, limits, modelsDir, vitals
from src.features import addWindowFeatures
from src.risklevels import findTier

expectedCols = ["ICULOS", "Age", "Gender"] + vitals
samplesDir = os.path.join(baseDir, "samples")
cache = {}


def loadAssets():
    if "model" not in cache:
        with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
            cache["features"] = json.load(file)
        with open(os.path.join(modelsDir, "risktiers.json")) as file:
            cache["tiers"] = json.load(file)
        cache["medians"] = pd.read_csv(
            os.path.join(modelsDir, "trainmedians.csv"), index_col=0
        ).iloc[:, 0]
        cache["model"] = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))
    return cache


def isBlank(value):
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if pd.isna(value):
        return True
    return str(value).strip() == ""


def parseFloat(value):
    try:
        num = float(str(value).strip())
    except (ValueError, TypeError):
        return None
    if not math.isfinite(num):
        return None
    return num


def parseWhole(value):
    num = parseFloat(value)
    if num is None or not num.is_integer():
        return None
    return int(num)


def checkrecord(table):
    errors = []
    warnings = []
    assets = loadAssets()
    medians = assets["medians"]

    # catch duplicate column names before inspecting values
    seenCols = set()
    dupCols = []
    for col in table.columns:
        name = str(col).strip()
        if name in seenCols and name not in dupCols:
            dupCols.append(name)
        seenCols.add(name)
    for col in dupCols:
        errors.append("Duplicate column: " + col + ".")

    cleanCols = [str(col).strip() for col in table.columns]
    for col in expectedCols:
        if col not in seenCols:
            errors.append("Missing required column: " + col + ".")
    for col in cleanCols:
        if col not in expectedCols:
            errors.append("Unexpected column: " + col + ".")

    rowCount = len(table)
    if rowCount == 0:
        errors.append("Record has 0 rows. Enter between 1 and 336 rows.")
    elif rowCount > 336:
        errors.append("Record has " + str(rowCount) + " rows. Maximum allowed is 336 rows.")

    if errors:
        return None, errors[:10] + (
            ["Plus " + str(len(errors) - 10) + " more errors."] if len(errors) > 10 else []
        ), warnings

    work = table.copy()
    work.columns = cleanCols
    work = work[expectedCols].reset_index(drop=True)

    cleanRows = {col: [] for col in expectedCols}
    firstAge = None
    firstGender = None
    prevIculos = None

    for idx in range(rowCount):
        rowNum = idx + 1
        row = work.iloc[idx]

        # ICULOS: required, whole number >= 1, rising by 1 each row
        rawIculos = row["ICULOS"]
        if isBlank(rawIculos):
            errors.append("Row " + str(rowNum) + ", ICULOS: value is required.")
            cleanRows["ICULOS"].append(np.nan)
        else:
            valIculos = parseWhole(rawIculos)
            if valIculos is None or valIculos < 1:
                errors.append("Row " + str(rowNum) + ", ICULOS: '" + str(rawIculos) + "' must be a whole number >= 1.")
                cleanRows["ICULOS"].append(np.nan)
            else:
                if prevIculos is not None and valIculos != prevIculos + 1:
                    errors.append("Row " + str(rowNum) + ", ICULOS: " + str(valIculos)
                                  + " must rise by 1 from " + str(prevIculos) + ".")
                prevIculos = valIculos
                cleanRows["ICULOS"].append(valIculos)

        # Age: required, 14 to 100, constant across all rows
        rawAge = row["Age"]
        if isBlank(rawAge):
            errors.append("Row " + str(rowNum) + ", Age: value is required.")
            cleanRows["Age"].append(np.nan)
        else:
            valAge = parseFloat(rawAge)
            if valAge is None or valAge < 14 or valAge > 100:
                errors.append("Row " + str(rowNum) + ", Age: " + str(rawAge) + " must be between 14 and 100.")
                cleanRows["Age"].append(np.nan)
            else:
                if firstAge is None:
                    firstAge = valAge
                elif abs(valAge - firstAge) > 1e-6:
                    errors.append("Row " + str(rowNum) + ", Age: " + str(valAge)
                                  + " differs from row 1 (" + str(firstAge) + ").")
                cleanRows["Age"].append(valAge)

        # Gender: required, 0 or 1, constant across all rows
        rawGender = row["Gender"]
        if isBlank(rawGender):
            errors.append("Row " + str(rowNum) + ", Gender: value is required.")
            cleanRows["Gender"].append(np.nan)
        else:
            valGender = parseWhole(rawGender)
            if valGender not in (0, 1):
                errors.append("Row " + str(rowNum) + ", Gender: '" + str(rawGender) + "' must be 0 or 1.")
                cleanRows["Gender"].append(np.nan)
            else:
                if firstGender is None:
                    firstGender = valGender
                elif valGender != firstGender:
                    errors.append("Row " + str(rowNum) + ", Gender: " + str(valGender)
                                  + " differs from row 1 (" + str(firstGender) + ").")
                cleanRows["Gender"].append(valGender)

        # Vitals: blanks allowed, non-blank must be inside config.limits
        for vital in vitals:
            rawVital = row[vital]
            if isBlank(rawVital):
                cleanRows[vital].append(np.nan)
            else:
                valVital = parseFloat(rawVital)
                low, high = limits[vital]
                if valVital is None:
                    errors.append("Row " + str(rowNum) + ", " + vital + ": '" + str(rawVital) + "' is not a number.")
                    cleanRows[vital].append(np.nan)
                elif valVital < low or valVital > high:
                    errors.append("Row " + str(rowNum) + ", " + vital + ": " + str(rawVital)
                                  + " is outside " + str(low) + " to " + str(high) + ".")
                    cleanRows[vital].append(np.nan)
                else:
                    cleanRows[vital].append(valVital)

    if len(errors) > 10:
        extra = len(errors) - 10
        errors = errors[:10] + ["Plus " + str(extra) + " more errors."]

    if errors:
        return None, errors, warnings

    cleantable = pd.DataFrame(cleanRows)
    if rowCount < 6:
        warnings.append("Record has fewer than 6 rows (" + str(rowCount) + "); trend features are limited.")
    for vital in vitals:
        if cleantable[vital].isna().all():
            warnings.append(vital + " is blank on every row and will use the training median ("
                            + str(medians[vital]) + ").")
    return cleantable, errors, warnings


def preparerecord(cleantable):
    assets = loadAssets()
    medians = assets["medians"]
    featureNames = assets["features"]

    work = cleantable.copy()
    beforeMissing = work[vitals].isna()
    # step 1: carry last known value forward inside this record
    work[vitals] = work[vitals].ffill()
    afterFfillMissing = work[vitals].isna()
    ffillCount = int((beforeMissing & ~afterFfillMissing).sum().sum())

    # step 2: fill any remaining blanks with training medians
    work[vitals] = work[vitals].fillna(medians[vitals])
    medianCount = int(afterFfillMissing.sum().sum())

    work["patientId"] = "newrecord"
    work["hour"] = range(len(work))
    featured = addWindowFeatures(work)
    fillinfo = {"ffill": ffillCount, "median": medianCount, "totalFilled": ffillCount + medianCount}
    return featured[featureNames], fillinfo


def scorerecord(featuretable):
    assets = loadAssets()
    model = assets["model"]
    tiers = assets["tiers"]
    scores = model.predict_proba(featuretable)[:, 1]
    levels = findTier(scores, tiers["medium"], tiers["high"])
    return pd.DataFrame({"hour": range(len(featuretable)), "score": scores, "level": levels})


def makesample():
    # 12-hour sample stay with gradually worsening vitals and 4 blanks
    rows = {
        "ICULOS": list(range(1, 13)),
        "Age": [63] * 12,
        "Gender": [1] * 12,
        "HR": [86, 89, np.nan, 95, 99, 104, 108, 112, 117, 121, 124, 128],
        "O2Sat": [98, 98, 97, 97, 96, 95, np.nan, 94, 93, 92, 92, 91],
        "Temp": [np.nan, 37.1, 37.3, 37.5, 37.8, 38.0, 38.2, 38.4, 38.6, 38.7, 38.8, 38.9],
        "SBP": [124, 122, 120, 118, 115, 112, 109, 106, 103, 100, 98, 96],
        "MAP": [82, 80, 79, 77, 75, np.nan, 71, 69, 67, 65, 64, 62],
        "DBP": [66, 65, 64, 62, 61, 59, 58, 56, 55, 53, 52, 51],
        "Resp": [16, 17, 18, 19, 20, 21, 22, 24, 25, 26, 27, 28],
    }
    return pd.DataFrame(rows)


if __name__ == "__main__":
    os.makedirs(samplesDir, exist_ok=True)
    samplePath = os.path.join(samplesDir, "samplerecord.csv")
    makesample().to_csv(samplePath, index=False)
    print("Saved sample:", samplePath)
