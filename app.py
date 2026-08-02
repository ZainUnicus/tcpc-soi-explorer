"""Streamlit viewer for the combined TCPC Schedule of Investments time series.

Reads the raw-text combined CSV produced by the extractor and does light
display-side parsing (strip commas/%, "—" -> NaN, parentheses -> negative)
in memory only — the CSV itself stays raw.

Run:  venv/bin/streamlit run app.py
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CSV_NAME = "tcpc_2021-03-31_2026-03-31_soi.csv"
_HERE = Path(__file__).resolve().parent
# Prefer the copy bundled with the app (needed once deployed); fall back to the
# sibling extractor output when running inside the full repo locally.
_BUNDLED = _HERE / "data" / CSV_NAME
_SIBLING = _HERE.parent / "schedule_of_investments" / "soi_csvs" / CSV_NAME
CSV_PATH = _BUNDLED if _BUNDLED.exists() else _SIBLING

# ---------------------------------------------------------------- palette ----
# Brand chrome — mirrors unicus_website/static/public/css/styles.css :root vars.
NAVY_DEEPEST = "#1A3640"
NAVY_DEEP = "#234550"
NAVY = "#2D5560"
SLATE = "#3E606A"
SLATE_LIGHT = "#5A8A96"
BG_PRIMARY = "#FAFBFC"
BG_SECONDARY = "#F1F4F5"
BG_CARD = "#FFFFFF"
INK = "#1B2D32"       # text-dark
INK_BODY = "#2C3E44"  # text-body
MUTED = "#7E9298"     # text-muted
GRID = "#E6ECEE"      # bg-tertiary
BORDER = "rgba(62, 96, 106, 0.10)"
FONT_BODY = "'DM Sans', -apple-system, sans-serif"
FONT_DISPLAY = "'Cormorant Garamond', Georgia, serif"

# Single-series / sequential charts lead with the brand navy-slate.
SEQ_BRAND = NAVY
# Multi-series charts need distinct, CVD-safe identity hues: the validated
# categorical palette (leads with a blue that harmonises with the navy brand).
# Brand navy itself can't be a categorical slot — too dark/desaturated (reads
# as gray), so identity here uses the validated hues, not brand tints.
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
SURFACE = BG_CARD


# ---------------------------------------------------------------- parsing ----
def parse_number(s):
    """'5,127,551' -> 5127551.0, '(14,422 )' -> -14422.0, '—'/'' -> NaN."""
    if not isinstance(s, str):
        return float("nan")
    s = s.strip().replace(",", "")
    if s in ("", "—", "-"):
        return float("nan")
    neg = s.startswith("(")
    s = s.strip("() ")
    try:
        v = float(s)
    except ValueError:
        return float("nan")
    return -v if neg else v


def parse_pct(s):
    """'6.25 %' -> 6.25, '—'/'' -> NaN."""
    if not isinstance(s, str):
        return float("nan")
    s = s.replace("%", "").strip()
    return parse_number(s)


@st.cache_data
def load_data():
    df = pd.read_csv(CSV_PATH, dtype=str).fillna("")
    df["fair_value_n"] = df["fair_value"].map(parse_number)
    df["cost_n"] = df["cost"].map(parse_number)
    df["par_shares_n"] = df["par_shares"].map(parse_number)
    df["pct_n"] = df["pct_total_cash_and_investments"].map(parse_number)
    df["spread_n"] = df["spread"].map(parse_pct)
    df["coupon_n"] = df["total_coupon"].map(parse_pct)
    df["floor_n"] = df["floor"].map(parse_pct)
    df["period"] = pd.to_datetime(df["reporting_period"])
    return df


def fmt_m(v):
    return "—" if pd.isna(v) else f"${v/1e6:,.1f}M"


def base_layout(fig, ytitle="", title=""):
    # Always pass explicit title text — a bare title_font with no text renders
    # as the string "undefined" in Plotly.
    # Title sits in the top margin; legend just above the plot area, well below
    # it — a bigger top margin keeps the two from overlapping.
    fig.update_layout(
        plot_bgcolor=SURFACE,
        paper_bgcolor=SURFACE,
        font=dict(color=INK_BODY, family=FONT_BODY),
        title=dict(
            text=title, x=0, xanchor="left", y=0.97, yanchor="top",
            font=dict(color=INK, family=FONT_DISPLAY, size=20),
        ),
        margin=dict(l=10, r=10, t=95, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=SLATE_LIGHT, tickfont=dict(color=MUTED))
    fig.update_yaxes(
        gridcolor=GRID, linecolor=SLATE_LIGHT, tickfont=dict(color=MUTED), title=ytitle
    )
    return fig


# ------------------------------------------------------------------- page ----
st.set_page_config(page_title="TCPC SOI Explorer", layout="wide")

# Brand theme — mirrors the unicus_website look (Cormorant Garamond + DM Sans,
# navy/slate palette, uppercase letter-spaced labels, soft card shadows).
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600;700&family=DM+Sans:wght@300;400;500;600;700&display=swap');

    :root {
      --navy-deepest:#1A3640; --navy-deep:#234550; --navy:#2D5560; --slate:#3E606A;
      --slate-light:#5A8A96; --bg-primary:#FAFBFC; --bg-secondary:#F1F4F5;
      --text-dark:#1B2D32; --text-body:#2C3E44; --text-muted:#7E9298;
      --border-light:rgba(62,96,106,0.10);
      --card-shadow:0 2px 20px rgba(45,85,96,0.06);
    }
    html, body, [class*="css"], .stApp { font-family:'DM Sans',-apple-system,sans-serif; }
    .stApp { background:var(--bg-primary); }

    /* Page title as serif display */
    h1 { font-family:'Cormorant Garamond',Georgia,serif !important;
         font-weight:600 !important; color:var(--text-dark) !important;
         letter-spacing:0.01em; }
    h2, h3 { font-family:'Cormorant Garamond',Georgia,serif !important;
             font-weight:600 !important; color:var(--text-dark) !important; }

    /* Accent rule under the title */
    div[data-testid="stCaptionContainer"] p {
      text-transform:uppercase; letter-spacing:0.10em; font-size:0.72rem;
      color:var(--text-muted); }

    /* KPI metric cards */
    div[data-testid="stMetric"] {
      background:#fff; border:1px solid var(--border-light);
      border-radius:10px; padding:1rem 1.25rem; box-shadow:var(--card-shadow); }
    div[data-testid="stMetricLabel"] p {
      text-transform:uppercase; letter-spacing:0.12em; font-size:0.68rem;
      font-weight:600; color:var(--text-muted); }
    div[data-testid="stMetricValue"] {
      font-family:'Cormorant Garamond',Georgia,serif; color:var(--navy);
      font-weight:600; }

    /* "As of" banner above the KPI cards */
    .soi-asof {
      background:var(--bg-secondary); border-left:3px solid var(--slate);
      border-radius:6px; padding:0.5rem 0.9rem; margin-bottom:0.9rem;
      font-size:0.72rem; letter-spacing:0.08em; text-transform:uppercase;
      color:var(--text-muted); }
    .soi-asof strong { color:var(--navy); font-weight:700; }

    /* Sidebar — deep navy anchor, mirrors the site nav/footer */
    section[data-testid="stSidebar"] { background:var(--navy-deep);
      border-right:1px solid rgba(255,255,255,0.06); }
    /* Field labels + headers sit ON the navy — keep them bright */
    section[data-testid="stSidebar"] h2 { letter-spacing:0.06em;
      text-transform:uppercase; font-size:0.9rem; color:#c5d8df !important; }
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] label p,
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"],
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
    section[data-testid="stSidebar"] .stMarkdown p {
      color:#eaf2f4 !important; opacity:1 !important; }
    /* Input controls have light backgrounds — their text must stay dark.
       Scope tightly to real inputs so this never bleeds onto the slider. */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] div[data-baseweb="input"] *,
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div * {
      color:var(--text-body) !important; }
    /* Thumb value (the selected start/end) reads on navy — white */
    section[data-testid="stSidebar"] [data-testid="stSliderThumbValue"],
    section[data-testid="stSidebar"] [data-testid="stSliderThumbValue"] * {
      color:#ffffff !important; opacity:1 !important; }
    /* Hide the min/max tick bar — it duplicates the thumb values at full range */
    section[data-testid="stSidebar"] [data-testid="stSliderTickBar"] {
      display:none !important; }
    /* Selected multiselect tags — slate chip, white text */
    section[data-testid="stSidebar"] span[data-baseweb="tag"] {
      background:var(--slate) !important; }
    section[data-testid="stSidebar"] span[data-baseweb="tag"] * {
      color:#fff !important; }

    /* Hero band behind the title — the site's navy gradient */
    .soi-hero {
      background:linear-gradient(105deg,#1A3640 0%,#1e4550 45%,#355E68 100%);
      margin:-1.5rem -3rem 1.5rem -3rem; padding:2.4rem 3rem 2rem 3rem;
      border-bottom:3px solid var(--slate-light); }
    .soi-hero h1 { color:#fff !important; margin:0; font-size:2.6rem; }
    .soi-hero .eyebrow { text-transform:uppercase; letter-spacing:0.16em;
      font-size:0.72rem; font-weight:600; color:#5A8A96; margin-bottom:0.5rem; }
    .soi-hero .sub { color:#c5d8df; font-size:0.82rem; letter-spacing:0.03em;
      margin-top:0.5rem; }

    /* Tabs */
    button[data-baseweb="tab"] { font-weight:600; letter-spacing:0.04em; }
    button[data-baseweb="tab"][aria-selected="true"] { color:var(--slate) !important; }
    div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] ~ div {
      background-color:var(--slate) !important; }

    /* Buttons */
    div[data-testid="stDownloadButton"] button, .stButton button {
      border-radius:6px; text-transform:uppercase; letter-spacing:0.1em;
      font-size:0.72rem; font-weight:600; border:1px solid var(--slate);
      color:var(--slate); background:#fff; }
    div[data-testid="stDownloadButton"] button:hover, .stButton button:hover {
      background:var(--slate); color:#fff; border-color:var(--slate); }

    /* Radio / selected widgets accent */
    div[role="radiogroup"] label span:first-child { border-color:var(--slate); }
    </style>
    """,
    unsafe_allow_html=True,
)

df = load_data()
periods = sorted(df["reporting_period"].unique())

st.markdown(
    f"""
    <div class="soi-hero">
      <div class="eyebrow">BlackRock TCPC · Schedule of Investments</div>
      <h1>Portfolio Explorer</h1>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- filters ----
# Cross-filtering: each dropdown's options are the values still available given
# the period range and every *other* active filter — so picking a quarter narrows
# the instrument/industry/category choices to what actually exists in it.
FILTERS = {
    "flt_quarter": ("Quarter", "reporting_period"),
    "flt_category": ("Category", "category"),
    "flt_industry": ("Industry", "industry"),
    "flt_instrument": ("Instrument", "instrument"),
}

with st.sidebar:
    st.header("Filters")
    p_from, p_to = st.select_slider(
        "Period range", options=periods, value=(periods[0], periods[-1])
    )
    range_mask = (df["reporting_period"] >= p_from) & (df["reporting_period"] <= p_to)

    def options_for(exclude_key):
        """Values available for one filter, given range + the other filters."""
        m = range_mask.copy()
        for k, (_, c) in FILTERS.items():
            if k == exclude_key:
                continue
            sel = st.session_state.get(k)
            if sel:
                m &= df[c].isin(sel)
        return sorted(df.loc[m, FILTERS[exclude_key][1]].unique())

    for key, (label, _) in FILTERS.items():
        opts = options_for(key)
        # Drop any prior selection that the other filters have made unavailable,
        # otherwise Streamlit errors on a value missing from the options.
        if key in st.session_state:
            st.session_state[key] = [v for v in st.session_state[key] if v in opts]
        st.multiselect(label, opts, key=key)

mask = range_mask.copy()
for k, (_, c) in FILTERS.items():
    sel = st.session_state.get(k)
    if sel:
        mask &= df[c].isin(sel)
f = df[mask]

tab_trends, tab_industry, tab_company, tab_table = st.tabs(
    ["Portfolio trends", "Industry breakdown", "Company drill-down", "Table"]
)

# ----------------------------------------------------------------- trends ----
with tab_trends:
    latest = f["reporting_period"].max()
    lf = f[f["reporting_period"] == latest]
    st.markdown(
        f'<div class="soi-asof">Figures below are for the quarter ending '
        f'<strong>{latest}</strong></div>',
        unsafe_allow_html=True,
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fair value", fmt_m(lf["fair_value_n"].sum()))
    c2.metric("Cost", fmt_m(lf["cost_n"].sum()))
    c3.metric("Positions", f"{len(lf):,}")
    c4.metric("Companies", f"{lf['company'].nunique():,}")

    ts = f.groupby("reporting_period").agg(
        fair_value=("fair_value_n", "sum"),
        cost=("cost_n", "sum"),
        companies=("company", "nunique"),
        positions=("company", "size"),
    )
    fig = go.Figure()
    # Companies & positions ride an invisible overlay axis (never drawn, never
    # touches the USD scale) and are added first so they head the unified hover
    # tooltip as their own rows — above Fair value and Cost, not mixed in.
    for nm, col in [("Companies", "companies"), ("Positions", "positions")]:
        fig.add_scatter(
            x=ts.index, y=ts[col], name=nm, yaxis="y2", mode="lines",
            line=dict(width=0), showlegend=False,
            hovertemplate=f"{nm}: %{{y:,.0f}}<extra></extra>",
        )
    fig.add_scatter(
        x=ts.index, y=ts["fair_value"], name="Fair value", mode="lines",
        line=dict(color=CAT[0], width=2),
        hovertemplate="Fair value: $%{y:,.0f}<extra></extra>",
    )
    fig.add_scatter(
        x=ts.index, y=ts["cost"], name="Cost", mode="lines",
        line=dict(color=CAT[1], width=2),
        hovertemplate="Cost: $%{y:,.0f}<extra></extra>",
    )
    fig = base_layout(fig, "USD", "Fair value vs cost — portfolio total")
    fig.update_layout(yaxis2=dict(overlaying="y", visible=False))
    st.plotly_chart(fig, width='stretch')

    # Companies & positions over time — both counts on a comparable scale, so
    # they share one axis (unlike the USD chart above). Positions always >=
    # companies, since a company can hold several instruments.
    counts = f.groupby("reporting_period").agg(
        companies=("company", "nunique"),
        positions=("company", "size"),
    )
    fig2 = go.Figure()
    for col, name, color in [
        ("companies", "Companies", CAT[2]),
        ("positions", "Positions", CAT[4]),
    ]:
        fig2.add_scatter(
            x=counts.index, y=counts[col], name=name, mode="lines+markers",
            line=dict(color=color, width=2), marker=dict(size=7),
            hovertemplate=f"{name}: %{{y:,.0f}}<extra></extra>",
        )
    st.plotly_chart(
        base_layout(fig2, "Count", "Companies & positions over time"),
        width='stretch',
    )

# --------------------------------------------------------------- industry ----
with tab_industry:
    q = st.selectbox(
        "Quarter", sorted(f["reporting_period"].unique(), reverse=True)
    )
    qf = f[f["reporting_period"] == q]
    by_ind = (
        qf.groupby("industry")["fair_value_n"].sum().sort_values(ascending=True)
    )
    top = by_ind.tail(15)
    figb = go.Figure(
        go.Bar(
            x=top.values, y=top.index, orientation="h",
            marker=dict(color=SEQ_BRAND, cornerradius=4),
            hovertemplate="%{y}: %{x:$,.0f}<extra></extra>",
        )
    )
    figb.update_layout(height=500, showlegend=False)
    st.plotly_chart(
        base_layout(figb, "", f"Top 15 industries by fair value — {q}"),
        width='stretch',
    )

    # Share of top 5 industries (latest quarter's top 5) over time
    top5 = (
        f[f["reporting_period"] == f["reporting_period"].max()]
        .groupby("industry")["fair_value_n"].sum().nlargest(5).index.tolist()
    )
    grp = f.assign(
        ind=f["industry"].where(f["industry"].isin(top5), "Other")
    ).pivot_table(
        index="reporting_period", columns="ind",
        values="fair_value_n", aggfunc="sum",
    ).fillna(0)
    share = grp.div(grp.sum(axis=1), axis=0) * 100
    order = [c for c in top5 if c in share.columns] + (
        ["Other"] if "Other" in share.columns else []
    )
    figs = go.Figure()
    for i, col in enumerate(order):
        figs.add_scatter(
            x=share.index, y=share[col], name=col, mode="lines",
            stackgroup="one",
            line=dict(width=0.5, color=CAT[i] if col != "Other" else MUTED),
            fillcolor=(CAT[i] if col != "Other" else MUTED),
        )
    st.plotly_chart(
        base_layout(figs, "% of fair value", "Fair-value share — top 5 industries vs other"),
        width='stretch',
    )

# ---------------------------------------------------------------- company ----
with tab_company:
    companies = sorted(f["company"].unique())
    if not companies:
        st.info("No companies match the current filters.")
    else:
        comp = st.selectbox("Company (raw name, as reported)", companies)
        cf = f[f["company"] == comp]
        ts = cf.groupby("reporting_period")[["fair_value_n", "cost_n"]].sum()
        figc = go.Figure()
        for i, (col, name) in enumerate(
            [("fair_value_n", "Fair value"), ("cost_n", "Cost")]
        ):
            figc.add_scatter(
                x=ts.index, y=ts[col], name=name, mode="lines+markers",
                line=dict(color=CAT[i], width=2), marker=dict(size=8),
            )
        st.plotly_chart(
            base_layout(figc, "USD", f"{comp} — total position over time"),
            width='stretch',
        )

        st.caption(
            "Note: company names are raw text from the filings — the same "
            "borrower may appear under slightly different spellings across "
            "quarters."
        )

        pivot = cf.pivot_table(
            index="instrument", columns="reporting_period",
            values="fair_value_n", aggfunc="sum",
        )
        st.subheader("Fair value by instrument × quarter")
        st.dataframe(
            pivot.style.format(lambda v: "" if pd.isna(v) else f"{v:,.0f}"),
            width='stretch',
        )

        st.subheader("All rows")
        st.dataframe(
            cf.drop(columns=["period"]).sort_values(
                ["reporting_period", "instrument"]
            ),
            width='stretch', hide_index=True,
        )

# ------------------------------------------------------------------ table ----
with tab_table:
    st.caption(f"{len(f):,} rows match the current filters")
    agg = st.checkbox("Aggregate")
    if agg:
        dims = st.multiselect(
            "Group by",
            ["reporting_period", "category", "industry", "company",
             "instrument"],
            default=["reporting_period", "category"],
        )
        if dims:
            out = f.groupby(dims).agg(
                rows=("company", "size"),
                fair_value=("fair_value_n", "sum"),
                cost=("cost_n", "sum"),
                avg_coupon=("coupon_n", "mean"),
            ).reset_index()
            st.dataframe(out, width='stretch', hide_index=True)
            st.download_button(
                "Download aggregation (CSV)",
                out.to_csv(index=False),
                "soi_aggregation.csv",
            )
    else:
        show = f.drop(columns=["period"])
        st.dataframe(show, width='stretch', hide_index=True)
        st.download_button(
            "Download filtered rows (CSV)",
            show.to_csv(index=False),
            "soi_filtered.csv",
        )
