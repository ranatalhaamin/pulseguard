# PulseGuard Verified Project Facts (`facts.md`)

All facts, counts, metrics, hyperparameters, thresholds, paths, and survey figures below come strictly from verified project files in `C:\Users\Talha\pulseguard` and the extracted survey CSV `C:\Users\Talha\Downloads\PulseGuard Dashboard Feedback.csv.zip`. Anything absent is marked `NOT FOUND`.

---

## 1. Administrative & Repository Metadata
- **Project title:** PulseGuard — An Explainable Patient Deterioration Early Warning System (ICU sepsis research prototype)
- **Course context (Prompt):** Artificial Intelligence, Assignment 4, Question 1 (CLO3), Class/Section BSIT-6(A), Fall 2026, Bahria University Islamabad, Department of Computer Science; Submitted by **MUHAMMAD TALHA AMIN** (`01-135241-054`), Submitted to **Ma'am Farwa Kazmi**
- **Course code discrepancy noted:** `README.md`, `report/outline.md`, and `statusreport.md` label the course `CSC-411 Artificial Intelligence`, and `README.md` / `report/outline.md` still show `Talha (TO FILL for full name)`
- **GitHub URL:** `https://github.com/ranatalhaamin/pulseguard` (verified in `git remote -v`: `origin https://github.com/ranatalhaamin/pulseguard.git`)
- **Live Streamlit Cloud URL:** `https://pulseguardbahria.streamlit.app` (provided by user; `README.md` line 163 contains an un-updated placeholder `https://<your-app-name>.streamlit.app`)
- **Bahria University logo file:** `NOT FOUND` in repository or workspace
- **`DEPLOY.md`:** `NOT FOUND` in repository root

---

## 2. Installed Runtime Environment (`venv` & `pip freeze`)
- **Python version (active venv):** Python `3.14.10` (`py -0` also lists `3.12`)
- **Pinned runtime packages (`requirements.txt` & `venv` `pip freeze`):**
  - `streamlit==1.67.0`
  - `pandas==3.1.2`
  - `numpy==2.5.5`
  - `scikit-learn==1.9.1`
  - `scipy==1.18.1`
  - `xgboost==3.4.1`
  - `shap==0.54.1`
  - `plotly==7.2.0`
  - `joblib==1.6.0`
  - `matplotlib==3.11.2`
  - `pyarrow==26.0.1`
  - Dev-only package (`requirementsdev.txt`): `playwright==1.65.3` (plus `python-docx` added in local venv to generate `.docx`)

---

## 3. Dataset, Splits & Raw Missingness (`config.py`, `src/dataloader.py`, `src/preprocess.py`, `statusreport.md`, `data/processed/*.parquet`)
- **Source dataset:** PhysioNet / Computing in Cardiology Challenge 2019 — Early Prediction of Sepsis from Clinical Data (Training Set A `.psv` files)
- **Raw corpus (`data/processed/rawdata.parquet`):**
  - Patients: `20,336`
  - Total hourly rows: `790,215` (raw `.psv` had `40` clinical/demographic columns + added `patientId` + `hour` + `SepsisLabel` -> `43` columns saved in `rawdata.parquet`, though Set A only uses 7 vitals + 3 static/time + label)
  - Positive sepsis rows (`SepsisLabel == 1`): `17,136` (`2.1685%`, rounded `2.17%`)
  - Sepsis patients (at least one `SepsisLabel == 1` row): `1,790` (`8.8021%`, displayed `8.80%` / `8.8%`)
  - Clinical label definition (`README.md`, `app.py`): `SepsisLabel = 1` starts 6 hours before clinical sepsis onset.
  - PhysioNet Set B (excluded per `README.md`): `20,000` patients.
  - Stitch dashboard layout specs (`app.py`, `src/uistyle.py`): `1440px` desktop target width, `300px` sidebar, `1100px` centered main column.
  - Verified live What-if capture (`whatifopenlight.png`): patient `p000203` at Hour `76` (`ICULOS = 78`), raising `Temp` to `39.2` changes risk score from `0.841` to `0.891`.
- **Used model inputs (`config.py`):**
  - `vitals` (`7`): `HR`, `O2Sat`, `Temp`, `SBP`, `MAP`, `DBP`, `Resp`
  - `staticCols` (`3`): `Age`, `Gender`, `ICULOS`
  - `target` (`1`): `SepsisLabel`
  - Excluded (`31` laboratory & administrative columns): `EtCO2`, `BaseExcess`, `HCO3`, `FiO2`, `pH`, `PaCO2`, `SaO2`, `AST`, `BUN`, `Alkalinephos`, `Calcium`, `Chloride`, `Creatinine`, `Bilirubin_direct`, `Glucose`, `Lactate`, `Magnesium`, `Phosphate`, `Potassium`, `Bilirubin_total`, `TroponinI`, `Hct`, `Hgb`, `PTT`, `WBC`, `Fibrinogen`, `Platelets`, `Unit1`, `Unit2`, `HospAdmTime`.
- **Physiological clipping limits (`config.py` -> `limits`):**
  - `HR`: `20` to `250` bpm
  - `O2Sat`: `50` to `100` %
  - `Temp`: `30` to `43` °C
  - `SBP`: `40` to `300` mmHg
  - `MAP`: `20` to `200` mmHg
  - `DBP`: `20` to `200` mmHg
  - `Resp`: `4` to `70` breaths/min
- **Raw missingness percentage before cleaning (`data/processed/rawdata.parquet`):**
  - `HR`: `7.74%`
  - `O2Sat`: `12.03%`
  - `Temp`: `66.22%`
  - `SBP`: `15.21%`
  - `MAP`: `10.23%`
  - `DBP`: `48.13%`
  - `Resp`: `9.78%`
  - `Age`: `0.00%`
  - `Gender`: `0.00%`
  - `ICULOS`: `0.00%`
- **Patient-level splits (`seed = 42`, `70% / 15% / 15%`, zero overlap asserted):**
  - **Train:** `14,235` patients, `554,067` hourly rows, `11,811` sepsis hours (`2.13%`), `1,235` sepsis patients (`8.68%`)
  - **Validation:** `3,050` patients, `117,473` hourly rows, `2,511` sepsis hours (`2.14%`), `262` sepsis patients (`8.59%`)
  - **Test (sealed):** `3,051` patients, `118,675` hourly rows, `2,814` sepsis hours (`2.37%`), `293` sepsis patients (`9.60%`)
- **Imputation (`src/preprocess.py`, `models/trainmedians.csv`):**
  1. Impossible values outside `config.limits` set to `NaN`
  2. Patient-level causal forward-fill (`groupby("patientId")[fillCols].ffill()`)
  3. Remaining leading missing values filled with training-split medians (`models/trainmedians.csv`): `HR = 84.0`, `O2Sat = 98.0`, `Temp = 36.94`, `SBP = 119.0`, `MAP = 77.0`, `DBP = 59.0`, `Resp = 18.0`, `Age = 65.47`, `Gender = 1.0`.

---

## 4. Feature Engineering (`src/features.py`, `models/featurecolumns.json`)
- **Window size:** `windowHours = 6` hours (backward causal only; `rolling(6, min_periods=1)` and `shift(5)` per `patientId`).
- **Total features:** `38` ordered columns (`models/featurecolumns.json`):
  - `10` base features: `HR`, `O2Sat`, `Temp`, `SBP`, `MAP`, `DBP`, `Resp`, `Age`, `Gender`, `ICULOS`
  - `28` window features (`4` per each of `7` vitals):
    - `{vital}mean`: backward 6-hour rolling mean (`min_periods=1`)
    - `{vital}min`: backward 6-hour rolling minimum (`min_periods=1`)
    - `{vital}max`: backward 6-hour rolling maximum (`min_periods=1`)
    - `{vital}change`: current value minus value 5 hours prior (`df[col] - shift(5)`, filled with `0` for hours `< 5`)

---

## 5. Pipeline Phases & Scripts
- Phase 1: `src/dataloader.py` (`.psv` -> `rawdata.parquet`)
- Phase 2: `src/preprocess.py` (clip limits, 70/15/15 patient split, `ffill` + train medians)
- Phase 3: `src/features.py` (38 backward 6h rolling features)
- Phase 4: `src/train.py` (train Logistic Regression, Random Forest, XGBoost; save models + `validationscores.csv`)
- Phase 5: `src/evaluate.py` (tune F1-optimal thresholds on val -> `bestcuts.json`; sealed test metrics & plots)
- Phase 6a: `src/risklevels.py` (Low/Medium/High thresholds -> `risktiers.json`, `risktiers.csv`, `risktiers.png`)
- Phase 6b: `src/explain.py` (TreeSHAP global & patient-level -> `shapimportance.csv`, SHAP PNGs)
- Phase 7/9/11+: `app.py`, `src/newrecord.py`, `src/uistyle.py`, `src/uiparts.py`, `src/uicharts.py`
- Phase 10: `src/validationreport.py` (`validationdetails.csv`), `src/timecheck.py` (`timecheck.csv`), `src/leadtime.py` (`leadtime.csv`)

---

## 6. Models & Hyperparameters (`src/train.py`)
- **Class imbalance weight:** Negative rows `542,256` / Positive rows `11,811` -> `ratio = 45.911099822199645` (`45.9111` / `45.91`)
- **1. Logistic Regression** (`Pipeline` in `models/logisticmodel.joblib`):
  - `StandardScaler()` + `LogisticRegression(class_weight="balanced", max_iter=500)`
- **2. Random Forest** (`models/forestmodel.joblib`):
  - `RandomForestClassifier(n_estimators=100, max_depth=12, min_samples_leaf=50, class_weight="balanced_subsample", n_jobs=-1, random_state=42)`
- **3. XGBoost** (`models/boostmodel.joblib`):
  - `XGBClassifier(n_estimators=400, max_depth=6, learning_rate=0.1, scale_pos_weight=ratio, tree_method="hist", eval_metric="aucpr", early_stopping_rounds=30, random_state=42)`
  - Early-stopping fit on `valfeatures.parquet`: `best_iteration = 23` (`24` boosted trees retained in `getBooster`)

---

## 7. Validation & Test Metrics, Confusion Counts, Thresholds & Audits
### Validation Scores (`outputs/validationscores.csv` & `outputs/validationdetails.csv`, `117,473` rows, `2,511` positive)
| Model | Alarm Cut | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | TN | FP | FN | TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.744 (`0.7444` exact) | 0.9503 | 0.1322 | 0.2378 | 0.1699 | 0.7293 | 0.0848 | 111,042 | 3,920 | 1,914 | 597 |
| Random Forest | 0.583 (`0.5829` exact) | 0.9429 | 0.1356 | 0.3114 | 0.1890 | 0.7602 | 0.0900 | 109,978 | 4,984 | 1,729 | 782 |
| XGBoost | 0.760 (`0.7601` exact) | 0.9478 | 0.1394 | 0.2788 | 0.1859 | 0.7632 | 0.0940 | 110,642 | 4,320 | 1,811 | 700 |

### Sealed Test Scores (`outputs/testscores.csv` & verified test confusion counts, `118,675` rows, `2,814` positive)
- Random baseline PR-AUC = `0.0237`; always-predicting "No sepsis" dummy accuracy = `115,861 / 118,675 = 0.9763` (`97.63%`, `0.0` recall).
| Model | Alarm Cut | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | Sepsis Patients Caught | Normal Patients Alarmed | TN | FP | FN | TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.744 | 0.9502 (95.02%) | 0.1572 | 0.2520 | 0.1936 | 0.7321 (0.732) | 0.1081 | 0.416 (41.6%) | 0.083 (8.3%) | 112,060 | 3,801 | 2,105 | 709 |
| Random Forest | 0.583 | 0.9359 (93.59%) | 0.1511 | 0.3692 | 0.2144 | 0.7539 (0.754) | 0.1184 | 0.502 (50.2%) | 0.075 (7.5%) | 110,024 | 5,837 | 1,775 | 1,039 |
| XGBoost | 0.760 | 0.9409 (94.09%) | 0.1570 | 0.3412 | 0.2151 | 0.7501 (0.750) | 0.1177 | 0.427 (42.7%) | 0.027 (2.7%) | 110,707 | 5,154 | 1,854 | 960 |

### Risk Tiers (`models/risktiers.json` & `outputs/risktiers.csv`)
- Thresholds selected on validation: `Medium = 0.45264768600463867` (`0.452648`, tuned to `mediumRecall = 0.60` = `60%`), `High = 0.7600857019424438` (`0.760086`, validation F1 cut). (Dashboard displays rounded `.2f`: `0.45` and `0.76`.)
- Test tier distribution (`118,675` hours; shares sum `100.1%` / `99.9%` due to 1-decimal rounding):
  - **Low** (`< 0.4526`): `92,633` hours (`78.1%`), sepsis rate `1.16%`, sepsis hours inside tier `38.3%`
  - **Medium** (`0.4526` to `< 0.7601`): `19,928` hours (`16.8%`), sepsis rate `3.89%`, sepsis hours inside tier `27.5%`
  - **High** (`>= 0.7601`): `6,114` hours (`5.2%`), sepsis rate `15.70%` (`~84.3%` false-alarm hours), sepsis hours inside tier `34.1%`

### Lead Time Analysis (`outputs/leadtime.csv`, `293` test sepsis patients)
- `28` patients already have `SepsisLabel == 1` at hour `0` (`labelledAtStart`), leaving `265` later-onset sepsis patients (`laterSepsis`).
- **Medium (`0.4526`):** `201` alarmed before onset, `29` at/after, `35` never alarmed; lead time median `46.0`h (min `1`h, max `264`h; `93` over 48h early); `57.51%` of normal patients alarmed (`normalPatientsAlarmedShare = 0.5751`).
- **High (`0.7601`):** `106` alarmed before onset, `18` at/after, `141` never alarmed; lead time median `42.0`h (min `2`h, max `218`h; `49` over 48h early); `2.68%` of normal patients alarmed (`normalPatientsAlarmedShare = 0.0268`).

### ICULOS Dependence Check (`outputs/timecheck.csv`)
- Saved XGBoost (all `38` features): validation `ROC-AUC = 0.7632`, `PR-AUC = 0.0940`
- XGBoost without `ICULOS` (`37` features): validation `ROC-AUC = 0.6931`, `PR-AUC = 0.0543`
- `ICULOS` alone (Logistic Regression, `1` feature): validation `ROC-AUC = 0.6237`, `PR-AUC = 0.0826`

### SHAP Top 10 Global Importance (`outputs/shapimportance.csv`, 3,000 test hours, `seed = 42`)
1. `ICULOS`: `0.4891` (`0.4890741`)
2. `Tempmax`: `0.1340` (`0.13402358`)
3. `Respmin`: `0.0945` (`0.094538435`)
4. `Respmean`: `0.0817` (`0.08171073`)
5. `SBPmax`: `0.0784` (`0.07836993`)
6. `Temp`: `0.0699` (`0.06985634`)
7. `MAPmin`: `0.0675` (`0.067511395`)
8. `SBPmin`: `0.0616` (`0.06156044`)
9. `HR`: `0.0529` (`0.05288322`)
10. `O2Satmin`: `0.0514` (`0.051352467`)
- **Single-patient high-risk example (`outputs/shappatient.png`):** Patient `p000188`, Hour `83`, risk score `0.9176` (`0.918`), tier `High`; top pushes: `ICULOS=84` (`+1.22`), `Temp=38.67` (`+0.41`), `Respmin=25` (`+0.17`), `Tempmax=38.67` (`+0.16`), `Respmean=32.42` (`+0.11`), `O2Satmin=92` (`+0.11`), `HRmax=115` (`+0.10`), `HR=113` (`+0.08`).

---

## 8. User Survey Results (`PulseGuard Dashboard Feedback.csv`, computed via pandas)
- **Respondents:** `n = 13` (`2026-12-08` to `2026-12-09`)
- **Background split:** `Student (IT / Computer Science)`: `8` (`61.5%`); `Student (other field)`: `4` (`30.8%`); `Healthcare or medical background`: `1` (`7.7%`).
- **Device split:** `Phone / tablet`: `7` (`53.8%`); `Laptop / desktop`: `6` (`46.2%`).
- **1–5 Rating Questions (`mean`, `min–max`, `% rated 4 or 5`):**
  1. Dashboard layout is easy to understand: `4.00`, `1–5`, `84.6%` (`11/13`)
  2. Risk score card & Low/Medium/High level are clear: `3.85`, `2–5`, `61.5%` (`8/13`)
  3. "Risk score over the stay" chart is easy to read: `3.62`, `1–5`, `61.5%` (`8/13`)
  4. Vital-sign trend charts are easy to read: `3.85`, `2–5`, `69.2%` (`9/13`)
  5. Influential variables list (explanation) is understandable: `3.54`, `1–5`, `61.5%` (`8/13`)
  6. "How reliable are the levels?" helped understand trust: `3.77`, `2–5`, `69.2%` (`9/13`)
  7. "Research use only" warning & "Read before use" clearly visible: `3.77`, `2–5`, `61.5%` (`8/13`)
  8. "What if? Change the latest vitals" easy to use: `4.00`, `2–5`, `61.5%` (`8/13`)
  9. Could use the dashboard without any help: `4.15`, `3–5`, `76.9%` (`10/13`)
  10. Explanation helped understand why model gave this risk level: `3.92`, `2–5`, `69.2%` (`9/13`)
- **Comprehension of "High" risk level:**
  - Correct (`"The model estimates a higher risk and a clinician should review the case"`): `4 / 13` (`30.8%`)
  - Overconfident misconception (`"The patient will definitely develop sepsis"`): `3 / 13` (`23.1%`)
  - Tense misconception (`"The patient has already been diagnosed"`): `3 / 13` (`23.1%`)
  - Uncertain (`"I am not sure"`): `3 / 13` (`23.1%`)
- **Open-ended feedback themes:** `6` respondents left confusion blank and `5` left improvements blank; positive/none responses included `"Nothing"`, `"Not confusing"`, `"Nothing needs to be improved, its overall a good app"`. Specific pain points: unfamiliar clinical/model terminologies (`"some terminologies that i didn't understand"`), initial confusion around `"Model perfomance"`, and general `"UI"` / `"Dashboard"` polish requests.

---

## 9. Automated Tests & Engineering Issues Fixed (`tests/`, `git log`)
- **Unit test suite (`tests/testnewrecord.py`):** `15` tests (`TestNewRecord`, including `testParityWithTestPatient` with `maxDiff=0.000000000000` on patient `p000010`) — verified **15/15 PASS**.
- **Streamlit AppTest (`tests/testmodes.py`):** `8` end-to-end checks across Test patient (`p000056`, `p000203`), Upload CSV (initial, sample, 3-row, missing `Resp`), and Manual entry (initial, after Score) — verified **8/8 PASS (0 exceptions)**.
- **Playwright Browser suite (`tests/testbrowser.py`):** Verified `10` checks in `statusreport.md` / code (all 3 modes load cleanly without console errors, template CSV upload & scoring, 9 bad-input/edge CSV checks with friendly banners & zero tracebacks, Manual entry Score, live Settings menu theme switching + URL theme switching, research disclaimer visibility). *(Note: run count reported from `tests/testbrowser.py` code audit unless re-executed).*
- **Notable bugs fixed in `git log`:** Header toolbar overlay blocking mode segmented-control clicks (`4775de0`), live Light/Dark theme mismatch leaving dark background/inputs out of sync (`8e9269d`, `fda3082`), Stitch visual consistency (`8f86858`..`eac74a8`), portable `pathlib` deployment (`66046c0`).
