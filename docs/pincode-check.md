# PIN code check: Sri Ganganagar district

**Verdict:** India Post directory is practical. 28 PINs, all with valid coordinates; no grid fallback needed.

## Source
- GitHub mirror of the data.gov.in "All India Pincode directory with contact details along with Latitude and longitude" (Dept of Posts, resource 04cbe4b1-2f2b-4c39-a1d5-1c2e28bc0e32): https://raw.githubusercontent.com/dropdevrahul/pincodes-india/master/pincode.csv (23.8 MB, 157,126 rows, saved as `data/raw/pincode_directory.csv`, gitignored).
- The data.gov.in API with the public sample key returned HTTP 429 (shared key rate limit), so the mirror was used instead. No account was created.
- Mirror columns: CircleName, RegionName, DivisionName, OfficeName, Pincode, OfficeType, Delivery, District, StateName, Latitude, Longitude. There is no taluk column, so `taluk` in the CSV is empty.
- Data is old (pre-2023 districts). It lacks newer PINs, and its district labels may be stale.

## Filtering
- State RAJASTHAN, District spelled `GANGANAGAR` (only variant present; Hanumangarh is separate). The script normalises "Sri/Shri" so `--district "Sri Ganganagar"` matches.
- 324 post offices, **28 distinct PINs** (335001-335901). They include the Anupgarh-area 3357xx PINs; Anupgarh was split off on 7 Aug 2023 and re-merged on 29 Dec 2024 (Wikipedia).

## Validation
- Bbox: lat 28.4-30.6, lon 72.2-74.5. Wikipedia gives 28.4-30.6 N, 72.2-75.3 E; the east edge is cut to 74.5 because Hanumangarh (split in 1994) holds the area east of that. This is wider than the 28.6-30.4 / 72.6-74.4 first guess, because the Wikipedia extent is the sourced one.
- Office coordinates are noisy: some are plainly wrong (e.g. lon 85.1 in Bihar, 77.4 near Delhi, 72.56 in Gujarat, lon = lat 29.80). Offices outside the box are dropped before averaging (28 of 324 offices, spread over 18 PINs; every PIN still keeps at least one valid office).
- PIN centroid = mean of valid office coords. **28/28 PINs (100%) have a valid centroid**, 0 missing, 0 outside. All coord_source = `centroid`.
- Threshold for fallback is 70%; not triggered.

## Fallback (implemented, unused)
`data/pincodes.py` falls back when <70% of PINs have valid coords: use the mean of valid PINs in the same taluk (if the source has one), else the district centroid, snapped to a 0.1 degree grid cell centre (`grid_points()` lists the grid). Marked `coord_source=fallback`.

## Regenerate
`python data/pincodes.py --district "Sri Ganganagar"` (downloads the raw file if missing). Output: `data/fixtures/pincodes_sri_ganganagar.csv` (pincode, lat, lon, n_offices, coord_source, taluk). Other districts: `--district X --state Y --out path`.

## Caveats
- Centroids of offices spread across a PIN are fine for ~0.1 degree weather grids but not exact delivery points.
- Using a mean over a few offices that straddle the box edge could bias a PIN slightly; check 335705 (3 offices) and 335062 (one office at lon 75.25 excluded).
