import sqlite3
import pandas as pd
import streamlit as st
from pathlib import Path
import altair as alt

DB_PATH = Path(__file__).parent / "data" / "factory.db"

st.set_page_config(page_title="Factory Quality Dashboard", layout="wide")

# Data Queries
@st.cache_data
def run_query(sql):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(sql, conn)
    conn.close()
    return df

totals = run_query("""select count(*) as runs, sum(is_fail) as fails,  \
round(100.0 * avg(is_fail),1) as fail_pct  \
from runs
""")

 #Weekly fail rates / rolling rate visualizations
weekly = run_query("""
with weekly as(
    select date(ts, 'weekday 0', '-6 days') AS week_start,
    count (*) as runs,
    sum(is_fail) as fails
from runs
group by week_start
)

select week_start, runs, fails, round( 1.0  * fails / runs, 4) as weekly_fail_rate,
    round( 1.0 * sum(fails) over (order by week_start rows between 2 preceding and current row)
    / sum(runs) over (order by week_start rows between 2 preceding and current row), 4 ) as rolling_fail_rate
from weekly
order by week_start
""")


weekly["week_start"] = pd.to_datetime(weekly["week_start"])
low_row = weekly.loc[weekly["rolling_fail_rate"].idxmin()]

#Missing Data from Sensors
missing = run_query("""
with sensor_missing as (
    select sensor_id,
    count (*) as readings,
    sum(case when value is null then 1 else 0 end) as missing,
    round(100.0 * sum(case when value is null then 1 else 0 end) / count (*), 1) as pct_missing
from sensor_readings
group by sensor_id
)
select sensor_id, readings, missing, pct_missing,
    round(100.0 * missing / sum(missing) over (), 1) as pct_of_all_missing
from sensor_missing
order by missing desc, sensor_id
""")

# Derive values

overall = totals.loc[0, "fail_pct"]
overall_rate = totals.loc[0, "fails"] / totals.loc[0, "runs"]
latest = weekly["rolling_fail_rate"].iloc[-1] * 100
low_row = weekly.loc[weekly["rolling_fail_rate"].idxmin()]
total_readings = int(missing["readings"].sum())
total_missing = int(missing["missing"].sum())

# Design Dashboard Layout

st.title("Factory Quality Dashboard")
st.caption("SECOM semiconductor manufacturing data (UCI) : 1,567 production runs")

c1, c2, c3, c4 = st.columns(4)
with c1.container(border=True):
    st.metric("Production runs", f"{totals.loc[0, 'runs']:,}")
with c2.container(border=True):
    st.metric("Failed runs", f"{totals.loc[0, 'fails']:,}")
with c3.container(border=True):
    st.metric("Overall fail rate", f"{overall}%")
with c4.container(border=True):
    st.metric("Latest 3-week rate", f"{latest:.1f}%",
              delta=f"{latest - overall:+.1f} pts vs overall", delta_color="inverse")


st.info(
    f"**Takeaway:** the pooled fail rate bottomed near {low_row['rolling_fail_rate'] * 100:.1f}% "
    f"(3-week window ending the week of {low_row['week_start']:%b %d}) and has since risen to {latest:.1f}%. "
    "The early improvement only partly held, and low weekly volume means small swings can be noise."
)

tab1, tab2, tab3 = st.tabs(["Quality trend", "Data quality", "About the data"])

with tab1:
    st.subheader("Fail rate over time")
    base = alt.Chart(weekly).encode(x=alt.X("week_start:T", title="Week starting"))
    dots = base.mark_circle(opacity=0.35, size=60).encode(
        y=alt.Y("weekly_fail_rate:Q", title="Fail rate", axis=alt.Axis(format="%")),
        tooltip=[alt.Tooltip("week_start:T", title="Week of"), "runs:Q", "fails:Q",
                 alt.Tooltip("weekly_fail_rate:Q", title="Weekly rate", format=".1%")],

    )
    line = base.mark_line(strokeWidth=3).encode(
        y=alt.Y("rolling_fail_rate:Q", title="Fail rate"),
        tooltip=[alt.Tooltip("week_start:T", title="Week of"),
                 alt.Tooltip("rolling_fail_rate:Q", title="3-week pooled rate", format=".1%")],
    )
    avg_line = alt.Chart(pd.DataFrame({"y": [overall_rate]})).mark_rule(strokeDash=[4, 4]).encode(
        y=alt.Y("y:Q", title="Fail rate"))
    st.altair_chart((dots + line + avg_line).properties(height=320), use_container_width=True)
    st.caption(
        "Faint dots are weekly rates, the bold line is the 3-week pooled rate, and the dashed line is the overall rate. "
        "Data starts Saturday Jul 19 and ends Friday Oct 17, therefore first and last weeks are partial (first two rolling values pool fewer than three weeks)."
    )

    st.subheader("Runs per week (how much data is behind each point)")
    st.bar_chart(weekly.set_index("week_start")["runs"])

    with st.expander("View weekly data"):
        st.dataframe(weekly, hide_index=True)
# Next!

with tab2:
    st.subheader("Missing sensor readings")
    threshold = st.slider("Flag sensors missing more than (%)", 0, 100, 50, step=5)
    flagged = missing[missing["pct_missing"] > threshold]

    d1, d2, d3 = st.columns(3)
    with d1.container(border=True):
        st.metric(f"Sensors over {threshold}% empty", f"{len(flagged)} of {len(missing)}")
    with d2.container(border=True):
        st.metric("Missing readings", f"{total_missing:,}")
    with d3.container(border=True):
        st.metric("Share of all readings", f"{100 * total_missing / total_readings:.1f}%")

    st.caption("Top 10 flagged sensors by missing readings")
    st.dataframe(
        flagged.head(10),
        hide_index=True,
        column_order=["sensor_id", "missing", "pct_missing"],
        column_config={
            "sensor_id": "Sensor",
            "missing": "Missing readings",
            "pct_missing": st.column_config.ProgressColumn(
                "% missing", min_value=0, max_value=100, format="%.1f"),
        },
    ) 

with tab3:
    st.markdown("""
    **Data source:** [UCI Machine Learning Repository](https://archive.ics.uci.edu/ml/datasets/SECOM)

    **Description:** The UCI SECOM dataset contains 1,567 production runs from a semiconductor line (Jul 19 to Oct 17, 2008). Each run has 590 sensor readings and a binary pass/fail result.

    **Fail rate:** Failed runs divided by total runs. 
    
    **Pooled rolling rate:** total fails divided by total runs over the current and previous two weeks.

""")

    