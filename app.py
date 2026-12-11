import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Financial Literacy Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main { background-color: #f4f6f9; }
    .metric-card {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        text-align: center;
        border: 1px solid #eef2f6;
    }
    .metric-value {
        font-size: 30px;
        font-weight: 700;
        color: #1a365d;
    }
    .metric-label {
        font-size: 14px;
        color: #64748b;
        margin-top: 4px;
        font-weight: 500;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📊 Premium Financial Literacy Survey Dashboard")
st.markdown(
    "An interactive dashboard exploring digital payments, banking, "
    "financial discipline, and digital financial literacy."
)

st.sidebar.header("📁 Data Configuration")
uploaded_file = st.sidebar.file_uploader(
    "Upload survey CSV (optional)", type=["csv"]
)

# Streamlit Cloud runs the app from the repository folder. Keep the CSV
# beside app.py, or upload another CSV through the sidebar.
data_candidates = [
    Path(__file__).resolve().parent / "cleaned_survey_data.csv",
    Path(__file__).resolve().parent / "cleaned_survey_data (1).csv",
    Path("cleaned_survey_data.csv"),
]

try:
    if uploaded_file is not None:
        df_processed = pd.read_csv(uploaded_file)
        st.sidebar.success("Using the uploaded CSV file.")
    else:
        data_path = next((p for p in data_candidates if p.exists()), None)
        if data_path is None:
            st.error(
                "No dataset was found. Add cleaned_survey_data.csv to the "
                "same GitHub repository folder as app.py, or upload a CSV "
                "using the sidebar."
            )
            st.stop()
        df_processed = pd.read_csv(data_path)
        st.sidebar.success(f"Loaded dataset: {data_path.name}")
except Exception as exc:
    st.error(f"Could not load the dataset: {exc}")
    st.stop()

if df_processed.empty:
    st.error("The selected CSV file contains no data.")
    st.stop()

# Identify question columns and calculate any missing domain scores.
question_prefixes = ("dp_q", "ib_q", "fd_q", "dfl_q")
question_cols = [
    col for col in df_processed.columns
    if col.lower().startswith(question_prefixes)
]
domain_question_map = {
    "DP_Score": [c for c in question_cols if c.lower().startswith("dp_q")],
    "IB_Score": [c for c in question_cols if c.lower().startswith("ib_q")],
    "FD_Score": [c for c in question_cols if c.lower().startswith("fd_q")],
    "DFL_Score": [c for c in question_cols if c.lower().startswith("dfl_q")],
}
score_cols = list(domain_question_map)

for score, cols in domain_question_map.items():
    if score not in df_processed.columns:
        if not cols:
            st.error(f"Cannot calculate {score}: no matching question columns found.")
            st.stop()
        df_processed[score] = df_processed[cols].apply(
            pd.to_numeric, errors="coerce"
        ).mean(axis=1)

if "Overall_Score" not in df_processed.columns:
    df_processed["Overall_Score"] = df_processed[score_cols].mean(axis=1)

# Validate columns required by the dashboard.
required_demo_cols = ["Gender", "Educational_Level", "Monthly_Allowance_Income"]
missing_demo_cols = [c for c in required_demo_cols if c not in df_processed.columns]
if missing_demo_cols:
    st.error("Missing required demographic column(s): " + ", ".join(missing_demo_cols))
    st.stop()

# Convert scores to numeric in case the CSV stores them as text.
for col in score_cols + ["Overall_Score"] + question_cols:
    df_processed[col] = pd.to_numeric(df_processed[col], errors="coerce")

# Top metrics
m1, m2, m3, m4 = st.columns(4)
with m1:
    st.markdown(
        '<div class="metric-card"><div class="metric-value">'
        f'{len(df_processed):,}</div><div class="metric-label">Survey Responses</div></div>',
        unsafe_allow_html=True,
    )
with m2:
    st.markdown(
        '<div class="metric-card"><div class="metric-value">'
        f'{len(question_cols)}</div><div class="metric-label">Survey Questions</div></div>',
        unsafe_allow_html=True,
    )
with m3:
    average_score = df_processed["Overall_Score"].mean()
    average_text = f"{average_score:.2f} / 5.0" if pd.notna(average_score) else "N/A"
    st.markdown(
        '<div class="metric-card"><div class="metric-value">'
        f'{average_text}</div><div class="metric-label">Overall Average Score</div></div>',
        unsafe_allow_html=True,
    )
with m4:
    st.markdown(
        '<div class="metric-card"><div class="metric-value">4</div>'
        '<div class="metric-label">Financial Domains</div></div>',
        unsafe_allow_html=True,
    )

st.write("")
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📊 Demographics Analyzer",
        "📈 Domain Benchmarks",
        "📝 Detailed Surveys",
        "🔗 Inter-variable Correlation",
    ]
)

with tab1:
    st.subheader("Demographics Overview")
    c1, c2 = st.columns(2)

    with c1:
        gender_counts = df_processed["Gender"].fillna("Unknown").value_counts().rename_axis("Gender").reset_index(name="Responses")
        fig_gender = px.pie(
            gender_counts,
            names="Gender",
            values="Responses",
            hole=0.4,
            title="Gender Allocation",
            color_discrete_sequence=px.colors.qualitative.Pastel,
        )
        fig_gender.update_layout(
            legend=dict(orientation="h", yanchor="bottom", y=-0.1,
                        xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_gender, use_container_width=True)

    with c2:
        edu_counts = df_processed["Educational_Level"].fillna("Unknown").value_counts().rename_axis("Educational_Level").reset_index(name="Responses")
        fig_edu = px.bar(
            edu_counts,
            x="Educational_Level",
            y="Responses",
            color="Educational_Level",
            title="Education Levels Representation",
            text_auto=True,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        st.plotly_chart(fig_edu, use_container_width=True)

    st.subheader("Income Allocation")
    income_counts = df_processed["Monthly_Allowance_Income"].fillna("Unknown").value_counts().rename_axis("Monthly_Allowance_Income").reset_index(name="Responses")
    fig_inc = px.bar(
        income_counts,
        x="Monthly_Allowance_Income",
        y="Responses",
        color="Monthly_Allowance_Income",
        title="Monthly Allowance or Income Classes",
        text_auto=True,
    )
    st.plotly_chart(fig_inc, use_container_width=True)

with tab2:
    st.subheader("Financial Domains & Benchmarks")
    domain_means = df_processed[score_cols].mean().rename_axis("Domain").reset_index(name="Average Score")
    fig_dom = px.bar(
        domain_means,
        x="Domain",
        y="Average Score",
        color="Domain",
        text_auto=".2f",
        color_discrete_sequence=px.colors.sequential.Tealgrn,
        title="Average Performance Index per Financial Domain",
    )
    st.plotly_chart(fig_dom, use_container_width=True)

    st.subheader("Cross-Demographics Performance Breakdown")
    select_demo = st.selectbox(
        "Choose Demographic Group:",
        required_demo_cols,
    )
    group_data = df_processed.groupby(select_demo, dropna=False)[score_cols].mean().reset_index()
    group_data[select_demo] = group_data[select_demo].fillna("Unknown").astype(str)
    fig_group = px.bar(
        group_data,
        x=select_demo,
        y=score_cols,
        barmode="group",
        title=f"Comparison of Domain Mean Scores Across {select_demo}",
        color_discrete_sequence=px.colors.qualitative.Bold,
    )
    st.plotly_chart(fig_group, use_container_width=True)

with tab3:
    st.subheader("Question-Wise Distribution and Individual Metric Scores")
    if question_cols:
        q_avg = df_processed[question_cols].mean().rename_axis("Survey Question").reset_index(name="Mean Level of Agreement")
        fig_q = px.line(
            q_avg,
            x="Survey Question",
            y="Mean Level of Agreement",
            markers=True,
            title="Index Variation Across Question Items",
        )
        st.plotly_chart(fig_q, use_container_width=True)
    else:
        st.info("No question-level columns (dp_q, ib_q, fd_q, dfl_q) were found.")

    with st.expander("Preview All Sample Rows"):
        st.dataframe(df_processed, use_container_width=True)

with tab4:
    st.subheader("Inter-Domain & Question Correlation Matrix")
    correlation_cols = score_cols + ["Overall_Score"]
    corr = df_processed[correlation_cols].corr(numeric_only=True)
    fig_corr = px.imshow(
        corr,
        text_auto=".2f",
        color_continuous_scale="Bluyl",
        title="Financial Metrics Connection Hotspots (Pearson Correlation)",
        aspect="auto",
    )
    st.plotly_chart(fig_corr, use_container_width=True)
