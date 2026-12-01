# preprocess.py - Data Analysis Module (cleaning + patient-level split)
import os
import numpy as np
import pandas as pd
from config import (dataProcessed, modelsDir, seed, trainFraction, valFraction,
                    vitals, staticCols, target, limits)


def cleanData(df):
    keep = ["patientId", "hour"] + vitals + staticCols + [target]
    df = df[keep].sort_values(["patientId", "hour"]).reset_index(drop=True)
    # impossible values become missing
    for col, (low, high) in limits.items():
        df.loc[(df[col] < low) | (df[col] > high), col] = np.nan
    return df


def splitByPatient(df):
    rng = np.random.RandomState(seed)
    ids = np.array(sorted(df["patientId"].unique()))
    rng.shuffle(ids)
    n = len(ids)
    a = int(trainFraction * n)
    b = int((trainFraction + valFraction) * n)
    groups = {"train": set(ids[:a]), "val": set(ids[a:b]), "test": set(ids[b:])}
    assert not (groups["train"] & groups["val"]), "Patient leak: train and val"
    assert not (groups["train"] & groups["test"]), "Patient leak: train and test"
    assert not (groups["val"] & groups["test"]), "Patient leak: val and test"
    return {name: df[df["patientId"].isin(members)].copy()
            for name, members in groups.items()}


def fillMissing(parts):
    fillCols = vitals + ["Age", "Gender"]
    # step 1: last known value inside each patient
    for part in parts.values():
        part[fillCols] = part.groupby("patientId")[fillCols].ffill()
    # step 2: whatever is still empty gets the TRAIN median (no leakage)
    medians = parts["train"][fillCols].median()
    for part in parts.values():
        part[fillCols] = part[fillCols].fillna(medians)
    medians.to_csv(os.path.join(modelsDir, "trainmedians.csv"))
    return parts


if __name__ == "__main__":
    df = pd.read_parquet(os.path.join(dataProcessed, "rawdata.parquet"))
    parts = fillMissing(splitByPatient(cleanData(df)))
    for name, part in parts.items():
        part.to_parquet(os.path.join(dataProcessed, name + ".parquet"))
        print(name + ":", part["patientId"].nunique(), "patients,",
              len(part), "rows, label rate",
              round(part[target].mean() * 100, 2), "%")
    left = int(parts["train"][vitals + ["Age", "Gender"]].isna().sum().sum())
    print("Remaining missing values in train:", left)
