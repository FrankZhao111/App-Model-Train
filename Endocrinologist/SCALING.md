# Endocrinologist scaling and feature weights

Five original measurements become six numerical columns under codebook 1.2.0. Record IDs and survey metadata are excluded from clustering.

Each coded column is multiplied by the fixed factor below. No centering, standard-deviation scaling or imputation is applied.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/2 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Diabetes duration | `duration_band_code` | 1/3 |
| Currently taking insulin | `insulin` | 1 |

This retains the previous models' rule: each original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on cluster assignments.

The Endocrinologist panel has only three configured age bands, codes 0-2, so its age multiplier is 1/2. The other models' four-band age multiplier of 1/3 would make the maximum allowed age difference smaller here. BMI and duration retain codes 0-3 and a multiplier of 1/3. A sex change alters two one-hot columns; scaling each by 1/sqrt(2) makes their squared differences sum to 1.

## Input definitions and averages

- Age: 0=20-39, 1=40-59, 2=60-79. The panel has no age-80+ records or configured code for that group.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Diabetes duration: 0=0-4 years, 1=5-9, 2=10-19, 3=20+.
- Current insulin: 0=No, 1=Yes.

Age, BMI and duration averages are category-code means, not exact ages, BMI or years since diagnosis. Sex and insulin means are proportions. C1-C4 are arbitrary labels without a risk ordering. The panel has no HbA1c or other direct measurement of glycemic control.

## Training and prediction

The model fits the 70% training split only; 30% is held out for diagnostics. Seed 2026, 100 initializations and the same fixed preprocessing principle are used. Training centroids and means across all assigned records are saved separately.

The portable model freezes the specialist-specific age-code override as well as all other input mappings. Age 80+, unrepresented sex answers and missing/Not sure inputs are rejected explicitly rather than extrapolated or imputed.

Prediction accepts the five canonical answers. It can also derive age/BMI categories from actual measurements and duration from exact `age` and `diagnosis_age`. It never derives duration from age-band midpoints. Diagnosis age must be nonnegative and no greater than current age.

Each source row has equal weight. Survey population weights are not available in the supplied panel. Duplicate profiles can occur in both splits. Record-level transformed data and assignments are regenerated locally and excluded from version control. No graphs are generated.
