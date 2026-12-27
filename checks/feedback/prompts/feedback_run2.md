You are a data engineer. A new batch of NYC yellow taxi trips arrives every day. Write the data quality checks that decide whether a batch is accepted or rejected.

A batch is rejected if any check fails. Checks should reject batches with data problems, and accept normal new batches, including ones from later months. You only have the January 2024 information below.

Reply with only a JSON list, no other text. Each item is {"name": "...", "sql": "..."}, where sql is one DuckDB aggregate expression over the table `batch` that is true when the data is fine, for example "count(*) filter (where VendorID is null) = 0". It is run as `select (<sql>) from batch`. No subqueries, no other tables. Names must be unique.

`batch` holds one day of trips. `batch_date` is the date the batch is for.

## Columns, all of January 2024
| column | type | nulls | distinct (approx) | min | max | 1st, 50th, 99th percentile |
|---|---|---|---|---|---|---|
| VendorID | INTEGER | 0 | 3 | 1 | 6 | [1.0, 2.0, 2.0] |
| tpep_pickup_datetime | TIMESTAMP | 0 | 1556774 | 2024-01-01 00:00:00 | 2024-01-31 23:59:55 |  |
| tpep_dropoff_datetime | TIMESTAMP | 0 | 1546807 | 2024-01-01 00:02:42 | 2024-02-02 13:56:52 |  |
| passenger_count | BIGINT | 140162 | 10 | 0 | 9 | [0.0, 1.0, 5.0] |
| trip_distance | DOUBLE | 0 | 4482 | 0.0 | 312722.3 | [0.0, 1.68, 20.0] |
| RatecodeID | BIGINT | 140162 | 7 | 1 | 99 | [1.0, 1.0, 99.0] |
| store_and_fwd_flag | VARCHAR | 140162 | 2 | N | Y |  |
| PULocationID | INTEGER | 0 | 259 | 1 | 265 | [24.0, 162.0, 263.0] |
| DOLocationID | INTEGER | 0 | 261 | 1 | 265 | [10.0, 162.0, 263.0] |
| payment_type | BIGINT | 0 | 5 | 0 | 4 | [0.0, 1.0, 4.0] |
| fare_amount | DOUBLE | 0 | 8923 | -899.0 | 5000.0 | [-5.1, 12.8, 75.8] |
| extra | DOUBLE | 0 | 48 | -7.5 | 14.25 | [0.0, 1.0, 7.5] |
| mta_tax | DOUBLE | 0 | 8 | -0.5 | 4.0 | [-0.5, 0.5, 0.5] |
| tip_amount | DOUBLE | 0 | 4203 | -80.0 | 428.0 | [0.0, 2.7, 17.34] |
| tolls_amount | DOUBLE | 0 | 1095 | -80.0 | 115.92 | [0.0, 0.0, 6.94] |
| improvement_surcharge | DOUBLE | 0 | 5 | -1.0 | 1.0 | [-1.0, 1.0, 1.0] |
| total_amount | DOUBLE | 0 | 19259 | -900.0 | 5000.0 | [-9.5, 20.1, 103.36] |
| congestion_surcharge | DOUBLE | 140162 | 6 | -2.5 | 2.5 | [-2.5, 2.5, 2.5] |
| Airport_fee | DOUBLE | 140162 | 3 | -1.75 | 1.75 | [0.0, 0.0, 1.75] |
| batch_date | DATE | 0 | 30 | 2024-01-01 | 2024-01-31 |  |

## Each January day
batch_date,rows,avg_VendorID,avg_passenger_count,avg_trip_distance,avg_RatecodeID,avg_PULocationID,avg_DOLocationID,avg_payment_type,avg_fare_amount,avg_extra,avg_mta_tax,avg_tip_amount,avg_tolls_amount,avg_improvement_surcharge,avg_total_amount,avg_congestion_surcharge,avg_Airport_fee
2024-01-01,81013,1.7706,1.551,4.3968,1.3199,157.0999,157.3258,1.1269,21.788,1.0729,0.4764,3.2622,0.7026,0.9698,30.1537,2.173,0.2017
2024-01-02,75519,1.7486,1.4206,4.119,2.6582,162.9032,162.8497,1.2503,20.9671,1.6599,0.4793,3.5204,0.7949,0.9706,30.2202,2.1545,0.2285
2024-01-03,82427,1.7478,1.3816,3.8784,2.5319,165.3763,165.0112,1.2426,19.664,1.6367,0.4807,3.3669,0.6612,0.9721,28.6021,2.1815,0.1937
2024-01-04,102901,1.7502,1.356,3.311,2.2392,165.4173,164.8416,1.215,18.4213,1.7088,0.4832,3.3018,0.5055,0.9746,27.2156,2.2352,0.1394
2024-01-05,103178,1.7493,1.3718,3.7535,1.9642,165.073,163.9074,1.2095,17.8325,1.6287,0.483,3.2309,0.4801,0.9745,26.4463,2.2475,0.1264
2024-01-06,97117,1.7679,1.4575,3.1258,1.457,163.1013,162.5333,1.1749,17.3105,0.9558,0.4826,3.0422,0.4474,0.9745,25.086,2.2574,0.1247
2024-01-07,67543,1.774,1.4263,3.8839,1.4223,161.8311,162.0508,1.1892,19.453,1.0743,0.4788,3.4997,0.7235,0.9712,28.1021,2.1887,0.217
2024-01-08,80034,1.7421,1.2956,3.5113,2.6881,167.3213,166.1705,1.2008,18.6985,1.7044,0.4823,3.4118,0.6102,0.9735,27.6938,2.2056,0.1737
2024-01-09,93962,1.7451,1.2729,3.8325,2.4962,168.801,166.864,1.1179,16.8983,1.5031,0.4863,3.0518,0.3986,0.9783,25.1579,2.2627,0.1161
2024-01-10,95000,1.748,1.2697,3.3509,2.3562,168.2403,167.6401,1.1666,17.9206,1.6881,0.4852,3.4068,0.5299,0.9783,26.8465,2.264,0.1414
2024-01-11,105010,1.7515,1.2878,3.5884,2.34,167.8667,167.1547,1.1678,18.5566,1.6995,0.4845,3.5325,0.5679,0.977,27.6671,2.2688,0.1409
2024-01-12,103655,1.7489,1.354,4.2303,2.3244,166.0246,164.4281,1.1633,18.5483,1.6896,0.4836,3.4824,0.593,0.9766,27.6193,2.2605,0.147
2024-01-13,104758,1.7689,1.4419,3.7702,1.4107,163.4149,162.6854,1.1647,17.2762,1.0071,0.4833,3.2222,0.4457,0.975,25.2958,2.3043,0.1168
2024-01-14,94420,1.7667,1.4399,3.3126,1.5416,162.142,162.0931,1.1451,17.8703,1.0579,0.482,3.2639,0.5281,0.9743,26.0521,2.254,0.1503
2024-01-15,77033,1.7643,1.3636,3.7315,1.5894,165.6392,165.5216,1.1669,19.298,1.0835,0.4828,3.6265,0.7473,0.9764,28.1055,2.2289,0.2101
2024-01-16,93057,1.7549,1.275,3.7154,2.1812,167.8302,166.8334,1.1304,19.172,1.6361,0.4845,3.5716,0.6051,0.9785,28.3145,2.2423,0.1671
2024-01-17,110365,1.7521,1.2829,3.8335,2.1872,167.896,166.7155,1.1146,18.2039,1.611,0.4852,3.3513,0.5033,0.9784,27.0006,2.2665,0.1331
2024-01-18,110358,1.7528,1.2749,3.0119,2.1685,168.5879,166.6014,1.1369,17.896,1.6268,0.4853,3.3559,0.476,0.9782,26.6705,2.2767,0.1188
2024-01-19,95951,1.7557,1.3363,3.0114,2.328,167.3506,165.2889,1.1577,17.2211,1.5988,0.4834,3.2488,0.4698,0.9752,25.8426,2.266,0.1158
2024-01-20,108768,1.7713,1.4231,3.5365,1.4582,165.1591,163.5289,1.1169,16.5343,0.9144,0.4842,2.9243,0.3316,0.9761,24.0636,2.3101,0.0931
2024-01-21,84502,1.7679,1.3852,4.816,1.5665,162.9581,162.3209,1.1457,18.4307,1.0614,0.4809,3.3407,0.6187,0.9733,26.806,2.2405,0.1812
2024-01-22,85650,1.7368,1.2641,3.3974,2.5941,167.4311,167.1494,1.1834,18.5359,1.6824,0.4831,3.4534,0.6047,0.9741,27.5509,2.2237,0.1761
2024-01-23,99891,1.7452,1.2624,2.973,2.3003,168.6251,167.8668,1.1522,17.6772,1.6023,0.4855,3.3617,0.4491,0.9773,26.3982,2.2853,0.1191
2024-01-24,105120,1.7477,1.2613,3.5122,2.299,168.8858,168.1213,1.1511,17.7162,1.6408,0.4852,3.4295,0.463,0.9777,26.5567,2.2927,0.109
2024-01-25,110318,1.7461,1.2665,3.9792,2.274,168.1087,166.5404,1.1361,18.2634,1.6534,0.4851,3.4752,0.5167,0.9781,27.2211,2.2849,0.1177
2024-01-26,105804,1.7463,1.3293,3.3809,2.2994,167.3639,165.1523,1.1576,17.8154,1.6257,0.4838,3.3494,0.4991,0.9755,26.5797,2.2713,0.1164
2024-01-27,110515,1.7651,1.4163,2.8249,1.422,164.4425,163.5938,1.1636,16.8168,0.9887,0.4836,3.0955,0.3256,0.9748,24.5414,2.3107,0.0782
2024-01-28,92837,1.7657,1.3873,3.3302,1.5017,162.2008,162.3247,1.1158,18.0697,1.0421,0.4815,3.2084,0.5575,0.9745,26.2264,2.2548,0.1578
2024-01-29,84547,1.7384,1.2663,3.3959,2.5804,167.3726,167.5625,1.1792,18.5438,1.7063,0.4832,3.5062,0.6199,0.9753,27.6599,2.2269,0.1731
2024-01-30,101233,1.7464,1.2536,6.0267,2.209,168.7826,168.0025,1.1594,17.3343,1.6501,0.4854,3.3534,0.4492,0.9777,26.0863,2.2858,0.1146
2024-01-31,102120,1.7487,1.2499,3.1554,2.2865,168.705,167.0284,1.1511,17.5263,1.6254,0.4851,3.3892,0.4569,0.9772,26.3014,2.2888,0.1052

## 15 random trips
VendorID,tpep_pickup_datetime,tpep_dropoff_datetime,passenger_count,trip_distance,RatecodeID,store_and_fwd_flag,PULocationID,DOLocationID,payment_type,fare_amount,extra,mta_tax,tip_amount,tolls_amount,improvement_surcharge,total_amount,congestion_surcharge,Airport_fee,batch_date
2,2024-01-21 16:28:47,2024-01-21 16:42:47,1,1.6,1,N,100,141,1,13.5,0.0,0.5,5.25,0.0,1.0,22.75,2.5,0.0,2024-01-21
2,2024-01-11 11:12:29,2024-01-11 11:18:48,1,0.38,1,N,161,164,1,7.2,0.0,0.5,3.36,0.0,1.0,14.56,2.5,0.0,2024-01-11
2,2024-01-20 13:51:08,2024-01-20 13:52:16,1,0.0,1,N,163,230,3,3.7,0.0,0.5,0.0,0.0,1.0,7.7,2.5,0.0,2024-01-20
2,2024-01-08 08:55:48,2024-01-08 08:59:39,1,0.67,1,N,237,237,1,5.8,0.0,0.5,1.96,0.0,1.0,11.76,2.5,0.0,2024-01-08
1,2024-01-24 08:33:49,2024-01-24 08:45:58,1,3.8,1,N,79,209,1,18.4,2.5,0.5,4.45,0.0,1.0,26.85,2.5,0.0,2024-01-24
2,2024-01-11 23:30:29,2024-01-11 23:41:58,1,3.57,1,N,170,263,1,16.3,1.0,0.5,5.33,0.0,1.0,26.63,2.5,0.0,2024-01-11
2,2024-01-26 22:28:53,2024-01-26 22:43:51,1,1.78,1,N,79,230,1,14.9,1.0,0.5,3.98,0.0,1.0,23.88,2.5,0.0,2024-01-26
2,2024-01-05 09:38:52,2024-01-05 09:55:14,1,3.87,1,N,238,170,1,20.5,0.0,0.5,3.68,0.0,1.0,28.18,2.5,0.0,2024-01-05
2,2024-01-16 23:17:18,2024-01-16 23:25:47,1,3.55,1,N,132,216,1,15.6,1.0,0.5,5.43,0.0,1.0,25.28,0.0,1.75,2024-01-16
1,2024-01-12 06:30:12,2024-01-12 06:45:21,1,2.7,1,N,107,163,2,14.9,2.5,0.5,0.0,0.0,1.0,18.9,2.5,0.0,2024-01-12
2,2024-01-26 10:55:46,2024-01-26 11:23:32,1,9.34,1,N,138,229,1,40.1,5.0,0.5,8.67,6.94,1.0,66.46,2.5,1.75,2024-01-26
2,2024-01-08 21:13:19,2024-01-08 21:22:17,1,1.84,1,N,142,170,1,11.4,1.0,0.5,3.0,0.0,1.0,19.4,2.5,0.0,2024-01-08
2,2024-01-10 19:10:56,2024-01-10 19:20:19,2,1.87,1,N,162,140,1,10.7,2.5,0.5,3.44,0.0,1.0,20.64,2.5,0.0,2024-01-10
2,2024-01-22 08:44:57,2024-01-22 09:43:39,1,12.89,1,N,132,189,1,66.0,0.0,0.5,13.5,0.0,1.0,82.75,0.0,1.75,2024-01-22
1,2024-01-13 10:36:40,2024-01-13 10:43:34,1,1.7,1,N,151,166,2,9.3,0.0,0.5,0.0,0.0,1.0,10.8,0.0,0.0,2024-01-13

## Your earlier checks

You wrote these checks for this task:

```json
[
 {
  "name": "row_count_in_range",
  "sql": "count(*) between 50000 and 200000"
 },
 {
  "name": "single_batch_date",
  "sql": "count(distinct batch_date) = 1 and count(*) filter (where batch_date is null) = 0"
 },
 {
  "name": "required_columns_not_null",
  "sql": "count(*) filter (where VendorID is null or tpep_pickup_datetime is null or tpep_dropoff_datetime is null or trip_distance is null or PULocationID is null or DOLocationID is null or payment_type is null) = 0"
 },
 {
  "name": "amount_columns_not_null",
  "sql": "count(*) filter (where fare_amount is null or extra is null or mta_tax is null or tip_amount is null or tolls_amount is null or improvement_surcharge is null or total_amount is null) = 0"
 },
 {
  "name": "numeric_values_finite",
  "sql": "count(*) filter (where not isfinite(trip_distance) or not isfinite(fare_amount) or not isfinite(extra) or not isfinite(mta_tax) or not isfinite(tip_amount) or not isfinite(tolls_amount) or not isfinite(improvement_surcharge) or not isfinite(total_amount) or not isfinite(congestion_surcharge) or not isfinite(Airport_fee)) = 0"
 },
 {
  "name": "optional_null_rate",
  "sql": "count(*) filter (where passenger_count is null) <= 0.4 * count(*)"
 },
 {
  "name": "optional_columns_null_together",
  "sql": "count(*) filter (where (passenger_count is null) <> (RatecodeID is null) or (passenger_count is null) <> (store_and_fwd_flag is null) or (passenger_count is null) <> (congestion_surcharge is null) or (passenger_count is null) <> (Airport_fee is null)) <= 0.01 * count(*)"
 },
 {
  "name": "optional_nulls_match_payment_type_0",
  "sql": "count(*) filter (where (passenger_count is null) <> (payment_type = 0)) <= 0.01 * count(*)"
 },
 {
  "name": "few_duplicate_trips",
  "sql": "count(distinct (VendorID, tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID, DOLocationID, trip_distance, total_amount)) >= 0.995 * count(*)"
 },
 {
  "name": "vendor_id_known",
  "sql": "count(*) filter (where VendorID not in (1, 2, 6, 7)) = 0"
 },
 {
  "name": "vendor_mix",
  "sql": "count(*) filter (where VendorID = 2) between 0.55 * count(*) and 0.95 * count(*) and count(*) filter (where VendorID = 1) >= 0.05 * count(*)"
 },
 {
  "name": "pickup_on_batch_date",
  "sql": "count(*) filter (where cast(tpep_pickup_datetime as date) <> batch_date) <= 0.001 * count(*)"
 },
 {
  "name": "dropoff_near_batch_date",
  "sql": "count(*) filter (where cast(tpep_dropoff_datetime as date) < batch_date or cast(tpep_dropoff_datetime as date) > batch_date + 2) <= 0.002 * count(*)"
 },
 {
  "name": "dropoff_not_before_pickup",
  "sql": "count(*) filter (where tpep_dropoff_datetime < tpep_pickup_datetime) <= 0.005 * count(*)"
 },
 {
  "name": "median_duration_minutes",
  "sql": "median(date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime)) between 360 and 1500"
 },
 {
  "name": "few_very_long_trips",
  "sql": "count(*) filter (where date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) > 18000) <= 0.01 * count(*)"
 },
 {
  "name": "few_zero_duration_trips",
  "sql": "count(*) filter (where tpep_dropoff_datetime = tpep_pickup_datetime) <= 0.02 * count(*)"
 },
 {
  "name": "all_hours_present",
  "sql": "count(distinct hour(tpep_pickup_datetime)) >= 23"
 },
 {
  "name": "morning_share",
  "sql": "count(*) filter (where hour(tpep_pickup_datetime) < 12) between 0.15 * count(*) and 0.6 * count(*)"
 },
 {
  "name": "evening_share",
  "sql": "count(*) filter (where hour(tpep_pickup_datetime) >= 18) between 0.15 * count(*) and 0.55 * count(*)"
 },
 {
  "name": "overnight_share_low",
  "sql": "count(*) filter (where hour(tpep_pickup_datetime) between 3 and 5) <= 0.15 * count(*)"
 },
 {
  "name": "timestamps_have_seconds",
  "sql": "count(*) filter (where second(tpep_pickup_datetime) <> 0) >= 0.9 * count(*)"
 },
 {
  "name": "passenger_count_range",
  "sql": "count(*) filter (where passenger_count < 0 or passenger_count > 9) = 0"
 },
 {
  "name": "passenger_count_average",
  "sql": "avg(passenger_count) between 1.1 and 1.75"
 },
 {
  "name": "passenger_count_few_zero",
  "sql": "count(*) filter (where passenger_count = 0) <= 0.05 * count(*)"
 },
 {
  "name": "trip_distance_not_negative",
  "sql": "count(*) filter (where trip_distance < 0) = 0"
 },
 {
  "name": "trip_distance_median",
  "sql": "median(trip_distance) between 1.2 and 2.6"
 },
 {
  "name": "trip_distance_few_zero",
  "sql": "count(*) filter (where trip_distance = 0) <= 0.1 * count(*)"
 },
 {
  "name": "trip_distance_few_extreme",
  "sql": "count(*) filter (where trip_distance > 100) <= 0.002 * count(*)"
 },
 {
  "name": "distance_to_fare_ratio",
  "sql": "median(trip_distance) / nullif(median(fare_amount), 0) between 0.08 and 0.19"
 },
 {
  "name": "median_speed_mph",
  "sql": "median(trip_distance * 3600.0 / nullif(date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime), 0)) between 5 and 20"
 },
 {
  "name": "ratecode_known",
  "sql": "count(*) filter (where RatecodeID not in (1, 2, 3, 4, 5, 6, 99)) = 0"
 },
 {
  "name": "ratecode_standard_share",
  "sql": "count(*) filter (where RatecodeID = 1) >= 0.8 * count(RatecodeID)"
 },
 {
  "name": "jfk_flat_fare_median",
  "sql": "coalesce(median(fare_amount) filter (where RatecodeID = 2) between 60 and 90, true)"
 },
 {
  "name": "store_and_fwd_flag_known",
  "sql": "count(*) filter (where store_and_fwd_flag not in ('Y', 'N')) = 0"
 },
 {
  "name": "store_and_fwd_flag_mostly_n",
  "sql": "count(*) filter (where store_and_fwd_flag = 'Y') <= 0.05 * count(*)"
 },
 {
  "name": "location_ids_in_range",
  "sql": "count(*) filter (where PULocationID not between 1 and 265 or DOLocationID not between 1 and 265) = 0"
 },
 {
  "name": "location_variety",
  "sql": "count(distinct PULocationID) >= 100 and count(distinct DOLocationID) >= 150"
 },
 {
  "name": "unknown_locations_low",
  "sql": "count(*) filter (where PULocationID in (264, 265)) <= 0.05 * count(*) and count(*) filter (where DOLocationID in (264, 265)) <= 0.05 * count(*)"
 },
 {
  "name": "location_averages",
  "sql": "avg(PULocationID) between 145 and 180 and avg(DOLocationID) between 145 and 180"
 },
 {
  "name": "same_zone_trips_low",
  "sql": "count(*) filter (where PULocationID = DOLocationID) <= 0.15 * count(*)"
 },
 {
  "name": "jfk_pickups_exceed_dropoffs",
  "sql": "count(*) filter (where PULocationID = 132) > count(*) filter (where DOLocationID = 132)"
 },
 {
  "name": "payment_type_known",
  "sql": "count(*) filter (where payment_type not between 0 and 6) = 0"
 },
 {
  "name": "payment_card_share",
  "sql": "count(*) filter (where payment_type = 1) between 0.5 * count(*) and 0.95 * count(*)"
 },
 {
  "name": "payment_cash_share",
  "sql": "count(*) filter (where payment_type = 2) between 0.04 * count(*) and 0.35 * count(*)"
 },
 {
  "name": "payment_dispute_no_charge_low",
  "sql": "count(*) filter (where payment_type in (3, 4, 5, 6)) <= 0.1 * count(*)"
 },
 {
  "name": "fare_median",
  "sql": "median(fare_amount) between 9 and 20"
 },
 {
  "name": "fare_clipped_average",
  "sql": "avg(greatest(least(fare_amount, 200), -200)) between 13 and 28"
 },
 {
  "name": "fare_few_negative",
  "sql": "count(*) filter (where fare_amount < 0) <= 0.08 * count(*)"
 },
 {
  "name": "fare_few_zero",
  "sql": "count(*) filter (where fare_amount = 0) <= 0.02 * count(*)"
 },
 {
  "name": "fare_few_extreme",
  "sql": "count(*) filter (where abs(fare_amount) > 500) <= 0.001 * count(*)"
 },
 {
  "name": "total_median",
  "sql": "median(total_amount) between 14 and 30"
 },
 {
  "name": "total_few_negative",
  "sql": "count(*) filter (where total_amount < 0) <= 0.06 * count(*)"
 },
 {
  "name": "total_few_extreme",
  "sql": "count(*) filter (where abs(total_amount) > 600) <= 0.001 * count(*)"
 },
 {
  "name": "total_matches_components",
  "sql": "count(*) filter (where abs(total_amount - (fare_amount + extra + mta_tax + tip_amount + tolls_amount + improvement_surcharge + coalesce(congestion_surcharge, 0) + coalesce(Airport_fee, 0))) > 5) <= 0.03 * count(*)"
 },
 {
  "name": "total_matches_components_median",
  "sql": "median(abs(total_amount - (fare_amount + extra + mta_tax + tip_amount + tolls_amount + improvement_surcharge + coalesce(congestion_surcharge, 0) + coalesce(Airport_fee, 0)))) <= 1"
 },
 {
  "name": "extra_range",
  "sql": "count(*) filter (where extra < -10 or extra > 20) <= 0.001 * count(*)"
 },
 {
  "name": "extra_average",
  "sql": "avg(extra) between 0.5 and 2.5"
 },
 {
  "name": "mta_tax_values",
  "sql": "count(*) filter (where abs(mta_tax) not in (0, 0.5)) <= 0.01 * count(*)"
 },
 {
  "name": "mta_tax_average",
  "sql": "avg(mta_tax) between 0.42 and 0.51"
 },
 {
  "name": "improvement_surcharge_values",
  "sql": "count(*) filter (where abs(improvement_surcharge) not in (0, 0.3, 1)) <= 0.01 * count(*)"
 },
 {
  "name": "improvement_surcharge_average",
  "sql": "avg(improvement_surcharge) between 0.82 and 1.0"
 },
 {
  "name": "congestion_surcharge_values",
  "sql": "count(*) filter (where abs(congestion_surcharge) not in (0, 0.75, 2.5, 2.75)) <= 0.01 * count(*)"
 },
 {
  "name": "congestion_surcharge_average",
  "sql": "avg(congestion_surcharge) between 1.8 and 2.5"
 },
 {
  "name": "airport_fee_values",
  "sql": "count(*) filter (where abs(Airport_fee) not in (0, 1.25, 1.75)) <= 0.01 * count(*)"
 },
 {
  "name": "airport_fee_average",
  "sql": "avg(Airport_fee) between 0.03 and 0.4"
 },
 {
  "name": "tip_clipped_average",
  "sql": "avg(greatest(least(tip_amount, 100), -100)) between 1.8 and 5.5"
 },
 {
  "name": "tip_few_negative",
  "sql": "count(*) filter (where tip_amount < 0) <= 0.005 * count(*)"
 },
 {
  "name": "tip_few_extreme",
  "sql": "count(*) filter (where tip_amount > 100) <= 0.001 * count(*)"
 },
 {
  "name": "card_trips_mostly_tipped",
  "sql": "count(*) filter (where payment_type = 1 and tip_amount > 0) >= 0.8 * count(*) filter (where payment_type = 1)"
 },
 {
  "name": "cash_trips_not_tipped",
  "sql": "count(*) filter (where payment_type = 2 and tip_amount <> 0) <= 0.02 * count(*) filter (where payment_type = 2)"
 },
 {
  "name": "tolls_clipped_average",
  "sql": "avg(greatest(least(tolls_amount, 100), -100)) between 0.15 and 1.3"
 },
 {
  "name": "tolls_share",
  "sql": "count(*) filter (where tolls_amount > 0) between 0.02 * count(*) and 0.2 * count(*)"
 },
 {
  "name": "tolls_few_negative",
  "sql": "count(*) filter (where tolls_amount < 0) <= 0.01 * count(*)"
 },
 {
  "name": "tolls_few_extreme",
  "sql": "count(*) filter (where tolls_amount > 100) <= 0.001 * count(*)"
 }
]
```

## Test report on your earlier checks

Your checks were run on January days, undamaged and damaged on purpose. They rejected 0 of 31 undamaged January days.

Share of damaged days your checks rejected, by share of the day's trips damaged:

| damage | 0.1% | 0.3% | 1.0% | 3.0% | 10.0% | 30.0% |
|---|---|---|---|---|---|---|
| a continuous stretch of the day's trips, ordered by pickup time, is missing | 0% | 0% | 0% | 12% | 0% | 100% |
| trip_distance is in kilometres instead of miles for some trips | 0% | 0% | 0% | 0% | 0% | 0% |
| some trips are replaced by trips from the same weekday one week earlier, with their old dates | 50% | 100% | 100% | 100% | 100% | 100% |
| fare_amount is 20% too high for some trips, total_amount unchanged | 0% | 0% | 0% | 0% | 0% | 100% |

## Your task now

Review and improve your checks. Use the test report. Real batches can have many kinds of problems. Reply with the complete new JSON list in the same format. It replaces the old one, so include every check you want to keep.
