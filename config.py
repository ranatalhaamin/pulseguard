# config.py - one place for all settings
import os

baseDir = os.path.dirname(os.path.abspath(__file__))
dataRaw = os.path.join(baseDir, "data", "raw")
dataProcessed = os.path.join(baseDir, "data", "processed")
modelsDir = os.path.join(baseDir, "models")
outputsDir = os.path.join(baseDir, "outputs")

seed = 42
trainFraction = 0.70
valFraction = 0.15          # test is the remaining 0.15

vitals = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp"]
staticCols = ["Age", "Gender", "ICULOS"]
target = "SepsisLabel"

limits = {"HR": (20, 250), "O2Sat": (50, 100), "Temp": (30, 43),
          "SBP": (40, 300), "MAP": (20, 200), "DBP": (20, 200), "Resp": (4, 70)}

windowHours = 6

for folder in (dataRaw, dataProcessed, modelsDir, outputsDir):
    os.makedirs(folder, exist_ok=True)
