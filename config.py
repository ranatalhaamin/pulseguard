# config.py - one place for all settings
from pathlib import Path

# Resolve repository root from this file so paths work on both Windows and Linux
basePath = Path(__file__).resolve().parent
baseDir = str(basePath)
dataRaw = str(basePath / "data" / "raw")
dataProcessed = str(basePath / "data" / "processed")
modelsDir = str(basePath / "models")
outputsDir = str(basePath / "outputs")

seed = 42
trainFraction = 0.70
valFraction = 0.15          # test is the remaining 0.15

vitals = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp"]
staticCols = ["Age", "Gender", "ICULOS"]
target = "SepsisLabel"

limits = {"HR": (20, 250), "O2Sat": (50, 100), "Temp": (30, 43),
          "SBP": (40, 300), "MAP": (20, 200), "DBP": (20, 200), "Resp": (4, 70)}

windowHours = 6

# Create runtime directories safely on startup without failing on read-only hosts
for folder in (dataRaw, dataProcessed, modelsDir, outputsDir):
    try:
        Path(folder).mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
