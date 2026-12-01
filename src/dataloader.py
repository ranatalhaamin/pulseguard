# dataloader.py - Patient Data Module
import glob
import os
import pandas as pd
from config import dataRaw, dataProcessed, vitals


def loadAllPatients():
    files = sorted(glob.glob(os.path.join(dataRaw, "**", "*.psv"), recursive=True))
    if not files:
        raise FileNotFoundError("No .psv files found in data/raw. Unzip set A there.")
    print("Patient files found:", len(files))

    frames = []
    for path in files:
        table = pd.read_csv(path, sep="|")
        table["patientId"] = os.path.basename(path).replace(".psv", "")
        table["hour"] = range(len(table))
        frames.append(table)
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    df = loadAllPatients()
    df.to_parquet(os.path.join(dataProcessed, "rawdata.parquet"))
    print("Shape:", df.shape)
    print("Patients:", df["patientId"].nunique())
    print("Label rate (hours):", round(df["SepsisLabel"].mean() * 100, 2), "%")
    everSepsis = df.groupby("patientId")["SepsisLabel"].max().mean()
    print("Patients who ever develop sepsis:", round(everSepsis * 100, 2), "%")
    print("\nMissing % for key columns:")
    print((df[vitals + ["Age", "Gender", "ICULOS"]].isna().mean() * 100).round(1))
