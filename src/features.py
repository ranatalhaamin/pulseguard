# features.py - Phase 3: window features from time stamped vital signs
import json
import os
import pandas as pd
from config import dataProcessed, modelsDir, vitals, staticCols, target, windowHours


def addWindowFeatures(df):
    df = df.sort_values(["patientId", "hour"]).reset_index(drop=True)
    grouped = df.groupby("patientId")
    newCols = {}
    for col in vitals:
        roll = grouped[col].rolling(windowHours, min_periods=1)
        newCols[col + "mean"] = roll.mean().reset_index(level=0, drop=True)
        newCols[col + "min"] = roll.min().reset_index(level=0, drop=True)
        newCols[col + "max"] = roll.max().reset_index(level=0, drop=True)
        # rate of change: now minus the value at the start of the window
        past = grouped[col].shift(windowHours - 1)
        newCols[col + "change"] = (df[col] - past).fillna(0)
    return pd.concat([df, pd.DataFrame(newCols)], axis=1)


def getFeatureColumns():
    cols = vitals + staticCols
    for col in vitals:
        cols = cols + [col + "mean", col + "min", col + "max", col + "change"]
    return cols


if __name__ == "__main__":
    columns = getFeatureColumns()
    for name in ["train", "val", "test"]:
        df = pd.read_parquet(os.path.join(dataProcessed, name + ".parquet"))
        out = addWindowFeatures(df)
        out = out[["patientId", "hour"] + columns + [target]]
        out.to_parquet(os.path.join(dataProcessed, name + "features.parquet"))
        print(name + " features:", out.shape,
              "| missing values:", int(out[columns].isna().sum().sum()))
    with open(os.path.join(modelsDir, "featurecolumns.json"), "w") as f:
        json.dump(columns, f)
    print("Number of features:", len(columns))
