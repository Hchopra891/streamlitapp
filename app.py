from io import BytesIO

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Dealer Funnel Dashboard", layout="wide")
st.title("Dealer Funnel Dashboard")
st.caption(
    "Interactive dummy-data dashboard: Users -> Leads -> Sales with trend, YoY growth, and PDF export."
)


@st.cache_data
def make_dummy_data(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dealers = ["A Motors", "B Auto", "C Cars", "D Wheels", "E Mobility", "F Drives"]
    dates = pd.date_range("2023-01-01", "2025-12-01", freq="MS")

    rows = []
    for dealer in dealers:
        scale = rng.uniform(0.85, 1.25)
        dealer_bias = rng.uniform(0.95, 1.15)
        for dt in dates:
            seasonality = 1 + 0.12 * np.sin((dt.month / 12) * 2 * np.pi)
            users = int(max(500, rng.normal(3200, 500) * seasonality * scale))
            lead_rate = np.clip(rng.normal(0.11, 0.018) * dealer_bias, 0.05, 0.2)
            leads = int(max(20, users * lead_rate))
            sale_rate = np.clip(rng.normal(0.24, 0.04) * dealer_bias, 0.08, 0.45)
            sales = int(max(5, leads * sale_rate))

            rows.append(
                {
                    "date": dt,
                    "year": dt.year,
                    "month": dt.strftime("%Y-%m"),
                    "dealer": dealer,
                    "users": users,
                    "leads": leads,
                    "sales": sales,
                }
            )

    df = pd.DataFrame(rows)
    df["user_to_lead_rate"] = df["leads"] / df["users"]
    df["lead_to_sale_rate"] = df["sales"] / df["leads"]
    return df


def annual_metrics(df: pd.DataFrame) -> pd.DataFrame:
    annual = (
        df.groupby("year", as_index=False)[["users", "leads", "sales"]]
        .sum()
        .sort_values("year")
    )
    annual["user_to_lead_rate"] = annual["leads"] / annual["users"]
    annual["lead_to_sale_rate"] = annual["sales"] / annual["leads"]
    for col in ["users", "leads", "sales", "user_to_lead_rate", "lead_to_sale_rate"]:
        annual[f"{col}_yoy"] = annual[col].pct_change()
    return annual


def build_ai_summary(current: pd.Series, previous: pd.Series, top_dealer: pd.Series) -> str:
    leads_yoy = current["leads_yoy"]
    sales_yoy = current["sales_yoy"]
    u2l_yoy = current["user_to_lead_rate_yoy"]
    l2s_yoy = current["lead_to_sale_rate_yoy"]

    def trend_word(value: float) -> str:
        if pd.isna(value):
            return "stable"
        if value > 0.03:
            return "improving"
        if value < -0.03:
            return "declining"
        return "stable"

    return (
        f"AI Summary for {int(current['year'])}: "
        f"Leads are {trend_word(leads_yoy)} ({leads_yoy:.1%}), sales are {trend_word(sales_yoy)} ({sales_yoy:.1%}). "
        f"User->Lead conversion is {current['user_to_lead_rate']:.2%} ({u2l_yoy:.1%} YoY), while Lead->Sale conversion is "
        f"{current['lead_to_sale_rate']:.2%} ({l2s_yoy:.1%} YoY). "
        f"Top dealer by sales is {top_dealer['dealer']} with {int(top_dealer['sales'])} sales. "
        f"Compared with {int(previous['year']) if not previous.empty else 'prior year'}, focus on channels that lift high-intent users "
        f"and replicate top dealer lead qualification workflow."
    )


def build_pdf(
    selected_year: int,
    summary_text: str,
    kpis: dict,
    dealer_table: pd.DataFrame,
) -> bytes:
    buffer = BytesIO()
    with PdfPages(buffer) as pdf:
        fig = plt.figure(figsize=(11, 8.5))
        plt.axis("off")
        fig.text(0.03, 0.95, "Dealer Funnel Dashboard Report", fontsize=18, fontweight="bold")
        fig.text(0.03, 0.91, f"Year: {selected_year}", fontsize=12)
        fig.text(
            0.03,
            0.85,
            (
                f"Users: {kpis['users']:,} | Leads: {kpis['leads']:,} | Sales: {kpis['sales']:,}\n"
                f"User->Lead: {kpis['u2l']:.2%} | Lead->Sale: {kpis['l2s']:.2%}"
            ),
            fontsize=12,
        )
        fig.text(0.03, 0.72, "AI Summary", fontsize=13, fontweight="bold")
        fig.text(0.03, 0.56, summary_text, fontsize=10, wrap=True)
        fig.text(0.03, 0.50, "Dealer Sales Snapshot", fontsize=13, fontweight="bold")

        table_df = dealer_table[["dealer", "users", "leads", "sales"]].copy().head(6)
        table = plt.table(
            cellText=table_df.values,
            colLabels=table_df.columns,
            cellLoc="center",
            colLoc="center",
            bbox=[0.03, 0.08, 0.94, 0.38],
        )
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

    buffer.seek(0)
    return buffer.getvalue()


df = make_dummy_data()
years = sorted(df["year"].unique())

st.sidebar.header("Filters")
selected_year = st.sidebar.selectbox("Select Year", years, index=len(years) - 1)
selected_dealers = st.sidebar.multiselect(
    "Select Dealers",
    options=sorted(df["dealer"].unique()),
    default=sorted(df["dealer"].unique()),
)

filtered = df[(df["year"] == selected_year) & (df["dealer"].isin(selected_dealers))].copy()
if filtered.empty:
    st.warning("No data for selected filters.")
    st.stop()

annual = annual_metrics(df[df["dealer"].isin(selected_dealers)])
current = annual[annual["year"] == selected_year].iloc[0]
previous_df = annual[annual["year"] == selected_year - 1]
previous = previous_df.iloc[0] if not previous_df.empty else pd.Series(dtype=float)

dealer_summary = (
    filtered.groupby("dealer", as_index=False)[["users", "leads", "sales"]]
    .sum()
    .sort_values("sales", ascending=False)
)
top_dealer = dealer_summary.iloc[0]

ai_summary = build_ai_summary(current, previous, top_dealer)
st.subheader("AI Summary")
st.info(ai_summary)

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Users", f"{int(current['users']):,}", f"{current['users_yoy']:.1%} YoY")
col2.metric("Leads", f"{int(current['leads']):,}", f"{current['leads_yoy']:.1%} YoY")
col3.metric("Sales", f"{int(current['sales']):,}", f"{current['sales_yoy']:.1%} YoY")
col4.metric("User -> Lead", f"{current['user_to_lead_rate']:.2%}", f"{current['user_to_lead_rate_yoy']:.1%} YoY")
col5.metric("Lead -> Sale", f"{current['lead_to_sale_rate']:.2%}", f"{current['lead_to_sale_rate_yoy']:.1%} YoY")

st.subheader("Monthly Funnel Trend")
monthly = (
    filtered.groupby("month", as_index=False)[["users", "leads", "sales"]]
    .sum()
    .sort_values("month")
)
st.line_chart(monthly.set_index("month")[["users", "leads", "sales"]], height=320)

st.subheader("Dealer Comparison (Bar Graph)")
st.bar_chart(dealer_summary.set_index("dealer")[["leads", "sales"]], height=320)

st.subheader("Conversion Rate Trend")
conv_monthly = (
    filtered.groupby("month", as_index=False)[["users", "leads", "sales"]]
    .sum()
    .sort_values("month")
)
conv_monthly["user_to_lead_rate"] = conv_monthly["leads"] / conv_monthly["users"]
conv_monthly["lead_to_sale_rate"] = conv_monthly["sales"] / conv_monthly["leads"]
st.line_chart(
    conv_monthly.set_index("month")[["user_to_lead_rate", "lead_to_sale_rate"]],
    height=320,
)

st.subheader("YoY Growth by Metric")
yoy_view = annual[["year", "users_yoy", "leads_yoy", "sales_yoy"]].copy().dropna()
if yoy_view.empty:
    st.caption("Not enough years available for YoY chart.")
else:
    st.bar_chart(yoy_view.set_index("year"), height=280)

st.subheader("Dealer Level Data")
dealer_table = filtered.copy()
dealer_table["user_to_lead_rate"] = dealer_table["leads"] / dealer_table["users"]
dealer_table["lead_to_sale_rate"] = dealer_table["sales"] / dealer_table["leads"]
st.dataframe(
    dealer_table[
        ["date", "dealer", "users", "leads", "sales", "user_to_lead_rate", "lead_to_sale_rate"]
    ],
    use_container_width=True,
)

pdf_bytes = build_pdf(
    selected_year=selected_year,
    summary_text=ai_summary,
    kpis={
        "users": int(current["users"]),
        "leads": int(current["leads"]),
        "sales": int(current["sales"]),
        "u2l": float(current["user_to_lead_rate"]),
        "l2s": float(current["lead_to_sale_rate"]),
    },
    dealer_table=dealer_summary,
)
st.download_button(
    label="Download PDF Report",
    data=pdf_bytes,
    file_name=f"dealer_dashboard_{selected_year}.pdf",
    mime="application/pdf",
)
