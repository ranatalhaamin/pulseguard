# PulseGuard 3-Minute Demo Video Script

> **Research use only. Not for diagnosis, triage or treatment.**

---

## Spoken Script & Timings

### 0:00 – 0:20 | The Problem
"Hi, I'm Talha, and this is **PulseGuard**, my individual AI project for CSC-411 at Bahria University Islamabad. Sepsis is a life-threatening condition in the ICU where hours matter, yet black-box alerts without reasons are hard for clinicians to trust. PulseGuard is an explainable early-warning prototype—built for **research use only, not for diagnosis, triage, or treatment**."

### 0:20 – 0:50 | Data and Pipeline
"The model uses the PhysioNet/CinC Challenge 2019 dataset—Training Set A only—covering `20,336` ICU patients and `790,215` hourly rows, where just `2.17%` of hours are labelled sepsis. To prevent any data leakage, I split strictly by patient—`14,235` train, `3,050` validation, `3,051` test—clipped impossible values, filled gaps using patient forward-fill and training medians only, and built `38` backward-looking 6-hour window features across 7 vital signs. Then I trained Logistic Regression, Random Forest, and XGBoost with class weights."

### 0:50 – 1:20 | Results (The Accuracy Trap & PR-AUC)
"Because only `2.37%` of test hours are sepsis, a model that always says 'no sepsis' scores `97.63%` accuracy while missing every patient. So accuracy is a trap. Instead, I evaluated precision-recall: against a random baseline PR-AUC of `0.0237`, XGBoost reached a test PR-AUC of `0.1177` and ROC-AUC of `0.7501`, with F1 `0.2151`—roughly five times better than random, though still a modest student prototype. Using validation thresholds, risk scores map into Low, Medium, and High tiers where sepsis rises from `1.16%` in Low to `15.7%` in High."

### 1:20 – 2:10 | Live Dashboard Walkthrough
"Here is the live Streamlit dashboard. At the top is the clear research-only notice. In the sidebar, I pick a patient who developed sepsis and move the hour slider across their ICU stay—notice the app only uses hours up to the slider and never looks ahead. Next, I open the **What if? Change the latest vitals** box and raise heart rate (`HR`) and respiratory rate (`Resp`). Immediately, the risk score climbs and the risk badge and trend chart update."

### 2:10 – 2:35 | "Why This Score?" & the `ICULOS` Note
"Below the charts, **Why this score?** uses SHAP values from XGBoost to show which features pushed the risk up in red or down in blue. One honest finding is that `ICULOS`—hours spent in the ICU—is the strongest single feature overall (`0.4891`), because sepsis tends to occur later in ICU stays. Calling that out keeps the explanation transparent instead of pretending every alert comes purely from bedside vitals."

### 2:35 – 2:50 | Limitations & Safe Use
"PulseGuard has clear limitations: precision at the High threshold is `0.157`, meaning about `84%` of High alarms are still false alarms; it uses Set A only without lab tests; and `Temp` and `DBP` required heavy imputation. Again, it is for research use only, never diagnosis, triage, or treatment."

### 2:50 – 3:00 | Close
"Thank you for watching. You can explore the code, pipeline, and results on GitHub at `TO FILL`."

---

## Shot List (What to Show on Screen)

| Time | What to Show on Screen |
| --- | --- |
| 0:00 – 0:20 | Title slide or `README.md` showing PulseGuard title and research-only banner. |
| 0:20 – 0:50 | Quick scroll through `src\` files + `outputs\windowexample.png` showing 6-hour rolling mean. |
| 0:50 – 1:20 | `outputs\prcurves.png`, `outputs\testscores.csv` / results slide, and `outputs\risktiers.png`. |
| 1:20 – 2:10 | Live `streamlit run app.py`: highlight research-only banner, pick a sepsis patient in sidebar, drag hour slider, expand "What if?" box, raise `HR` and `Resp`, show updated score, badge, and Plotly charts. |
| 2:10 – 2:35 | Scroll down to "Why this score?" SHAP bar chart + bullet list + `ICULOS` caption (optionally flash `outputs\shapglobal.png`). |
| 2:35 – 2:50 | Expand "How reliable are the levels?" table and show the limitations / research-only notice. |
| 2:50 – 3:00 | End slide with GitHub repository URL (`TO FILL`) and course details. |

---

## LinkedIn Post Draft (~80 words)

I built **PulseGuard**, an explainable sepsis early-warning prototype for my CSC-411 Artificial Intelligence course at Bahria University Islamabad. Using PhysioNet Challenge 2019 data (`20,336` patients), I built a leakage-free patient-split pipeline with 6-hour backward window features and compared Logistic Regression, Random Forest, and XGBoost (`0.7501` ROC-AUC, `0.1177` PR-AUC vs. `0.0237` random baseline). A Streamlit dashboard pairs Low/Medium/High risk tiers with SHAP explanations and what-if vital checks. Modest student prototype—research use only, not for diagnosis, triage, or treatment. Code: `TO FILL`
