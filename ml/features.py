"""Feature definitions. Computed in ml/nights.py (hf_nights, load_all) from the Open-Meteo Historical Forecast
hourly data for night D (18:00 IST on D to 08:00 IST on D+1). The historical-forecast archive is a stand-in for the
17:30 IST forecast (limitation). No ERA5 value is used as a feature.

  fc_tmin        forecast night-minimum 2 m temperature (C)
  fc_dpd_at_min  temperature minus dew point at the hour of the forecast minimum (C)
  fc_cloud       mean night cloud cover (%)
  fc_cloud_low   mean night low cloud cover (%)
  fc_wind        mean night 10 m wind (km/h)
  fc_rh_evening  mean relative humidity 18:00-22:00 (%)
  fc_tmin_prev   forecast night-minimum of the previous night (C)
  doy_sin/doy_cos  sine/cosine of day of year of D
  elevation_m    point elevation (m)
"""
FEATURES = ["fc_tmin", "fc_dpd_at_min", "fc_cloud", "fc_cloud_low", "fc_wind", "fc_rh_evening",
            "fc_tmin_prev", "doy_sin", "doy_cos", "elevation_m"]
