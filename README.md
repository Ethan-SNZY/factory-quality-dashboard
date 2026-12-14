# Factory Quality Dashboard - UCI SECOM Dataset

A SQL + Streamlit analytics dashboard I built to study fail rates and sensor data quality on a semicondictor manufacturing line. The dashbaord is designed to answer two questions that a factory-floor analytics team may ask: "Is the quality stable?" and "Can we trust the data?".

Live app (https://factory-quality-dashboard-e2dv9litujbffy55b3tzkn.streamlit.app/)

![Quality_Trend_Dashboard](docs/dashboard.png)

## Data sourcing

The project used UCI SECOM dataset (https://archive.ics.uci.edu/dataset/179/secom). The files held data of 1,567 production runs, 590 anonymized sensor readings per run, and a pass/fail condition with timestamps (Jul 19 to Oct 17, 2008). The data in this case is semiconductor process data, being treated and analyzed as factory production/manufacturing data. The sensors are anonymized, therefore findings show where to investigate, not what caused a failure. 

## Pipeline

SECOM files -> pandas -> SQLite ('runs', 'sensor_readings') -> SQL queries -> Streamlit

- 'runs' : one row per run (run_id, timestamp, pass/fail)
- 'sensor_readings': one row per run per sensor (924,530 rows)

## What the dashboard shows

- Headline metrics: 1,567 runs, 104 failures, 6.6% overall fail rate
- Weekly fail rate and a 3-week pooled rolling rate (Weekly volume accounted for in total fails / total runs)
- A data-quality panel: missing readings by sensor

## Findings

![Data_Quality_Dashboard](docs/data_quality.png)

- Rolling fail rates were pooled across 3 weeks to make up for the noise of volume that differed across line weeks. In total that volume ranges from 13 - 208, the rolling rate solves this data quality issue
- The pooled fail rate started at 14.71%, fell to 3.13% by late September, then rose to about 6% by mid -October. Therefore, the early improvement did not continuously hold. The week of September 29th in particular had 15 fails in 169 runs ~ 8.9%, being the highest fail rate in the latter half of the data set
- 28 of 590 sensors are empty in more than half of runs, 41,951 of 924,530 readings (4.5%) are missing, and sensors drop out in identical-sized blocks which suggests shared causes during the sensor readings (A hypothesis to test)

## Validation

Counts were reconciled between pandas and SQLite. The run totals, pass/fail split, total readings (1,567 x 590), and missing-value totals all match.

## SQL Used

CTEs, window functions (rolling pooled rate, share of total), conditional aggregation, and date bucketing.

## Limitations

The first and last weeks' data are partial in the rolling fail rate calculations. Sensors are anonymized, therefore no causal claims can be extracted. 