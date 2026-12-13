import sqlite3
import pandas as pd
import streamlit as st
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "factory.db"

st.set_page_config(page_title="Factory Quality Dashboard", layout="wide")
st.title("Factory Quality Dashboard")
st.caption("SECOM semiconductor manufacturing data (UCI) : 1567 production runs")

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

c1, c2, c3 = st.columns(3)
c1.metric("Production Runs", f"{totals.loc[0, 'runs']:,}")
c2.metric("Failed Runs", f"{totals.loc[0, 'fails']:,}")
c3.metric("Fail Rate", f"{totals.loc[0, 'fail_pct']}%")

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

with st.expander("View weekly data"):
    st.dataframe(weekly)

weekly["week_start"] = pd.to_datetime(weekly["week_start"])

st.subheader("Fail rate over time")
st.line_chart(weekly.set_index("week_start")[["weekly_fail_rate", "rolling_fail_rate"]])
st.caption("Rolling fail rate is calculated over the current and previous two weeks"
           "Data starts Saturday Jul 19 and ends Friday Oct 17, so first and last weeks are partial.")

st.subheader("Runs per week")
st.bar_chart(weekly.set_index("week_start")[["runs"]])  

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

total_readings = int(missing["readings"].sum())
total_missing = int(missing["missing"].sum())
mostly_empty = int((missing["pct_missing"] > 50).sum())

st.subheader("Data quality: missing sensor readings")

d1, d2, d3 = st.columns(3)
with d1.container(border=True):
    st.metric("Sensors over 50% missing", f"{mostly_empty} of {len(missing)}")
with d2.container(border=True):
    st.metric("Missing readings", f"{total_missing:,}")
with d3.container(border=True):
    st.metric("Share of all readings", f"{100 * total_missing / total_readings:.1f}%")

st.caption("Top 10 sensors by missing readings")
st.dataframe(missing.head(10), hide_index=True)