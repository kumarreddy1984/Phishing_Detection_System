"""
app.py
Streamlit Web Application for:
Phishing Detection System Through Hybrid Machine Learning Based on URL
Final Year B.Tech Major Project (2026)
Department of Computer Science & Engineering (Networks)
Kakatiya Institute of Technology & Science (KITSW), Warangal
"""

import os
import sys
import json
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st

# Configure Streamlit page
st.set_page_config(
    page_title="Phishing Detection System | Hybrid ML on URL Features",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Append src to path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.append(SRC_DIR)

from features import FEATURE_NAMES, extract_features, get_feature_descriptions
from predict import predict_url, predict_batch

MODELS_DIR = os.path.join(BASE_DIR, "models")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")


@st.cache_resource
def load_cached_model():
    model_path = os.path.join(MODELS_DIR, "hybrid_model.joblib")
    if not os.path.exists(model_path):
        return None
    return joblib.load(model_path)


@st.cache_data
def load_metrics():
    summary_path = os.path.join(MODELS_DIR, "metrics_summary.json")
    if os.path.exists(summary_path):
        with open(summary_path, "r") as f:
            return json.load(f)
    return None


def build_confusion_matrix_figure(model_title: str, m_dict: dict, large: bool = False):
    """Build a crisp, high-contrast confusion matrix heatmap with counts, percentages, and quadrant tags."""
    tn, fp, fn, tp = int(m_dict["TN"]), int(m_dict["FP"]), int(m_dict["FN"]), int(m_dict["TP"])
    cm = np.array([[tn, fp], [fn, tp]])

    legit_total = max(tn + fp, 1)
    phish_total = max(fn + tp, 1)
    labels = np.array([
        [f"{tn}\n({tn / legit_total * 100:.1f}%)\nTrue Neg", f"{fp}\n({fp / legit_total * 100:.1f}%)\nFalse Pos"],
        [f"{fn}\n({fn / phish_total * 100:.1f}%)\nFalse Neg", f"{tp}\n({tp / phish_total * 100:.1f}%)\nTrue Pos"]
    ])

    figsize = (6.6, 5.4) if large else (5.2, 4.4)
    fig, ax = plt.subplots(figsize=figsize, dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    vmax = max(legit_total, phish_total)
    sns.heatmap(
        cm,
        annot=labels,
        fmt="",
        cmap="Blues",
        cbar=False,
        vmin=0,
        vmax=vmax,
        linewidths=2.0,
        linecolor="#CBD5E1",
        annot_kws={"size": 14 if large else 12, "weight": "bold"},
        xticklabels=["Legitimate", "Phishing"],
        yticklabels=["Legitimate", "Phishing"],
        ax=ax,
    )

    ax.set_title(
        f"{model_title}\nAcc: {m_dict['Accuracy'] * 100:.2f}%  |  F1: {m_dict['F1-Score'] * 100:.2f}%",
        fontsize=13 if large else 11.5,
        fontweight="bold",
        color="#0F172A",
        pad=12,
    )
    ax.set_xlabel("Predicted Label", fontsize=11.5 if large else 10.5, fontweight="bold", color="#1E293B", labelpad=8)
    ax.set_ylabel("True Label", fontsize=11.5 if large else 10.5, fontweight="bold", color="#1E293B", labelpad=8)
    ax.tick_params(axis="both", labelsize=11 if large else 10, colors="#0F172A")
    fig.tight_layout()
    return fig


def build_metric_comparison_figure(metrics_dict: dict):
    """Build a grouped bar chart comparing evaluation metrics across all 3 models with value labels."""
    metric_keys = ["Accuracy", "Precision", "Recall", "Specificity", "F1-Score", "ROC-AUC"]
    model_specs = [
        ("Logistic Regression", metrics_dict["logistic_regression"], "#3B82F6"),
        ("Random Forest", metrics_dict["random_forest"], "#10B981"),
        ("Hybrid Voting (Soft)", metrics_dict["hybrid_voting"], "#EF4444"),
    ]

    x = np.arange(len(metric_keys))
    width = 0.26

    fig, ax = plt.subplots(figsize=(8.6, 5.4), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    for idx, (label, m_vals, color) in enumerate(model_specs):
        scores = [m_vals[k] for k in metric_keys]
        bars = ax.bar(x + (idx - 1) * width, scores, width, label=label, color=color, edgecolor="#1E293B", linewidth=0.6)
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h * 100:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.2,
                fontweight="bold",
                color="#0F172A",
                rotation=45,
            )

    ax.set_title("Model Performance Metric Comparison", fontsize=13, fontweight="bold", color="#0F172A", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(metric_keys, fontsize=10.5, fontweight="bold", color="#0F172A")
    ax.set_ylabel("Score (0.0 – 1.0)", fontsize=11, fontweight="bold", color="#1E293B")
    ax.set_ylim(0.70, 1.08)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#94A3B8")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=3, frameon=True, fontsize=9.5)
    fig.tight_layout()
    return fig


def build_feature_importance_figure(feat_imp_dict: dict):
    """Build a full-width horizontal Gini importance chart with exact percentage labels."""
    s = pd.Series(feat_imp_dict).sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    bars = ax.barh(s.index, s.values * 100.0, color="#0284C7", edgecolor="#0F172A", linewidth=0.8)
    for bar in bars:
        w = bar.get_width()
        ax.text(
            w + 0.35,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.2f}%",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color="#0F172A",
        )

    ax.set_title("Random Forest Lexical Feature Importance (Gini Impurity Weight %)", fontsize=13.5, fontweight="bold", color="#0F172A", pad=12)
    ax.set_xlabel("Relative Importance (%)", fontsize=11, fontweight="bold", color="#1E293B")
    ax.set_ylabel("Extracted Lexical Feature", fontsize=11, fontweight="bold", color="#1E293B")
    ax.set_xlim(0, max(s.values * 100.0) * 1.15)
    ax.tick_params(axis="both", labelsize=10, colors="#0F172A")
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#94A3B8")
    fig.tight_layout()
    return fig


# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/shield.png", width=70)
    st.title("Phishing Detection")
    st.markdown("**Hybrid Machine Learning System**")
    st.caption("Random Forest + Logistic Regression Soft Voting")
    st.divider()

    st.markdown("### 🎓 Academic Context")
    st.markdown("""
    - **Institution:** KITSW, Warangal
    - **Department:** CSE (Networks)
    - **Project Type:** B.Tech Final Year Major Project
    - **Reference:** IEEE Access (Karim et al., 2023)
    """)
    st.divider()

    st.markdown("### ⚙️ Quick URL Presets")
    sample_category = st.radio("Load Sample URL:", ["None", "Phishing Samples", "Legitimate Samples"])
    selected_sample = ""
    if sample_category == "Phishing Samples":
        selected_sample = st.selectbox("Choose Phishing URL:", [
            "http://login-verify-account-security-update.bankofamerica-online.cc/auth/login.php",
            "http://verify-paypal-identity-secure.com/webscr?cmd=_login-run&account=update",
            "http://192.168.1.100:8080/paypal/login.htm?account=update&token=489271",
            "http://appleid.apple.com-recover-account.id-security-auth.net/verify",
            "http://netflix-billing-update-suspicious-login.info/account//verify"
        ])
    elif sample_category == "Legitimate Samples":
        selected_sample = st.selectbox("Choose Legitimate URL:", [
            "https://www.google.com/search?q=cybersecurity+research",
            "https://en.wikipedia.org/wiki/Phishing",
            "https://github.com/scikit-learn/scikit-learn",
            "https://docs.python.org/3/library/urllib.parse.html",
            "https://stackoverflow.com/questions/tagged/machine-learning"
        ])


# Main Header
st.title("🛡️ Phishing Detection System Through Hybrid Machine Learning Based on URL Features")
st.markdown("""
*An intelligent, real-time URL inspection platform powered by a **Hybrid Voting Classifier (Random Forest + Logistic Regression)** trained on **15 lexical URL features**.*
""")

tabs = st.tabs([
    "🔍 Real-Time URL Inspector",
    "📂 Batch URL Scanner",
    "📊 Model Performance & Metrics"
])


# ----------------------------------------------------
# TAB 1: Real-Time URL Inspector
# ----------------------------------------------------
with tabs[0]:
    st.subheader("Single URL Classification")
    st.write("Enter a complete URL or select a preset from the sidebar to analyze its 15 lexical security features.")

    default_val = selected_sample if selected_sample else "https://www.google.com/search?q=cybersecurity+research"
    input_url = st.text_input("Enter Web URL to Analyze:", value=default_val, help="Type or paste any full URL string")

    col_btn1, col_btn2 = st.columns([1, 5])
    with col_btn1:
        analyze_btn = st.button("🚀 Analyze URL", type="primary")

    if input_url or analyze_btn:
        try:
            res = predict_url(input_url)
            verdict = res["prediction"]
            conf = res["confidence"]
            p_phish = res["phishing_probability"]
            p_legit = res["legitimate_probability"]

            st.divider()

            # Verdict Display
            if verdict == "PHISHING":
                st.error(f"""
                ### 🚨 ALERT: PHISHING URL DETECTED
                **Confidence Score:** `{conf:.2f}%`  
                This URL exhibits high-risk lexical and structural indicators characteristic of fraudulent web pages.
                """)
            else:
                st.success(f"""
                ### 🛡️ VERDICT: LEGITIMATE URL
                **Confidence Score:** `{conf:.2f}%`  
                This URL exhibits safe lexical structures adhering to recognized legitimate web domain conventions.
                """)

            # Metrics row
            m_col1, m_col2, m_col3 = st.columns(3)
            with m_col1:
                st.metric(label="Predicted Verdict", value=verdict, delta="Suspicious" if verdict=="PHISHING" else "Safe")
            with m_col2:
                st.metric(label="Phishing Probability", value=f"{p_phish:.1f}%")
            with m_col3:
                st.metric(label="Legitimate Probability", value=f"{p_legit:.1f}%")

            # Progress indicator
            st.write("**Hybrid Ensemble Probability Gauge:**")
            st.progress(p_phish / 100.0)
            st.caption(f"Legitimate ({p_legit:.1f}%) ◀━━━━━━━━━━━━━━━━━━━━▶ Phishing ({p_phish:.1f}%)")

            # Risk flags
            st.subheader("⚠️ Security Risk Flags")
            if res["risk_flags"]:
                for flag in res["risk_flags"]:
                    st.warning(f"• **Risk Factor:** {flag}")
            else:
                st.info("• No high-risk structural heuristics triggered. URL structure is clean and standard.")

            # Feature Table Breakdown
            st.subheader("🔬 Extracted 15 Lexical Features Breakdown")
            desc_dict = get_feature_descriptions()

            feat_records = []
            for feat_name, val in res["features"].items():
                meta = desc_dict.get(feat_name, {"name": feat_name, "type": "-", "description": "-"})
                feat_records.append({
                    "Feature Name": meta["name"],
                    "Identifier": feat_name,
                    "Extracted Value": val,
                    "Feature Type": meta["type"],
                    "Security Significance": meta["description"]
                })

            feat_df = pd.DataFrame(feat_records)
            st.dataframe(feat_df, width="stretch", hide_index=True)

        except Exception as e:
            st.error(f"Error analyzing URL: {e}")


# ----------------------------------------------------
# TAB 2: Batch URL Scanner
# ----------------------------------------------------
with tabs[1]:
    st.subheader("Batch URL Inspection")
    st.write("Scan multiple URLs concurrently by pasting them below or uploading a CSV file.")

    batch_input = st.text_area(
        "Paste URLs (one per line):",
        height=150,
        value="""https://www.google.com/search?q=cybersecurity
http://login-verify-account-security-update.bankofamerica-online.cc/auth/login.php
https://en.wikipedia.org/wiki/Phishing
http://192.168.1.100:8080/paypal/login.htm?account=update&token=489271
https://github.com/scikit-learn/scikit-learn
http://verify-paypal-identity-secure.com/webscr?cmd=_login-run"""
    )

    if st.button("🔍 Scan Batch URLs", type="primary"):
        urls = [u.strip() for u in batch_input.splitlines() if u.strip()]
        if urls:
            with st.spinner(f"Analyzing {len(urls)} URLs..."):
                results = predict_batch(urls)

            summary_rows = []
            for r in results:
                summary_rows.append({
                    "URL": r["url"],
                    "Verdict": r["prediction"],
                    "Confidence (%)": r["confidence"],
                    "Phishing Prob (%)": r["phishing_probability"],
                    "Legitimate Prob (%)": r["legitimate_probability"],
                    "Risk Flags Count": len(r["risk_flags"])
                })

            res_df = pd.DataFrame(summary_rows)
            st.dataframe(res_df, width="stretch")

            phish_count = sum(1 for r in results if r["is_phishing"])
            legit_count = len(results) - phish_count

            b_c1, b_c2, b_c3 = st.columns(3)
            b_c1.metric("Total URLs Scanned", len(results))
            b_c2.metric("Phishing Detected", phish_count)
            b_c3.metric("Legitimate Detected", legit_count)

            csv_data = res_df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download Batch Report (CSV)", data=csv_data, file_name="phishing_batch_scan_report.csv", mime="text/csv")


# ----------------------------------------------------
# TAB 3: Model Performance & Metrics Dashboard
# ----------------------------------------------------
with tabs[2]:
    st.subheader("Model Evaluation & Performance Benchmarks")
    metrics_data = load_metrics()

    if metrics_data:
        m = metrics_data["metrics"]
        cv = metrics_data.get("cv_scores", {})

        st.markdown("### 🏆 Comparison Table (Holdout Test Set: 2,000 URLs)")
        comp_data = {
            "Model": ["Logistic Regression", "Random Forest", "Hybrid Voting (Soft)"],
            "Accuracy": [m["logistic_regression"]["Accuracy"], m["random_forest"]["Accuracy"], m["hybrid_voting"]["Accuracy"]],
            "Precision": [m["logistic_regression"]["Precision"], m["random_forest"]["Precision"], m["hybrid_voting"]["Precision"]],
            "Recall": [m["logistic_regression"]["Recall"], m["random_forest"]["Recall"], m["hybrid_voting"]["Recall"]],
            "Specificity": [m["logistic_regression"]["Specificity"], m["random_forest"]["Specificity"], m["hybrid_voting"]["Specificity"]],
            "F1-Score": [m["logistic_regression"]["F1-Score"], m["random_forest"]["F1-Score"], m["hybrid_voting"]["F1-Score"]],
            "ROC-AUC": [m["logistic_regression"]["ROC-AUC"], m["random_forest"]["ROC-AUC"], m["hybrid_voting"]["ROC-AUC"]],
            "5-Fold CV Acc": [
                f"{cv.get('logistic_regression', {}).get('mean', 0):.4f} ± {cv.get('logistic_regression', {}).get('std', 0):.4f}",
                f"{cv.get('random_forest', {}).get('mean', 0):.4f} ± {cv.get('random_forest', {}).get('std', 0):.4f}",
                f"{cv.get('hybrid_voting', {}).get('mean', 0):.4f} ± {cv.get('hybrid_voting', {}).get('std', 0):.4f}"
            ]
        }
        df_comp = pd.DataFrame(comp_data)
        st.dataframe(df_comp.style.format({
            "Accuracy": "{:.4f}",
            "Precision": "{:.4f}",
            "Recall": "{:.4f}",
            "Specificity": "{:.4f}",
            "F1-Score": "{:.4f}",
            "ROC-AUC": "{:.4f}"
        }), width="stretch", hide_index=True)

        st.markdown("""
        > **Key Takeaway:** The **Hybrid Voting Classifier (Soft Voting)** combines the high discriminative power of Random Forest with the calibrated probabilities of Logistic Regression, achieving balanced high precision (>92%) and low false alarm rates.
        """)

    st.divider()
    st.subheader("📈 Visual Performance Analytics")

    # 1. Confusion Matrices — Full-Width Clear Vision Section
    st.markdown("#### 1. Confusion Matrices (Test Set: 2,000 URLs — 1,000 Legitimate & 1,000 Phishing)")
    if metrics_data:
        m = metrics_data["metrics"]
        cm_view = st.radio(
            "Confusion Matrix View Mode:",
            [
                "All 3 Models (Side-by-Side Clear View)",
                "Hybrid Voting (Soft) — Zoom",
                "Random Forest — Zoom",
                "Logistic Regression — Zoom",
            ],
            horizontal=True,
        )

        if cm_view == "All 3 Models (Side-by-Side Clear View)":
            cm_cols = st.columns(3)
            model_list = [
                ("Logistic Regression", "logistic_regression"),
                ("Random Forest", "random_forest"),
                ("Hybrid Voting (Soft)", "hybrid_voting"),
            ]
            for col, (m_label, m_key) in zip(cm_cols, model_list):
                with col:
                    fig_cm = build_confusion_matrix_figure(m_label, m[m_key], large=False)
                    st.pyplot(fig_cm, width="stretch")
                    plt.close(fig_cm)
                    md = m[m_key]
                    st.caption(
                        f"Cleared: **{md['TN']}** Safe | False Alarms: **{md['FP']}** | "
                        f"Blocked: **{md['TP']}** Phish | Missed: **{md['FN']}**"
                    )
        else:
            key_map = {
                "Hybrid Voting (Soft) — Zoom": ("Hybrid Voting (Soft)", "hybrid_voting"),
                "Random Forest — Zoom": ("Random Forest", "random_forest"),
                "Logistic Regression — Zoom": ("Logistic Regression", "logistic_regression"),
            }
            m_label, m_key = key_map[cm_view]
            _, center_col, _ = st.columns([0.8, 2.2, 0.8])
            with center_col:
                fig_cm = build_confusion_matrix_figure(m_label, m[m_key], large=True)
                st.pyplot(fig_cm, width="stretch")
                plt.close(fig_cm)
                md = m[m_key]
                st.info(
                    f"**{m_label} Summary:** Accuracy **{md['Accuracy']*100:.2f}%** | "
                    f"Precision **{md['Precision']*100:.2f}%** | Specificity **{md['Specificity']*100:.2f}%** | "
                    f"True Positives **{md['TP']}**, True Negatives **{md['TN']}**, False Positives **{md['FP']}**, False Negatives **{md['FN']}**"
                )
    else:
        cm_file = os.path.join(REPORTS_DIR, "confusion_matrices.png")
        if os.path.exists(cm_file):
            st.image(cm_file, caption="Confusion Matrices across all 3 models", width="stretch")

    st.divider()

    # 2. ROC Curves & Metric Bar Comparison (Spacious Side-by-Side)
    p_col1, p_col2 = st.columns(2)
    with p_col1:
        st.markdown("#### 2. Receiver Operating Characteristic (ROC)")
        roc_file = os.path.join(REPORTS_DIR, "roc_curves.png")
        if os.path.exists(roc_file):
            st.image(roc_file, caption="ROC Curves comparing LR, RF, and Hybrid Voting", width="stretch")

    with p_col2:
        st.markdown("#### 3. Model Metric Bar Comparison")
        if metrics_data:
            fig_mc = build_metric_comparison_figure(metrics_data["metrics"])
            st.pyplot(fig_mc, width="stretch")
            plt.close(fig_mc)
        else:
            mc_file = os.path.join(REPORTS_DIR, "model_comparison.png")
            if os.path.exists(mc_file):
                st.image(mc_file, caption="Accuracy, Precision, Recall, F1, and AUC Comparison", width="stretch")

    st.divider()

    # 3. Feature Importance (Full Width for Clear Label Visibility)
    st.markdown("#### 4. Random Forest Feature Importance (Top 15 Lexical Attributes)")
    if metrics_data and "feature_importance" in metrics_data:
        fig_fi = build_feature_importance_figure(metrics_data["feature_importance"])
        st.pyplot(fig_fi, width="stretch")
        plt.close(fig_fi)
    else:
        fi_file = os.path.join(REPORTS_DIR, "feature_importance.png")
        if os.path.exists(fi_file):
            st.image(fi_file, caption="Gini Feature Importance ranking of the 15 features", width="stretch")
