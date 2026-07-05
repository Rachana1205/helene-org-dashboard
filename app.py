"""
Hurricane Helene — Organization Communication Dashboard
Descriptive analysis of how organizations tweeted around Helene's landfall.

Run locally:   streamlit run app.py
Deploy:        push this folder to GitHub → share.streamlit.io → app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

BASE = Path(__file__).parent
DATA = BASE / "data"

st.set_page_config(page_title="Helene · Org Communication", layout="wide",
                   page_icon="🌀", initial_sidebar_state="expanded")

# clean light template for every chart
pio.templates.default = "plotly_white"

st.markdown("""
<style>
:root { --blue:#0b5cad; --blue-d:#083f78; --ink:#0b3a63; --muted:#5a6b7b;
        --line:#cbdcec; --orange:#f39019; --red:#d64045; --green:#3fa34d; }
.stApp { background:#e9f0f8; }
.block-container { padding-top: 1rem; max-width: 1300px; }

/* ── solid blue safety-portal header ──────────────────────────── */
.hero { position:relative; overflow:hidden; border-radius:12px; padding:18px 26px;
    margin-bottom:16px; color:#fff; display:flex; align-items:center; gap:18px;
    background: linear-gradient(180deg, #0f66be 0%, #0b5cad 100%);
    box-shadow: 0 6px 18px rgba(11,45,71,.25); border:1px solid #0a4f97; }
.hero .cyc { width:56px; height:56px; flex:0 0 56px; animation: spin 18s linear infinite;
    transform-origin:center; opacity:.95; }
@keyframes spin { to { transform: rotate(360deg); } }
.hero h1 { font-size:23px; margin:0; font-weight:800; letter-spacing:.3px; text-transform:uppercase; line-height:1.15; }
.hero p  { margin:5px 0 0; font-size:12.5px; color:#d6e8fa; letter-spacing:.02em; }

/* ── KPI tiles: white, colored accent bar, uppercase label ────── */
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line);
    border-left:7px solid var(--blue); border-radius:9px; padding:13px 16px 11px;
    box-shadow:0 2px 7px rgba(11,45,71,.10); }
[data-testid="column"]:nth-child(2) [data-testid="stMetric"] { border-left-color:var(--orange); }
[data-testid="column"]:nth-child(3) [data-testid="stMetric"] { border-left-color:var(--red); }
[data-testid="column"]:nth-child(4) [data-testid="stMetric"] { border-left-color:var(--green); }
[data-testid="stMetricValue"] { font-size:27px; font-weight:800; color:var(--ink); }
[data-testid="stMetricLabel"] p { color:var(--muted); font-weight:700; text-transform:uppercase;
    font-size:10.5px; letter-spacing:.05em; }

/* ── charts + tables as white cards with top accent ───────────── */
[data-testid="stPlotlyChart"] { background:#fff; border:1px solid var(--line);
    border-top:4px solid var(--blue); border-radius:9px; padding:8px 12px 4px;
    box-shadow:0 2px 7px rgba(11,45,71,.10); }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:9px;
    box-shadow:0 2px 7px rgba(11,45,71,.10); overflow:hidden; }

/* ── segmented blue tabs ──────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] { gap:4px; background:#d4e3f2; padding:5px;
    border-radius:10px; border:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { border-radius:7px; padding:8px 16px; font-weight:700;
    color:var(--ink); font-size:13px; }
.stTabs [aria-selected="true"] { background:var(--blue) !important; color:#fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { background:transparent; }

/* ── section headings with accent bar ─────────────────────────── */
h2, h3 { color:var(--ink); font-weight:800; }
[data-testid="stMarkdownContainer"] h3 { border-left:5px solid var(--orange);
    padding-left:11px; margin-top:.2rem; }
.stSubheader, div[data-testid="stMarkdownContainer"] > p > strong { color:var(--ink); }
section[data-testid="stSidebar"] { background:#ffffff; border-right:1px solid var(--line); }
section[data-testid="stSidebar"] h1 { color:var(--blue); font-weight:800; }
</style>
""", unsafe_allow_html=True)

THEMES = ["evacuation", "shelter", "flooding", "power", "roads", "rescue", "warning", "relief"]
THEME_COLORS = {
    "evacuation": "#e4572e", "shelter": "#f6ae2d", "flooding": "#2a9d8f",
    "power": "#8367c7", "roads": "#8d99ae", "rescue": "#d1495b",
    "warning": "#f79256", "relief": "#4c9f70",
}
ACCENT = "#e4572e"


@st.cache_data
def load():
    df = pd.read_parquet(DATA / "org_tweets.parquet")
    df["ts_et"] = pd.to_datetime(df["ts_et"])
    meta = json.loads((DATA / "meta.json").read_text())
    meta["landfall_et"] = pd.to_datetime(meta["landfall_et"])
    return df, meta


def phase(h):
    if h < -24:  return "1 · Pre-landfall (>1 day out)"
    if h < 0:    return "2 · Imminent (<1 day out)"
    if h < 24:   return "3 · Impact (landfall day)"
    if h < 72:   return "4 · Immediate aftermath"
    return "5 · Recovery"


df, meta = load()
LANDFALL = meta["landfall_et"]
df["phase"] = df["hours_from_landfall"].map(phase)

# ── sidebar filters ──────────────────────────────────────────────────────────
st.sidebar.title("🌀 Filters")
states = ["FL", "GA", "NC", "SC", "TN", "VA", "National/Other"]
sel_states = st.sidebar.multiselect("States (inferred from org identity)", states, default=states)

cats = sorted(df["taxonomy_category"].dropna().unique().tolist())
sel_cats = st.sidebar.multiselect("Org taxonomy", cats, default=cats)

dmin, dmax = df["ts_et"].min().date(), df["ts_et"].max().date()
drange = st.sidebar.slider("Date range (ET)", dmin, dmax, (dmin, dmax))

f = df[df["state"].isin(sel_states) & df["taxonomy_category"].isin(sel_cats)
       & (df["ts_et"].dt.date >= drange[0]) & (df["ts_et"].dt.date <= drange[1])].copy()

st.sidebar.markdown("---")
st.sidebar.metric("Tweets in view", f"{len(f):,}")
st.sidebar.metric("Organizations", f"{f['author_id'].nunique():,}")
st.sidebar.caption(meta["landfall_label"])

# ── header + KPIs ────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <svg class="cyc" viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg">
    <g fill="none" stroke="#ffffff" stroke-width="10" stroke-linecap="round">
      <path d="M100 18 C 156 34, 182 96, 150 138 C 128 166, 86 168, 66 150"/>
      <path d="M182 100 C 166 156, 104 182, 62 150 C 34 128, 32 86, 50 66"/>
      <path d="M100 182 C 44 166, 18 104, 50 62 C 72 34, 114 32, 134 50"/>
    </g>
    <circle cx="100" cy="100" r="14" fill="#ffffff"/>
  </svg>
  <div>
    <h1>Hurricane Helene · Organization Communication</h1>
    <p>Descriptive analysis of organizational X/Twitter activity around landfall &nbsp;·&nbsp;
       Perry, FL &nbsp;·&nbsp; September 26, 2024 &nbsp;·&nbsp; 141,083 organization tweets</p>
  </div>
</div>
""", unsafe_allow_html=True)

if len(f) == 0:
    st.warning("No tweets match the current filters.")
    st.stop()

hourly = f.set_index("ts_et").resample("1h").size()
peak_time = hourly.idxmax()
peak_hrs = (peak_time - LANDFALL).total_seconds() / 3600
se_rate = 100 * f["shelter_or_evac"].mean()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Org tweets", f"{len(f):,}")
k2.metric("Peak volume", f"{int(hourly.max()):,}/hr",
          f"{peak_hrs:+.0f}h vs landfall")
k3.metric("Shelter / evacuation tweets", f"{int(f['shelter_or_evac'].sum()):,}", f"{se_rate:.1f}% of volume")
k4.metric("Total impressions", f"{f['impression_count'].sum()/1e6:.1f}M")

tab1, tabf, tab2, tab3, tab4 = st.tabs(
    ["1 · Timing & Landfall", "2 · How Often", "3 · Shelter & Evacuation",
     "4 · Regional", "5 · What They're Saying"])

# ══ TAB 1 · TIMING ═══════════════════════════════════════════════════════════
with tab1:
    st.subheader("Tweet volume around landfall")
    vol = f.set_index("ts_et").resample("1h").size().rename("tweets").reset_index()
    fig = px.area(vol, x="ts_et", y="tweets", color_discrete_sequence=[ACCENT])
    fig.add_vline(x=LANDFALL.timestamp() * 1000, line_dash="dash", line_color="black",
                  annotation_text="Landfall", annotation_position="top")
    fig.update_layout(height=380, margin=dict(t=30, b=10), xaxis_title=None, yaxis_title="tweets / hour")
    st.plotly_chart(fig, use_container_width=True, theme=None)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Volume by hours from landfall**")
        b = f.copy()
        b["hb"] = b["hours_from_landfall"].round()
        curve = b.groupby("hb").size().reset_index(name="tweets")
        curve = curve[(curve["hb"] >= -120) & (curve["hb"] <= 168)]
        fig2 = px.bar(curve, x="hb", y="tweets", color_discrete_sequence=["#2a9d8f"])
        fig2.add_vline(x=0, line_dash="dash", line_color="black")
        fig2.update_layout(height=320, margin=dict(t=10, b=10),
                           xaxis_title="hours from landfall (0 = landfall)", yaxis_title="tweets")
        st.plotly_chart(fig2, use_container_width=True, theme=None)
    with c2:
        st.markdown("**Activity by storm phase**")
        ph = f.groupby("phase").size().reset_index(name="tweets").sort_values("phase")
        fig3 = px.bar(ph, x="tweets", y="phase", orientation="h",
                      color="tweets", color_continuous_scale="Oranges")
        fig3.update_layout(height=320, margin=dict(t=10, b=10), yaxis_title=None,
                           coloraxis_showscale=False)
        st.plotly_chart(fig3, use_container_width=True, theme=None)

    st.markdown("**Hourly rhythm** — when in the day do orgs post most?")
    hod = f.copy()
    hod["hour"] = hod["ts_et"].dt.hour
    hh = hod.groupby("hour").size().reset_index(name="tweets")
    fig4 = px.bar(hh, x="hour", y="tweets", color_discrete_sequence=["#8367c7"])
    fig4.update_layout(height=260, margin=dict(t=10, b=10), xaxis_title="hour of day (ET)")
    st.plotly_chart(fig4, use_container_width=True, theme=None)

# ══ TAB 2 · SHELTER & EVACUATION ═════════════════════════════════════════════
with tab2:
    st.subheader("Shelter & evacuation messaging vs. total volume")
    g = f.set_index("ts_et")
    tot = g.resample("3h").size().rename("all tweets")
    se = g["shelter_or_evac"].resample("3h").sum().rename("shelter / evacuation")
    comb = pd.concat([tot, se], axis=1).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=comb["ts_et"], y=comb["all tweets"], name="all org tweets",
                             line=dict(color="#c9c9c9"), fill="tozeroy"))
    fig.add_trace(go.Scatter(x=comb["ts_et"], y=comb["shelter / evacuation"],
                             name="shelter / evacuation", line=dict(color=ACCENT, width=3)))
    fig.add_vline(x=LANDFALL.timestamp() * 1000, line_dash="dash", line_color="black",
                  annotation_text="Landfall")
    fig.update_layout(height=380, margin=dict(t=30, b=10), yaxis_title="tweets / 3h",
                      legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True, theme=None)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Evacuation vs. shelter over time** (share of tweets)")
        s2 = f.set_index("ts_et")
        ev = s2["evacuation"].resample("6h").mean().rename("evacuation")
        sh = s2["shelter"].resample("6h").mean().rename("shelter")
        d2 = (pd.concat([ev, sh], axis=1) * 100).reset_index()
        fig2 = px.line(d2, x="ts_et", y=["evacuation", "shelter"],
                       color_discrete_map={"evacuation": "#e4572e", "shelter": "#f6ae2d"})
        fig2.add_vline(x=LANDFALL.timestamp() * 1000, line_dash="dash", line_color="black")
        fig2.update_layout(height=320, margin=dict(t=10, b=10), yaxis_title="% of tweets",
                           xaxis_title=None, legend=dict(orientation="h", y=1.15, title=None))
        st.plotly_chart(fig2, use_container_width=True, theme=None)
        st.caption("Evacuation messaging tends to lead landfall; shelter messaging peaks around/after it.")
    with c2:
        st.markdown("**Who drives shelter/evac messaging?** (by org taxonomy)")
        by = (f.groupby("taxonomy_category")["shelter_or_evac"].sum()
              .sort_values(ascending=True).tail(10).reset_index())
        fig3 = px.bar(by, x="shelter_or_evac", y="taxonomy_category", orientation="h",
                      color_discrete_sequence=[ACCENT])
        fig3.update_layout(height=320, margin=dict(t=10, b=10), yaxis_title=None,
                           xaxis_title="shelter/evac tweets")
        st.plotly_chart(fig3, use_container_width=True, theme=None)

    st.markdown("**Timing insight**")
    ev_peak = f[f["evacuation"]]["hours_from_landfall"].median()
    sh_peak = f[f["shelter"]]["hours_from_landfall"].median()
    i1, i2, i3 = st.columns(3)
    i1.metric("Median evacuation tweet", f"{ev_peak:+.0f}h", "vs landfall")
    i2.metric("Median shelter tweet", f"{sh_peak:+.0f}h", "vs landfall")
    i3.metric("Shelter/evac share", f"{100*f['shelter_or_evac'].mean():.1f}%")

# ══ TAB 3 · REGIONAL ═════════════════════════════════════════════════════════
with tab3:
    st.subheader("Communication by state (org identity–based)")
    reg = f[f["state"] != "National/Other"]

    # ── US choropleth map ────────────────────────────────────────────────────
    mcol1, mcol2 = st.columns([3, 1])
    with mcol2:
        map_metric = st.radio("Color states by",
                              ["Tweet volume", "Shelter/evac tweets"])
    if map_metric == "Tweet volume":
        mdata = reg.groupby("state").size().reset_index(name="value")
        cscale, ctitle = "Blues", "org tweets"
    else:
        mdata = reg.groupby("state")["shelter_or_evac"].sum().reset_index(name="value")
        cscale, ctitle = "OrRd", "shelter/evac tweets"

    name_map = {"FL": "Florida", "GA": "Georgia", "NC": "North Carolina",
                "SC": "South Carolina", "TN": "Tennessee", "VA": "Virginia"}
    mdata["name"] = mdata["state"].map(name_map)
    with mcol1:
        fmap = px.choropleth(
            mdata, locations="state", locationmode="USA-states", scope="usa",
            color="value", color_continuous_scale=cscale,
            hover_name="name", hover_data={"state": False, "value": ":,"},
            labels={"value": ctitle})
        fmap.update_layout(height=380, margin=dict(t=6, b=6, l=6, r=6),
                           geo=dict(bgcolor="rgba(0,0,0,0)", lakecolor="#e9f0f8"),
                           coloraxis_colorbar=dict(title=ctitle, thickness=12))
        st.plotly_chart(fmap, use_container_width=True, theme=None)
    st.caption("States are inferred from each organization's identity (handle, name, taxonomy). "
               "Only Helene-corridor states are colored; national/unassigned orgs are excluded.")

    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown("**Tweet volume by state**")
        sv = reg.groupby("state").size().reset_index(name="tweets").sort_values("tweets")
        fig = px.bar(sv, x="tweets", y="state", orientation="h", color="tweets",
                     color_continuous_scale="Teal")
        fig.update_layout(height=340, margin=dict(t=10, b=10), coloraxis_showscale=False, yaxis_title=None)
        st.plotly_chart(fig, use_container_width=True, theme=None)
    with c2:
        st.markdown("**Shelter/evac share by state**")
        se_state = reg.groupby("state")["shelter_or_evac"].mean().mul(100).reset_index().sort_values("shelter_or_evac")
        fig2 = px.bar(se_state, x="shelter_or_evac", y="state", orientation="h",
                      color_discrete_sequence=[ACCENT])
        fig2.update_layout(height=340, margin=dict(t=10, b=10), yaxis_title=None,
                           xaxis_title="% shelter/evac")
        st.plotly_chart(fig2, use_container_width=True, theme=None)

    st.markdown("**Per-state volume around landfall**")
    reg2 = reg.copy()
    reg2["hb"] = (reg2["hours_from_landfall"] / 6).round() * 6
    curve = reg2[(reg2["hb"] >= -96) & (reg2["hb"] <= 168)].groupby(["hb", "state"]).size().reset_index(name="tweets")
    fig3 = px.line(curve, x="hb", y="tweets", color="state")
    fig3.add_vline(x=0, line_dash="dash", line_color="black", annotation_text="Landfall")
    fig3.update_layout(height=360, margin=dict(t=10, b=10),
                       xaxis_title="hours from landfall", yaxis_title="tweets / 6h")
    st.plotly_chart(fig3, use_container_width=True, theme=None)

# ══ TAB 4 · CONTENT ══════════════════════════════════════════════════════════
with tab4:
    st.subheader("What are organizations talking about?")
    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown("**Overall theme prevalence**")
        prev = pd.DataFrame({"theme": THEMES, "tweets": [int(f[t].sum()) for t in THEMES]}).sort_values("tweets")
        fig = px.bar(prev, x="tweets", y="theme", orientation="h",
                     color="theme", color_discrete_map=THEME_COLORS)
        fig.update_layout(height=360, margin=dict(t=10, b=10), showlegend=False, yaxis_title=None)
        st.plotly_chart(fig, use_container_width=True, theme=None)
    with c2:
        st.markdown("**Theme mix by storm phase** (% of phase's tweets)")
        rows = []
        for ph_name, grp in f.groupby("phase"):
            for t in THEMES:
                rows.append({"phase": ph_name, "theme": t, "pct": 100 * grp[t].mean()})
        pm = pd.DataFrame(rows)
        fig2 = px.bar(pm, x="phase", y="pct", color="theme", color_discrete_map=THEME_COLORS)
        fig2.update_layout(height=360, margin=dict(t=10, b=10), xaxis_title=None,
                           yaxis_title="% of tweets", legend=dict(title=None), xaxis_tickangle=-25)
        st.plotly_chart(fig2, use_container_width=True, theme=None)

    st.markdown("**Most active organizations**")
    top = (f.groupby(["username", "full_name", "taxonomy_category"])
           .agg(tweets=("id", "size"),
                shelter_evac=("shelter_or_evac", "sum"),
                impressions=("impression_count", "sum")).reset_index()
           .sort_values("tweets", ascending=False).head(15))
    st.dataframe(top, use_container_width=True, hide_index=True)

    st.markdown("**Read the tweets** — filter by theme")
    theme_pick = st.selectbox("Theme", ["shelter_or_evac"] + THEMES)
    sample = f[f[theme_pick]][["ts_et", "username", "full_name", "state", "text",
                               "retweet_count", "like_count"]].sort_values("retweet_count", ascending=False).head(50)
    st.dataframe(sample, use_container_width=True, hide_index=True)

# ══ TAB · HOW OFTEN ══════════════════════════════════════════════════════════
with tabf:
    st.subheader("How often do organizations tweet?")
    per_org = f.groupby("author_id").size()
    n_top = max(1, int(len(per_org) * 0.01))
    top1_share = per_org.sort_values(ascending=False).head(n_top).sum() / per_org.sum() * 100
    c1, c2, c3 = st.columns(3)
    c1.metric("Median tweets / org", f"{per_org.median():.0f}")
    c2.metric("Tweeted only once", f"{(per_org == 1).mean()*100:.0f}%")
    c3.metric("Top 1% of orgs → share of all tweets", f"{top1_share:.0f}%")

    cc1, cc2 = st.columns(2)
    with cc1:
        st.markdown("**Posting-frequency distribution** — most post once, a few are prolific")
        bins = [0, 1, 2, 5, 10, 25, 50, 100, 10**9]
        labels = ["1", "2", "3-5", "6-10", "11-25", "26-50", "51-100", "100+"]
        dist = pd.cut(per_org, bins=bins, labels=labels).value_counts().reindex(labels).reset_index()
        dist.columns = ["tweets_per_org", "orgs"]
        fig = px.bar(dist, x="tweets_per_org", y="orgs", color_discrete_sequence=["#8367c7"])
        fig.update_layout(height=320, margin=dict(t=10, b=10),
                          xaxis_title="tweets per org (bucket)", yaxis_title="number of orgs")
        st.plotly_chart(fig, use_container_width=True, theme=None)
    with cc2:
        st.markdown("**Who are the power-communicators?** — avg tweets/org by type")
        by = f.groupby("taxonomy_category").agg(tweets=("id", "size"),
                                                orgs=("author_id", "nunique")).reset_index()
        by["per_org"] = by["tweets"] / by["orgs"]
        by = by.sort_values("per_org").tail(10)
        fig2 = px.bar(by, x="per_org", y="taxonomy_category", orientation="h",
                      color="per_org", color_continuous_scale="Purples")
        fig2.update_layout(height=320, margin=dict(t=10, b=10), yaxis_title=None,
                           xaxis_title="avg tweets per org", coloraxis_showscale=False)
        st.plotly_chart(fig2, use_container_width=True, theme=None)

    st.markdown("**Organizational participation over time**")
    daily = (f.set_index("ts_et").resample("D")
             .agg(tweets=("id", "size"), active_orgs=("author_id", "nunique")))
    daily["rate"] = daily["tweets"] / daily["active_orgs"].replace(0, pd.NA)
    daily = daily.reset_index()
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("Active organizations per day")
        fig3 = px.area(daily, x="ts_et", y="active_orgs", color_discrete_sequence=["#2a9d8f"])
        fig3.add_vline(x=LANDFALL.timestamp() * 1000, line_dash="dash", line_color="black",
                       annotation_text="Landfall")
        fig3.update_layout(height=300, margin=dict(t=10, b=10), xaxis_title=None,
                           yaxis_title="distinct orgs tweeting")
        st.plotly_chart(fig3, use_container_width=True, theme=None)
    with g2:
        st.markdown("Posting rate — tweets per active org per day")
        fig4 = px.line(daily, x="ts_et", y="rate", markers=True, color_discrete_sequence=[ACCENT])
        fig4.add_vline(x=LANDFALL.timestamp() * 1000, line_dash="dash", line_color="black")
        fig4.update_layout(height=300, margin=dict(t=10, b=10), xaxis_title=None,
                           yaxis_title="tweets / active org")
        st.plotly_chart(fig4, use_container_width=True, theme=None)

    st.caption("A small core of organizations (news, emergency management) carries most of the "
               "volume, while participation — the number of orgs tweeting — peaks just after landfall.")

st.markdown("---")
st.caption("Descriptive analysis · organizations classified via multi-stage LLM pipeline · "
           "states inferred from organization identity · themes tagged by keyword matching.")
