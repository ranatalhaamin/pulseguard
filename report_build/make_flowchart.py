# Generates a clean end-to-end PulseGuard workflow flowchart including validation loop.
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

fig, ax = plt.subplots(figsize=(11, 13.5), dpi=220)
ax.set_xlim(0, 100)
ax.set_ylim(0, 128)
ax.axis("off")
fig.patch.set_facecolor("#FFFFFF")


def drawBox(x, y, w, h, title, body, fill="#F8FAFC", edge="#0F766E", titleColor="#0F172A"):
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2),
        w,
        h,
        boxstyle="round,pad=0.6,rounding_size=1.8",
        facecolor=fill,
        edgecolor=edge,
        linewidth=1.6,
    )
    ax.add_patch(box)
    ax.text(
        x, y + h * 0.20, title, ha="center", va="center",
        fontsize=10.5, fontweight="bold", color=titleColor, family="DejaVu Sans",
    )
    ax.text(
        x, y - h * 0.16, body, ha="center", va="center",
        fontsize=8.6, color="#334155", family="DejaVu Sans", linespacing=1.28,
    )


def drawDiamond(x, y, w, h, label, fill="#FFFBEB", edge="#D97706"):
    pts = [(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)]
    poly = Polygon(pts, closed=True, facecolor=fill, edgecolor=edge, linewidth=1.7)
    ax.add_patch(poly)
    ax.text(
        x, y, label, ha="center", va="center",
        fontsize=9.0, fontweight="bold", color="#78350F", family="DejaVu Sans", linespacing=1.2,
    )


def arrow(x1, y1, x2, y2, label="", lx=None, ly=None, color="#475569", rad=0.0):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.45,head_length=0.7",
            color=color,
            lw=1.5,
            connectionstyle=f"arc3,rad={rad}",
        ),
    )
    if label:
        tx = lx if lx is not None else (x1 + x2) / 2
        ty = ly if ly is not None else (y1 + y2) / 2
        ax.text(
            tx, ty, label, ha="center", va="center",
            fontsize=8.2, fontweight="bold", color=color,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF", edgecolor="none"),
        )


# Title banner
ax.text(50, 125.2, "PulseGuard End-to-End Machine Learning & Dashboard Workflow",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#0F172A")
ax.text(50, 122.7, "Offline Training Pipeline (Phases 1-6, 10)  ->  Online Explainable Inference (app.py)",
        ha="center", va="center", fontsize=9.2, color="#475569")

# Stage 1: Data ingestion
drawBox(50, 115.5, 62, 8.2,
        "1. Data Ingestion (src/dataloader.py)",
        "Load PhysioNet/CinC 2019 Set A (.psv): 20,336 ICU patients, 790,215 hours\nKeep 7 vitals + Age, Gender, ICULOS + SepsisLabel -> rawdata.parquet",
        fill="#EFF6FF", edge="#2563EB")

arrow(50, 110.8, 50, 106.8)

# Stage 2: Cleaning & patient split
drawBox(50, 101.2, 68, 9.5,
        "2. Preprocessing & Patient-Level Split (src/preprocess.py)",
        "Clip out-of-range vitals to NaN (config.limits) -> shuffle patients (seed=42)\nSplit 70% Train (14,235) | 15% Validation (3,050) | 15% Test (3,051)\nCausal ffill per patient -> fill remaining blanks using Train medians only",
        fill="#F0FDFA", edge="#0F766E")

arrow(50, 95.8, 50, 91.8)

# Stage 3: Features
drawBox(50, 86.8, 66, 8.4,
        "3. Causal 6-Hour Window Features (src/features.py)",
        "For each of 7 vitals: backward rolling(6) mean, min, max, and 6h change\nCombine 28 window + 10 base inputs = 38 features (featurecolumns.json)",
        fill="#F0FDFA", edge="#0F766E")

arrow(35, 82.0, 35, 78.2)

# Stage 4: Training + Validation Loop
drawBox(35, 72.2, 48, 10.2,
        "4. Model Training (src/train.py)",
        "Fit Logistic Regression, Random Forest, XGBoost on Train split\nClass weighting: balanced / scale_pos_weight = 45.91\nCompare candidates & run XGBoost early-stopping rounds",
        fill="#F8FAFC", edge="#0F766E")

drawDiamond(77, 72.2, 29, 11.2,
            "Validation\nPR-AUC improves\nwithin 30 rounds?",
            fill="#FFFBEB", edge="#D97706")

arrow(59.6, 72.2, 62.5, 72.2)

# Yes loop back from Validation Diamond top to Training top
ax.annotate(
    "",
    xy=(47, 77.9),
    xytext=(77, 77.9),
    arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.7", color="#D97706", lw=1.5,
                    connectionstyle="arc3,rad=0.22"),
)
ax.text(63, 81.6, "Yes: add tree (max 400)", ha="center", va="center",
        fontsize=8.2, fontweight="bold", color="#B45309",
        bbox=dict(boxstyle="round,pad=0.2", facecolor="#FFFFFF", edgecolor="none"))

# No arrow down to Thresholds
arrow(77, 66.5, 77, 60.5, label="No: keep best (24 trees)", lx=85.5, ly=63.6, color="#D97706")
# Also from Train -> Validation threshold tuning conceptually linked into box 5
drawBox(50, 55.2, 72, 8.8,
        "5. Validation Threshold Tuning (src/evaluate.py, src/risklevels.py)",
        "Use Validation split ONLY: pick F1-optimal High cut (0.7601 -> bestcuts.json)\nand 60%-recall Medium cut (0.4526 -> risktiers.json); freeze thresholds",
        fill="#FEF3C7", edge="#D97706")

arrow(50, 50.2, 50, 46.2)

# Stage 6: Test Evaluation + SHAP + Audits
drawBox(50, 40.8, 72, 9.2,
        "6. Sealed Test Evaluation & Audits (evaluate.py, explain.py, leadtime.py, timecheck.py)",
        "Evaluate frozen models once on Test (XGBoost: ROC-AUC 0.7501, PR-AUC 0.1177)\nCompute TreeSHAP global/local attributions, tier sepsis rates, & ICULOS ablation check",
        fill="#F8FAFC", edge="#475569")

arrow(32, 35.6, 32, 31.6)

# Stage 7: Online Dashboard & Custom Input Validation
drawBox(32, 25.8, 46, 9.8,
        "7. Streamlit Dashboard Inputs (app.py)",
        "Mode 1: Test patient replay (up to Hour h)\nMode 2: Upload CSV (<= 2 MB, in-memory only)\nMode 3: Manual entry table (1 to 336 rows)",
        fill="#EFF6FF", edge="#2563EB")

drawDiamond(76, 25.8, 28, 10.6,
            "Custom record:\nPasses schema &\nlimit checks?",
            fill="#FFFBEB", edge="#DC2626")

arrow(55.6, 25.8, 62.0, 25.8)

# Invalid branch
drawBox(86, 11.2, 24, 8.2,
        "Friendly Error",
        "Show plain error banner\n(capped at 10 issues;\nno traceback, zero save)",
        fill="#FFEDEA", edge="#DC2626", titleColor="#93000B")
arrow(84.5, 21.8, 86.0, 16.0, label="No", lx=87.8, ly=19.2, color="#DC2626")

# Valid branch & direct Test replay branch
arrow(32, 20.3, 32, 16.5, label="Test replay", lx=24.8, ly=18.5, color="#2563EB")
drawBox(39, 10.5, 64, 10.8,
        "8. Real-Time Inference & Output (app.py, newrecord.py, uicharts.py)",
        "ffill + Train medians -> 38 features -> XGBoost risk score (0-1) & Low/Med/High badge\nRender Risk & Vital Plotly charts, Top-8 SHAP drivers + plain-English bullets, reliability & caveats",
        fill="#DCFCE7", edge="#16A34A", titleColor="#005320")

arrow(67.5, 21.8, 56.0, 16.5, label="Yes (Custom valid)", lx=66.8, ly=19.3, color="#16A34A")

plt.tight_layout(pad=0.6)
plt.savefig("report_build/flowchart.png", dpi=220, bbox_inches="tight", facecolor="#FFFFFF")
plt.close()
print("Saved report_build/flowchart.png")
