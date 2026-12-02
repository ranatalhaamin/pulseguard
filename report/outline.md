# PulseGuard Final Report Outline

> **This is a scaffold. I will write the final report in my own words.**
>
> **Research use only. Not for diagnosis, triage or treatment.**

**Course:** CSC-411 Artificial Intelligence, Bahria University Islamabad  
**Student:** Talha (`TO FILL` for full name), BS (IT)-6 (A)  
**Course Learning Outcomes addressed:**
- **CLO2:** Implement classical AI techniques for problem solving (data pipeline, feature engineering, Logistic Regression, Random Forest, XGBoost, SHAP explainability, and interactive prototype).
- **CLO3:** Appraise real-world problems for machine learning based solutions (patient-level leakage prevention, severe class imbalance, precision-recall vs. accuracy evaluation, clinical limitations, and responsible use).

---

## Abstract
- `TO FILL` (write last: 150–200 words covering problem, Training Set A size, 3 models, best test F1 `0.2151` / PR-AUC `0.1177`–`0.1184`, SHAP + `ICULOS` finding, Streamlit prototype, and survey summary).

## 1. Introduction and Problem
- What sepsis is and why early ICU warning matters.
- Challenge of high false alarms vs. missed deterioration in ICU monitoring.
- Project goal: build an explainable early-warning student prototype (**PulseGuard**) with modest predictive performance (`ROC-AUC` ~`0.75`, `PR-AUC` ~`0.12`), paired with SHAP explanations and a Streamlit interface.
- State clearly: **Research use only. Not for diagnosis, triage or treatment.**

## 2. Dataset
- **Source:** PhysioNet / Computing in Cardiology Challenge 2019 (Training Set A only).
- **Size and class balance:**
  - `20,336` patient `.psv` files (`20,336` unique ICU stays)
  - `790,215` hourly rows
  - `2.17%` of hourly rows labelled sepsis (`SepsisLabel = 1`)
  - `8.8%` of patients ever develop sepsis during their stay
- **Missingness challenge in raw vitals:** `Temp` (`66.2%` missing) and `DBP` (`48.1%` missing) are sparsely charted compared with continuous monitor signals like `HR` (`7.7%`), `Resp` (`9.8%`), `MAP` (`10.2%`), `O2Sat` (`12.0%`), and `SBP` (`15.2%`); `Age`, `Gender`, and `ICULOS` have `0.0%` missing values.

## 3. Method (Pipeline Across 7 Phases)
1. **Phase 1 — Data loading (`src\dataloader.py`):** Reads all `20,336` `.psv` files and saves `data\processed\rawdata.parquet`.
2. **Phase 2 — Cleaning, split, and imputation (`src\preprocess.py`):**
   - Keeps `7` vitals (`HR`, `O2Sat`, `Temp`, `SBP`, `MAP`, `DBP`, `Resp`), `3` static/time columns (`Age`, `Gender`, `ICULOS`), `patientId`, `hour`, and `SepsisLabel`.
   - Removes physically impossible values using bounds in `config.py`.
   - **Why split by patient:** Splits unique sorted `patientId` values (`70%` train = `14,235`, `15%` val = `3,050`, `15%` test = `3,051`, `0` overlap) so the same patient's hours never appear in both training and evaluation.
   - **Why train-only medians:** Forward-fills inside each patient first, then fills remaining gaps using **training-set medians only** (`models\trainmedians.csv`) so validation and test statistics do not leak into training.
3. **Phase 3 — Window features (`src\features.py`):**
   - **Why backward windows:** Computes `mean`, `min`, `max`, and `change` (current minus value 5 hours earlier) over a backward `6`-hour window (`windowHours = 6`) per patient, never looking at future hours or other patients.
   - `7` vitals × `4` statistics + `10` base columns = **`38` features** (`models\featurecolumns.json`).
   - Show Figure: `windowexample.png`.
4. **Phase 4 — Model training (`src\train.py`):** Trains three classical/tabular models with class balancing.
5. **Phase 5 — Sealed test evaluation (`src\evaluate.py`):** Picks F1-optimal probability thresholds on **validation** data (`models\bestcuts.json`) and applies them unchanged to **test** data.
6. **Phase 6 — Risk levels & SHAP (`src\risklevels.py`, `src\explain.py`):** Turns XGBoost scores into `Low` / `Medium` / `High` tiers using validation thresholds (`models\risktiers.json`) and computes SHAP explanations.
7. **Phase 7 — Dashboard (`app.py`):** Interactive Streamlit prototype loading the saved XGBoost model, risk tiers, and live SHAP explanations.

## 4. Models and Settings
- Shared setup (`config.py`): `seed = 42`, `38` features, `554,067` training rows (`trainfeatures.parquet`), `117,473` validation rows, `118,675` test rows.
- **Logistic Regression:** `StandardScaler()` + `LogisticRegression(class_weight="balanced", max_iter=500)`.
- **Random Forest:** `RandomForestClassifier(n_estimators=100, max_depth=12, min_samples_leaf=50, class_weight="balanced_subsample", n_jobs=-1, random_state=42)`.
- **XGBoost:** `XGBClassifier(n_estimators=400, max_depth=6, learning_rate=0.1, scale_pos_weight=ratio, tree_method="hist", eval_metric="aucpr", early_stopping_rounds=30, random_state=42)` using `val` for early stopping.

## 5. Results

### Validation Scores (from `outputs\validationscores.csv`)

| Model | ROC-AUC | PR-AUC | Minutes |
| --- | ---: | ---: | ---: |
| Logistic Regression | 0.7293 | 0.0848 | 0.0 |
| Random Forest | 0.7602 | 0.0900 | 0.1 |
| XGBoost | 0.7632 | 0.0940 | 0.0 |

### Test Scores (from `outputs\testscores.csv` and `models\bestcuts.json`)

| Model | Alarm Level | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | Sepsis Patients Caught | Normal Patients Alarmed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | 0.744 | 0.9502 | 0.1572 | 0.2520 | 0.1936 | 0.7321 | 0.1081 | 0.416 | 0.083 |
| Random Forest | 0.583 | 0.9359 | 0.1511 | 0.3692 | 0.2144 | 0.7539 | 0.1184 | 0.502 | 0.075 |
| XGBoost | 0.760 | 0.9409 | 0.1570 | 0.3412 | 0.2151 | 0.7501 | 0.1177 | 0.427 | 0.027 |

- **The accuracy trap:** Only `2.37%` of test hours are positive (`2,814 / 118,675`). A dummy model that always predicts "no sepsis" gets **`0.9763` (`97.63%`) accuracy** while catching `0%` of sepsis hours. Every trained model looks "less accurate" (`0.9359`–`0.9502`) than doing nothing, which proves why accuracy is misleading under class imbalance.
- **Comparison with a random model:** A random classifier gets `PR-AUC` equal to the positive rate (~`0.0214` on validation, `0.0237` on test). Random Forest (`0.1184`) and XGBoost (`0.1177`) reach roughly `5×` the random baseline on test data, though precision remains modest.
- **Model comparison:** XGBoost wins on test `F1` (`0.2151`) and has the lowest false-alarm rate per normal patient (`0.027`), while Random Forest has slightly higher test `ROC-AUC` (`0.7539`), `PR-AUC` (`0.1184`), and `sepsisPatientsCaught` (`0.502`).

### Risk Level Table on Test Data (XGBoost, from `outputs\risktiers.csv` and `models\risktiers.json`)
Thresholds chosen on validation data: `Medium >= 0.4526` (`60%` validation recall target), `High >= 0.7601` (F1-optimal validation threshold).

| Risk Tier | Hours | Share of Hours (%) | Sepsis Rate Inside Tier (%) | Share of All Sepsis Hours (%) |
| --- | ---: | ---: | ---: | ---: |
| Low | 92,633 | 78.1 | 1.16 | 38.3 |
| Medium | 19,928 | 16.8 | 3.89 | 27.5 |
| High | 6,114 | 5.2 | 15.70 | 34.1 |

- Sepsis rate rises monotonically from `1.16%` (Low) to `3.89%` (Medium) to `15.70%` (High).
- Figures to include: `roccurves.png`, `prcurves.png`, `confusionmatrices.png`, `risktiers.png`.

## 6. Explainability (SHAP)

### Top 10 Global Features (from `outputs\shapimportance.csv`, 3,000 test hours)

| Rank | Feature | Mean \|SHAP\| Push |
| ---: | --- | ---: |
| 1 | `ICULOS` | 0.4891 |
| 2 | `Tempmax` | 0.1340 |
| 3 | `Respmin` | 0.0945 |
| 4 | `Respmean` | 0.0817 |
| 5 | `SBPmax` | 0.0784 |
| 6 | `Temp` | 0.0699 |
| 7 | `MAPmin` | 0.0675 |
| 8 | `SBPmin` | 0.0616 |
| 9 | `HR` | 0.0529 |
| 10 | `O2Satmin` | 0.0514 |

- **Strongest feature (`ICULOS`):** `ICULOS` (`0.4891`) has more than `3.6×` the average SHAP impact of the second feature (`Tempmax`, `0.1340`). This means the model heavily relies on how long a patient has been in the ICU—because sepsis labels appear more often later in stays—rather than solely on bedside vital measurements. Explaining this honestly demonstrates critical appraisal (CLO3).
- **Example patient explanation (`outputs\shappatient.png`):**
  - Patient ID: `TO FILL`
  - Hour: `TO FILL`
  - Risk score & tier: `TO FILL`
  - Top positive and negative SHAP pushes: `TO FILL`
- Figures to include: `shapglobal.png`, `shapbeeswarm.png`, `shappatient.png`.

## 7. Dashboard (`app.py`)
- Describe the Streamlit interface: research-only warning banner, patient selector (`Developed sepsis` / `Did not develop sepsis`), causal hour slider, "What if?" vital-sign editor, risk score + `Low` / `Medium` / `High` card, Plotly trend charts, SHAP "Why this score?" bar chart, and reliability table.
- Screenshots to include:
  - Main dashboard view showing a High/Medium sepsis patient (`TO CAPTURE`)
  - "What if?" panel after increasing `HR` and `Resp` (`TO CAPTURE`)
  - "Why this score?" SHAP bar chart and reliability expander (`TO CAPTURE`)

## 8. User Survey
- `TO FILL` after running `survey\questions.md` (number of respondents, role breakdown, Section B summary table with mean and `% >= 4`, and key themes from Section C open responses).

## 9. Limitations
1. **Hour-level metrics:** Precision, recall, and F1 judge each hour separately, penalizing early warnings and repeated alarms during the same stay.
2. **Patient-level "caught" metric counts alarms after onset:** `sepsisPatientsCaught` (`0.427` for XGBoost) uses `max` over the full stay, so an alarm firing *after* `SepsisLabel` becomes `1` still counts as caught.
3. **Modest PR-AUC and high false-alarm share:** Test PR-AUC is `0.1177` (XGBoost) / `0.1184` (Random Forest), and precision is `0.1570` at the best F1 cutoff—meaning about `84%` (`84.3%`) of High alarms are false alarms.
4. **Training Set A only:** Set B (`20,000` patients from a second hospital) was not used, so cross-hospital generalization is untested.
5. **No laboratory features:** Only `7` vitals and `3` static/time columns were used; lab tests (lactate, WBC, creatinine, etc.) were excluded.
6. **Heavy missing-value filling:** `Temp` (`66.2%` missing) and `DBP` (`48.1%` missing) required extensive forward-fill and training-median imputation.
7. **Class-weighted scores are not probabilities:** Training with `scale_pos_weight` inflates scores (`Medium = 0.453`, `High = 0.760`), so scores are uncalibrated rankings, not true percent probabilities.
8. **Strong dependence on `ICULOS`:** `ICULOS` (`0.4891`) dominates SHAP importance, reflecting stay duration rather than direct physiological deterioration.
9. **Retrospective data with no clinical validation:** Built on historical Challenge 2019 files without prospective hospital testing.

## 10. Ethics and Safe Use
- **Research use only. Not for diagnosis, triage or treatment.**
- Data privacy: PhysioNet Challenge 2019 records are de-identified; no personal details are collected in the app or anonymous survey.
- Automation bias risk: Showing risk scores without context can cause over-trust; PulseGuard mitigates this with the research-only notice, explicit `ICULOS` disclosure, false-alarm reliability table, and SHAP explanations.

## 11. Conclusion and Future Work
- Summary of what worked (clean patient-level pipeline, causal windows, explainable dashboard) and modest predictive power (`ROC-AUC` ~`0.75`, `PR-AUC` ~`0.12`).
- Future work: validate on Training Set B, incorporate selected lab tests with missingness indicators, evaluate time-aware early-detection metrics (PhysioNet utility score), and apply probability calibration.

## 12. References
1. Reyna MA et al. Early Prediction of Sepsis From Clinical Data: The PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 2020.
2. Goldberger AL et al. PhysioBank, PhysioToolkit, and PhysioNet. *Circulation*, 2000.
3. Chen T and Guestrin C. XGBoost: A Scalable Tree Boosting System. *KDD*, 2016.
4. Lundberg SM and Lee SI. A Unified Approach to Interpreting Model Predictions. *NeurIPS*, 2017.

## Appendix
- **Appendix A:** Survey questionnaire (`survey\questions.md`) and raw summary table (`TO FILL`).
- **Appendix B:** Project file list (`config.py`, `src\*.py`, `app.py`, `models\*`, `outputs\*`).

## List of Figures to Include (from `outputs\`)
1. `outputs\windowexample.png` — 6-hour rolling `HRmean` example on one sepsis patient.
2. `outputs\roccurves.png` — ROC curves on test data (3 models).
3. `outputs\prcurves.png` — Precision-recall curves on test data vs. random baseline.
4. `outputs\confusionmatrices.png` — Hourly confusion matrices on test data (3 models).
5. `outputs\risktiers.png` — Sepsis rate across `Low`, `Medium`, and `High` risk tiers.
6. `outputs\shapglobal.png` — Top 15 features by mean `|SHAP|` importance.
7. `outputs\shapbeeswarm.png` — SHAP beeswarm summary plot across 3,000 test hours.
8. `outputs\shappatient.png` — Local SHAP explanation for one flagged sepsis hour.
