# Open-Meteo data check: Sri Ganganagar (29.9 N, 73.9 E)

Reproduce with `python data/probe_openmeteo.py --sec123 --sec45` (stdlib only). Run on 2026-12-17. All requests use `timezone=Asia/Kolkata`.
Grid cell returned: 29.912 N, 73.865 E, elevation 175 m. Clear note: nothing below was invented; "yes" means non-null values returned in the stated window.

## Base URLs
- Historical Forecast (HF): `https://historical-forecast-api.open-meteo.com/v1/forecast?latitude=29.9&longitude=73.9&start_date=..&end_date=..&hourly=..&daily=..&timezone=Asia%2FKolkata` (no `models=` => default best_match)
- Archive: `https://archive-api.open-meteo.com/v1/archive?...&models=era5` (also `era5_land`, `era5_seamless`, `ecmwf_ifs`)
- Elevation: `https://api.open-meteo.com/v1/elevation?latitude=29.9,28.0,30.5&longitude=73.9,73.0,74.5` -> `{"elevation":[175.0,227.0,198.0]}`

Example exact URLs: HF winter coverage `.../v1/forecast?latitude=29.9&longitude=73.9&start_date=2023-11-01&end_date=2024-02-28&hourly=temperature_2m,dew_point_2m,cloud_cover,cloud_cover_low,wind_speed_10m,surface_temperature,skin_temperature,soil_temperature_0cm,soil_temperature_0_to_7cm,shortwave_radiation,et0_fao_evapotranspiration,relative_humidity_2m&daily=temperature_2m_min&timezone=Asia%2FKolkata`; Archive `.../v1/archive?latitude=29.9&longitude=73.9&start_date=2023-11-01&end_date=2024-02-29&models=era5&hourly=<same list>&daily=temperature_2m_min&timezone=Asia%2FKolkata`. Frost-count URLs are listed in section 3.

## 1. Variable x API availability (point lookups, winter 2023-24 unless noted)

| Variable | HF (default) | ERA5 | ERA5-Land | Notes |
|---|---|---|---|---|
| temperature_2m (hourly) | yes, from 2017-01-01 05:00 (2017: 5 h missing; 2018+ complete) to today | yes, 1940-01-01 to ~2026-12-12 | yes (null in 1940 test; 1950+ not probed) | |
| temperature_2m_min (daily) | yes, all five winters | yes | yes | `ecmwf_ifs` archive: daily null |
| dew_point_2m | yes, 2017-01-01 on | yes | yes | |
| relative_humidity_2m | yes | yes | yes | |
| cloud_cover | yes | yes | NO (all null) | |
| cloud_cover_low | yes, 2017 on | yes | NO | |
| wind_speed_10m | yes | yes | NO | |
| shortwave_radiation | yes | yes | NO | |
| et0_fao_evapotranspiration (hourly+daily) | yes | yes | NO | |
| surface_temperature | yes, from 2021-03-23 (full winters 2021-22 on); null 2017-2020 | NO (null) | NO | |
| skin_temperature | yes (winter 2021-22 on) | NO (null) | NO | |
| soil_temperature_0cm | partial: null before 2022-11-16 13:00; ~13% of winter 2022-23 null; complete from 2023-01-01 | NO (null) | NO | winter 2021-22: all null |
| soil_temperature_0_to_7cm | yes, 2017 on | yes | yes | not a true surface value (0-7 cm layer) |
| soil_moisture_0_to_1cm, surface_pressure, precipitation, visibility, wind_gusts_10m, temperature_80m, vapour_pressure_deficit, terrestrial_radiation | yes (Dec 2021-2025 slices, all non-null) | not probed | not probed | |

Winters checked on HF (Nov 1-Feb 28): 2021-22, 2022-23, 2023-24, 2024-25, 2025-26 all have complete hourly temperature_2m, dew_point_2m, cloud_cover(_low), wind, radiation, surface_temperature, skin_temperature (2880/2880 hours). Earlier history exists back to 2017 (temperature/dew/cloud/soil 0-7cm) but without surface_temperature. 2016 request failed (HTTP 429 after retries); not probed again.

HF model notes (winter 2023-24): default and `models=best_match` give complete data (2904/2904 h) for temperature_2m, surface_temperature, soil_temperature_0cm, dew_point_2m, cloud_cover_low. `gfs_seamless`: soil_temperature_0cm all null. `ecmwf_ifs025`: only from 2024-02-03 (643/2904), dew_point from 2024-02-28. `icon_seamless`: complete. So best_match has no gaps in 2023-24+, but soil_temperature_0cm only exists in best_match from Nov 2022 (the source model changed over time).

ERA5 lag: `models=era5` on 2026-12-17 returned data to 2026-12-12 04:00 (about 5 days; last daily 2026-12-11; recent hours/days are null).

## 2. Elevation and multi-location
- Elevation: 3 coordinates in one call works; max 100 coordinates (200 -> HTTP 400 "must not exceed 100 coordinates").
- HF and Archive: comma-separated lat/lon lists work; response is a JSON list with one object per point (3, 50, 100 and 200 points tested on Archive for 2 days of hourly temperature_2m; all returned). Sensible: <=50-100 points for short date ranges; keep points x days x variables modest because calls are weighted by size.
- Rate limits: could not read official figures (open-meteo.com/en/pricing returned HTTP 403 to a script). No rate-limit headers observed. Empirically, HTTP 429 occurred after many large hourly requests in a row (a 2016 year request failed after retries). Documented free-tier limits are commonly cited as 600/min, 5,000/h, 10,000/day, non-commercial use only; this was not verified here.

## 3. Frost-night counts at the point (nights 18:00-08:00 IST, Nov 1-Feb 28)

Each winter's counts are of nights (120 per winter). "Daily tmin" counts days where daily temperature_2m_min is <= threshold.

| Winter | ERA5 daily tmin <=2 / <=0 | ERA5 night hourly t2m <=2 / <=0 | ERA5 soil 0-7cm <=0 (min) | HF daily tmin <=2 / <=0 | HF night t2m <=2 / <=0 (min) | HF night surface_temperature <=2 / <=0 (min) | HF night soil_temperature_0cm <=2 / <=0 |
|---|---|---|---|---|---|---|---|
| 2021-22 | 0 / 0 (min 2.8) | 0 / 0 | 0 (5.9) | 0 / 0 (min 6.6) | 1 / 0 (1.7) | 0 / 0 (2.5) | all null |
| 2022-23 | 1 / 0 (min 1.8) | 1 / 0 | 0 (4.5) | 0 / 0 (min 3.7) | 1 / 0 (1.5) | 3 / 3 (-1.0) | 3 / 3 (105 complete nights) |
| 2023-24 | 0 / 0 (min 3.9) | 0 / 0 | 0 (6.2) | 0 / 0 (min 3.8) | 0 / 0 (2.9) | 0 / 0 (4.0) | 0 / 0 |
| 2024-25 | 0 / 0 (min 4.3) | 0 / 0 | 0 (6.9) | 0 / 0 (min 3.9) | 0 / 0 (4.5) | 9 / 0 (1.0) | 9 / 0 |
| 2025-26 | 0 / 0 (min 2.1) | 0 / 0 | 0 (4.1) | 2 / 0 (min 0.1) | 2 / 0 (0.2) | 2 / 0 (0.9) | 2 / 0 |

Winter 2023-24 specifically: ERA5 nights <=2 C: 0, <=0 C: 0 (min 3.9); ERA5 has no surface/skin/soil-0cm variable, only soil 0-7cm (min 6.2, 0 nights <=0). HF: 0 nights <=2 and 0 <=0 on t2m, surface_temperature and soil_temperature_0cm.

Exact URLs (replace winter dates; example 2022-23):
- ERA5: `https://archive-api.open-meteo.com/v1/archive?latitude=29.9&longitude=73.9&start_date=2022-11-01&end_date=2023-03-01&models=era5&timezone=Asia%2FKolkata&hourly=temperature_2m,soil_temperature_0_to_7cm&daily=temperature_2m_min`
- HF: `https://historical-forecast-api.open-meteo.com/v1/forecast?latitude=29.9&longitude=73.9&start_date=2022-11-01&end_date=2023-03-01&timezone=Asia%2FKolkata&hourly=temperature_2m,surface_temperature,soil_temperature_0cm&daily=temperature_2m_min`
(the other four winters use start 2021-11-01 / 2023-11-01 / 2024-11-01 / 2025-11-01 and end 2022-03-01 / 2024-03-01 / 2025-03-01 / 2026-03-01).

## 4. Findings and surprises
- Variables present in BOTH HF and ERA5: temperature_2m, temperature_2m_min (daily), dew_point_2m, relative_humidity_2m, cloud_cover, cloud_cover_low, wind_speed_10m, shortwave_radiation, et0, soil_temperature_0_to_7cm. Surface/skin/soil_temperature_0cm exist only in HF, not reanalysis.
- Frost (<=0 C) is very rare at this grid point: 3 nights in five winters on HF surface_temperature (all 2022-23), none on 2 m temperature, none in ERA5. Even <=2 C is only a handful of nights per winter. A strict <=0 C label has almost no positives from this point; consider a looser threshold (e.g. surface_temperature <= 2 C) or other points/more years.
- Inconsistency: HF `daily temperature_2m_min` can disagree with the hourly series (2021-22: daily min 6.6 vs hourly night min 1.7). Derive minima from the hourly data rather than trusting the daily field.
- Grid-cell temperatures are smoothed; real field-level frost is colder than gridded 2 m temperature.
- Not probed: ERA5-Land start (1950), HF 2016 (429), neighbouring grid points.
