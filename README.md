# PulseGuard

PulseGuard is an explainable patient deterioration (sepsis) early-warning prototype built for the **CSC-411 Artificial Intelligence** course at Bahria University Islamabad. Using ICU time-series records from the PhysioNet/Computing in Cardiology Challenge 2019 (Training Set A), it builds causal 6-hour rolling vital-sign features, compares three class-balanced models (Logistic Regression, Random Forest, and XGBoost), maps XGBoost scores to Low / Medium / High risk tiers, and explains predictions using SHAP inside a Streamlit dashboard.

> **Research use only. Not for diagnosis, triage or treatment.**
> This is an academic student prototype with modest predictive scores (`ROC-AUC` ~`0.75`, `PR-AUC` ~`0.12`).

---

## Test Results (`outputs\testscores.csv`)

Evaluated on the sealed test split (`3,051` patients, `118,675` hourly rows, `2.37%` positive hours; random baseline `PR-AUC` = `0.0237`; always predicting "no sepsis" gives `0.9763` accuracy):

| Model | Alarm Level | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | Sepsis Patients Caught | Normal Patients Alarmed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | 0.744 | 0.9502 | 0.1572 | 0.2520 | 0.1936 | 0.7321 | 0.1081 | 0.416 | 0.083 |
| Random Forest | 0.583 | 0.9359 | 0.1511 | 0.3692 | 0.2144 | 0.7539 | 0.1184 | 0.502 | 0.075 |
| XGBoost | 0.760 | 0.9409 | 0.1570 | 0.3412 | 0.2151 | 0.7501 | 0.1177 | 0.427 | 0.027 |

## Risk Level Table (`outputs\risktiers.csv`)

Thresholds chosen on validation data for XGBoost (`models\risktiers.json`: `medium = 0.4526` at `60%` validation recall, `high = 0.7601` from validation F1 optimization):

| Tier | Hours | Share of Hours (%) | Sepsis Rate (%) | Sepsis Hours Inside (%) |
| --- | ---: | ---: | ---: | ---: |
| Low | 92,633 | 78.1 | 1.16 | 38.3 |
| Medium | 19,928 | 16.8 | 3.89 | 27.5 |
| High | 6,114 | 5.2 | 15.70 | 34.1 |

## Key Findings (from saved CSV outputs)

- **No single winner across all metrics:** On validation (`outputs\validationdetails.csv`), XGBoost leads in ROC-AUC (`0.7632`) and PR-AUC (`0.0940`), while Random Forest leads in F1 (`0.1890` vs `0.1859`) and recall (`0.3114` vs `0.2788`). On the sealed test set (`outputs\testscores.csv`), Random Forest leads in ROC-AUC (`0.7539`), PR-AUC (`0.1184`), and `sepsisPatientsCaught` (`50.2%` vs `42.7%`), while XGBoost leads in F1 (`0.2151` vs `0.2144`) and has the lowest `normalPatientsAlarmed` (`2.7%` vs `7.5%`).
- **ICULOS dependence (`outputs\timecheck.csv` & `outputs\shapimportance.csv`):** `ICULOS` is the strongest SHAP feature (`0.4891` vs `0.1340` for `Tempmax`). Removing `ICULOS` drops XGBoost validation ROC-AUC from `0.7632` to `0.6931` and PR-AUC from `0.0940` to `0.0543`, while `ICULOS` alone with Logistic Regression reaches `0.6237` ROC-AUC and `0.0826` PR-AUC.
- **Lead time and false-alarm trade-offs (`outputs\leadtime.csv`):** Out of `293` test sepsis patients, `28` are already labelled `1` at their first recorded hour. Among the remaining `265`, the `High` cut (`0.7601`) alarms early for `106` (median `42.0`h, min `2`h, max `218`h; `49` over `48`h early) with `2.68%` of non-sepsis patients alarmed, while `Medium` (`0.4526`) alarms early for `201` (median `46.0`h, min `1`h, max `264`h; `93` over `48`h early) with `57.51%` of non-sepsis patients alarmed. Early alarms are not all true clinical warnings, and `SepsisLabel` starts 6 hours before clinical sepsis onset.

---

## Project Structure

```text
pulseguard/
├── app.py                  # Streamlit dashboard
├── config.py               # Paths, seed, vital limits, window size
├── requirements.txt        # Python dependencies
├── README.md
├── src/
│   ├── dataloader.py       # Phase 1: load raw .psv files to rawdata.parquet
│   ├── preprocess.py       # Phase 2: clean, split by patient, impute with train medians
│   ├── features.py         # Phase 3: 38 backward 6-hour window features
│   ├── train.py            # Phase 4: train Logistic Regression, Random Forest, XGBoost
│   ├── evaluate.py         # Phase 5: pick validation thresholds and test metrics/plots
│   ├── risklevels.py       # Phase 6a: Low / Medium / High tier thresholds and table
│   ├── explain.py          # Phase 6b: global and single-patient SHAP explanations
│   ├── validationreport.py # Phase 10a: full validation metrics and confusion counts
│   ├── timecheck.py        # Phase 10b: validation ICULOS ablation check
│   ├── leadtime.py         # Phase 10c: test alarm lead time and false-alarm share
│   ├── newrecord.py        # Phase 11: validate, prepare, and score custom records
│   ├── uistyle.py          # Stitch design tokens, dual theme CSS variables, and layout styles
│   ├── uiparts.py          # Reusable Stitch HTML cards, badges, banners, tables, and SHAP markup
│   └── uicharts.py         # Stitch-styled Plotly risk/vital charts and custom legends
├── samples/
│   └── samplerecord.csv    # 12-hour sample ICU CSV template
├── tests/
│   ├── testnewrecord.py    # Unit tests and parity check for custom records
│   └── testmodes.py        # Three-mode Streamlit AppTest integration suite
├── models/
│   ├── trainmedians.csv
│   ├── featurecolumns.json
│   ├── logisticmodel.joblib
│   ├── forestmodel.joblib
│   ├── boostmodel.joblib
│   ├── bestcuts.json
│   └── risktiers.json
├── outputs/
│   ├── windowexample.png
│   ├── validationscores.csv
│   ├── testscores.csv
│   ├── roccurves.png
│   ├── prcurves.png
│   ├── confusionmatrices.png
│   ├── risktiers.csv
│   ├── risktiers.png
│   ├── shapimportance.csv
│   ├── shapglobal.png
│   ├── shapbeeswarm.png
│   ├── shappatient.png
│   ├── validationdetails.csv
│   ├── timecheck.csv
│   └── leadtime.csv
├── report/
│   ├── outline.md
│   ├── demoscript.md
│   └── screenshots/        # 1440px light/dark visual captures and Stitch comparisons
└── survey/
    └── questions.md
```

---

## How to Run

1. Activate the virtual environment and install dependencies if needed (`pip install -r requirements.txt`).
2. Place the PhysioNet Challenge 2019 Training Set A `.psv` files inside `data\raw` (for example `data\raw\trainingSetA\`).
3. Run the pipeline in order from the project root:

```powershell
python -m src.dataloader
python -m src.preprocess
python -m src.features
python -m src.train
python -m src.evaluate
python -m src.risklevels
python -m src.explain
python -m src.validationreport
python -m src.timecheck
python -m src.leadtime
streamlit run app.py
```

---

## Using Your Own Record

The dashboard supports three input modes at the top of the page: **Test patient** (sealed test-set replay), **Upload CSV**, and **Manual entry** (interactive hourly table with a starter stay and a **Score** button). All uploaded or entered rows stay in memory only and are never saved to disk or logged.

### Required CSV Columns and Rules

Download a ready-to-edit 12-hour template directly inside **Upload CSV** mode (**Download template**, backed by `samples\samplerecord.csv`). Files must be `.csv`, `2 MB` or smaller, contain `1` to `336` rows, and use these exact 10 columns:

- `ICULOS`: whole number `>= 1` increasing by `1` each row (hours since ICU admission)
- `Age`: constant across all rows (`14` to `100`)
- `Gender`: constant across all rows (`0` or `1`)
- Vital signs (numeric or blank; physiological limits from `config.py`): `HR` (`20–250`), `O2Sat` (`50–100`), `Temp` (`30–43`), `SBP` (`40–300`), `MAP` (`20–200`), `DBP` (`20–200`), `Resp` (`4–70`)

Blank vital values are filled using forward-fill (`ffill`) per stay, then the saved training medians (`models\trainmedians.csv`).

### Running Custom-Record Tests

```powershell
python -m unittest tests/testnewrecord.py -v
```

### Custom-Record Limitations

- **No true sepsis labels:** Custom CSVs and manual entries have no `SepsisLabel`, so **True sepsis label**, label-based **Accuracy / alert outcome** sections, and the **First positive label** chart marker are hidden or shown as `Not available`.
- **Short stays (< 6 hours):** Records with fewer than 6 rows are allowed, but the 6-hour rolling window features have limited history.
- **Length-of-stay sensitivity & research-only use:** Because `ICULOS` is the model's strongest feature, treat early-stay alerts with extra caution. Scores are uncalibrated ranking signals for academic research only, not clinical decisions.

---

## Design

The Streamlit interface is styled after the Stitch clinical specification in `design\` (`designsystem.md` plus light and dark screens for **Test patient**, **Upload CSV**, and **Manual entry**):

- **Dual Light & Dark Themes:** Configured natively for Streamlit (`[theme.light]` and `[theme.dark]` in `.streamlit\config.toml`, using `Inter` and `JetBrains Mono` with `8px` widget radius) and paired with theme-matched CSS variables detected via `st.context.theme.type` (with `?embed_options=light_theme` and `?embed_options=dark_theme` support).
- **UI Architecture:** CSS tokens and widget selectors live in `src\uistyle.py`, HTML cards/badges/banners/tables/SHAP bars live in `src\uiparts.py`, and Plotly chart styling (`theme=None`, dashed tier cuts, visible event markers, and tooltips) lives in `src\uicharts.py`.
- **Visual Verification:** `1440px` light and dark captures alongside Stitch reference comparisons are saved under `report\screenshots\`.

---

## Deploy

- **Live link:** `https://<your-app-name>.streamlit.app` *(update after deploying on Streamlit Community Cloud)*
- **Run locally:** `pip install -r requirements.txt` followed by `streamlit run app.py` (Python 3.12+ recommended).
- **Data credit:** PhysioNet / Computing in Cardiology Challenge 2019 (Training Set A).
- **Disclaimer:** Research prototype only. Not for clinical diagnosis, triage, or treatment.

---

## Dataset Credit

Dataset: **PhysioNet / Computing in Cardiology Challenge 2019 — Early Prediction of Sepsis from Clinical Data** (Reyna et al., 2020; PhysioNet, Goldberger et al., 2000). Raw `.psv` files and processed `.parquet` files are excluded via `.gitignore` and are not stored in this repository.

## Main Limitations

- **Modest precision and false alarms:** Test PR-AUC is `0.1177` (XGBoost), and at the F1-optimal High threshold (`0.7601`), precision is `0.1570`—so roughly `84%` of High alarms are false alarms.
- **Hour-level and stay-level metric limits:** Hourly F1 penalizes early alerts, while `sepsisPatientsCaught` (`0.427` for XGBoost) counts alarms even if they occur after sepsis onset.
- **Training Set A and vitals only:** Set B (`20,000` patients) and laboratory columns were excluded, limiting cross-hospital generalization and biomarker signal.
- **Heavy missing-value imputation:** `Temp` (`66.2%` missing) and `DBP` (`48.1%` missing) depend strongly on forward-fill and training medians.
- **Length-of-stay dependence & uncalibrated scores:** `ICULOS` (`0.4891`) is the strongest SHAP feature, and class-weighted scores (`0` to `1`) are ranking scores, not true probabilities.

---

**Author:** Talha (`TO FILL` for full name), BS (IT)-6 (A), Bahria University Islamabad, CSC-411 Artificial Intelligence
