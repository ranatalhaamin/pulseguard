# testnewrecord.py - Phase 11 Step 1 tests for src/newrecord.py
import json
import os
import unittest
import joblib
import numpy as np
import pandas as pd
from config import dataProcessed, modelsDir, vitals
from src.newrecord import checkrecord, expectedCols, makesample, preparerecord, scorerecord


class TestNewRecord(unittest.TestCase):
    def testValidSample(self):
        sample = makesample()
        clean, errors, warnings = checkrecord(sample)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertIsNotNone(clean)
        features, fillinfo = preparerecord(clean)
        self.assertEqual(len(features), 12)
        self.assertEqual(fillinfo["ffill"], 3)
        self.assertEqual(fillinfo["median"], 1)
        scores = scorerecord(features)
        self.assertEqual(len(scores), 12)
        self.assertTrue((scores["score"] >= 0).all() and (scores["score"] <= 1).all())

    def testMissingColumn(self):
        bad = makesample().drop(columns=["HR"])
        clean, errors, _ = checkrecord(bad)
        self.assertIsNone(clean)
        self.assertTrue(any("HR" in msg for msg in errors))

    def testExtraColumn(self):
        bad = makesample()
        bad["PatientName"] = "Alice"
        clean, errors, _ = checkrecord(bad)
        self.assertIsNone(clean)
        self.assertTrue(any("PatientName" in msg for msg in errors))

    def testTextInVital(self):
        bad = makesample().astype(object)
        bad.loc[2, "HR"] = "fast"
        clean, errors, _ = checkrecord(bad)
        self.assertIsNone(clean)
        self.assertTrue(any("Row 3, HR" in msg for msg in errors))

    def testOutOfRange(self):
        bad = makesample()
        bad.loc[3, "HR"] = 400
        clean, errors, _ = checkrecord(bad)
        self.assertIsNone(clean)
        self.assertTrue(any("Row 4, HR" in msg and "20 to 250" in msg for msg in errors))

    def testGapInIculos(self):
        bad = makesample()
        bad.loc[2, "ICULOS"] = 5
        clean, errors, _ = checkrecord(bad)
        self.assertIsNone(clean)
        self.assertTrue(any("Row 3, ICULOS" in msg for msg in errors))

    def testIculosStartsAtFive(self):
        sample = makesample()
        sample["ICULOS"] = list(range(5, 17))
        clean, errors, warnings = checkrecord(sample)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertEqual(int(clean["ICULOS"].iloc[0]), 5)

    def testAgeChanges(self):
        bad = makesample()
        bad.loc[4, "Age"] = 64
        clean, errors, _ = checkrecord(bad)
        self.assertIsNone(clean)
        self.assertTrue(any("Row 5, Age" in msg for msg in errors))

    def testBlankVitals(self):
        sample = makesample()
        sample["Temp"] = np.nan
        clean, errors, warnings = checkrecord(sample)
        self.assertEqual(errors, [])
        self.assertTrue(any("Temp" in msg and "blank on every row" in msg for msg in warnings))
        features, fillinfo = preparerecord(clean)
        self.assertEqual(fillinfo["median"], 12)
        self.assertEqual(int(features.isna().sum().sum()), 0)

    def testOneRowOnly(self):
        oneRow = makesample().iloc[[0]].copy()
        clean, errors, warnings = checkrecord(oneRow)
        self.assertEqual(errors, [])
        self.assertTrue(any("fewer than 6 rows" in msg for msg in warnings))
        features, _ = preparerecord(clean)
        scores = scorerecord(features)
        self.assertEqual(len(scores), 1)

    def testTooManyRows(self):
        base = makesample().iloc[[0]].copy()
        many = pd.concat([base] * 337, ignore_index=True)
        many["ICULOS"] = list(range(1, 338))
        clean, errors, _ = checkrecord(many)
        self.assertIsNone(clean)
        self.assertTrue(any("336" in msg for msg in errors))

    def testEmptyFile(self):
        empty = pd.DataFrame(columns=expectedCols)
        clean, errors, _ = checkrecord(empty)
        self.assertIsNone(clean)
        self.assertTrue(any("0 rows" in msg for msg in errors))

    def testDuplicateColumns(self):
        sample = makesample()
        dup = pd.concat([sample, sample[["HR"]]], axis=1)
        clean, errors, _ = checkrecord(dup)
        self.assertIsNone(clean)
        self.assertTrue(any("Duplicate column: HR" in msg for msg in errors))

    def testErrorCap(self):
        bad = makesample()
        for idx in range(12):
            bad.loc[idx, "HR"] = 400
        clean, errors, _ = checkrecord(bad)
        self.assertIsNone(clean)
        self.assertEqual(len(errors), 11)
        self.assertTrue("Plus 2 more errors." in errors[-1])

    def testParityWithTestPatient(self):
        testRaw = pd.read_parquet(os.path.join(dataProcessed, "test.parquet"))
        testFeat = pd.read_parquet(os.path.join(dataProcessed, "testfeatures.parquet"))
        with open(os.path.join(modelsDir, "featurecolumns.json")) as file:
            featureNames = json.load(file)
        model = joblib.load(os.path.join(modelsDir, "boostmodel.joblib"))

        # choose a test patient with >= 10 hours and valid Age (14..100) and consecutive ICULOS
        chosenId = None
        for pid, stay in testRaw.groupby("patientId"):
            stay = stay.sort_values("hour")
            if len(stay) >= 10 and 14 <= float(stay["Age"].iloc[0]) <= 100:
                diffs = stay["ICULOS"].diff().dropna()
                if (diffs == 1).all() and float(stay["ICULOS"].iloc[0]) >= 1:
                    chosenId = pid
                    break
        self.assertIsNotNone(chosenId)

        rawInputs = testRaw[testRaw["patientId"] == chosenId].sort_values("hour")[expectedCols].reset_index(drop=True)
        clean, errors, _ = checkrecord(rawInputs)
        self.assertEqual(errors, [])
        features, _ = preparerecord(clean)
        newScores = scorerecord(features)["score"].to_numpy()

        savedStay = testFeat[testFeat["patientId"] == chosenId].sort_values("hour")
        savedScores = model.predict_proba(savedStay[featureNames])[:, 1]

        maxDiff = float(np.max(np.abs(newScores - savedScores)))
        print(f"\nPARITY CHECK patient={chosenId}, hours={len(rawInputs)}, maxDiff={maxDiff:.12f}")
        self.assertLessEqual(maxDiff, 1e-6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
