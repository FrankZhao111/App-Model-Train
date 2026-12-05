# Dermatologist scaling and feature weights

Six original measurements become nine numerical columns under codebook 1.2.0. The record ID and survey metadata are excluded from clustering.

Every coded column is multiplied by its fixed factor below. No centering, standard-deviation scaling or imputation is applied.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Currently taking insulin | `insulin` | 1 |
| Smoking status | `smoking__never`, `smoking__former`, `smoking__current` | 1/sqrt(2) |
| Lifetime slow-healing foot-sore history | `slow_foot_sore` | 1 |

This follows the Audiologist and Dentist baseline principle: every original measurement has a maximum squared distance contribution of 1 between its allowed answers. Having two or three one-hot columns does not increase a field's maximum contribution. Equal maximum distances do not imply equal observed variance or influence on cluster assignments.

Age and BMI are ordered codes 0-3, scaled to 0-1. A categorical change in sex or smoking changes two one-hot coordinates; their squared differences sum to 1 after scaling. Each binary field changes from 0 to 1.

## Input definitions and means

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Insulin: 0=No, 1=Yes, currently taking insulin.
- Smoking uses the lifetime 100-cigarette screen and distinguishes never, former and current cigarette smoking.
- Slow-healing foot sores: 0=No, 1=Yes, ever having foot sores or irritations taking more than four weeks to heal. This is a lifetime history question, rather than a measure of a current wound or general skin disease.

Age/BMI means are category-code averages, not exact ages or BMI. One-hot and binary means are proportions. C1-C4 are arbitrary labels, not risk levels.

## Training and prediction

The model fits only the 70% training split; 30% is held out for diagnostics. Seed 2026, 100 initializations and the same fixed preprocessing are used. Training centroids and means across all assigned records are saved separately.

All six inputs are required. Unknown/refused/unrepresented sex answers remain missing and produce an explicit incomplete-input error; they are never converted to No. The portable model freezes the feature order, coding definitions and factors for later predictions.

Each source row has equal weight. Survey population weights are not available in the supplied panel. Duplicate input profiles can occur in both splits. Record-level transformed rows and assignments are regenerated locally and excluded from version control. No graphs are produced.
