# Physical Trainer scaling and feature weights

Five original measurements become six numerical columns under codebook 1.2.0. Record IDs and survey metadata are excluded from clustering.

Each coded column is multiplied by the fixed factor below. There is no centering, standard-deviation scaling or imputation.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Leisure exercise in past 30 days | `exercise30` | 1 |
| Serious walking/stair difficulty | `walking_serious` | 1 |

Each original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on fitted clusters. A sex change alters two one-hot coordinates; their squared differences sum to 1 after scaling.

## Input definitions and means

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Exercise: any leisure physical activity/exercise in the past 30 days, excluding regular job activity; 0=No, 1=Yes. This does not measure exercise frequency, intensity or fitness.
- Walking difficulty: serious difficulty walking or climbing stairs; 0=No, 1=Yes. This is separate from the NHIS quarter-mile walking scale.

The two binary questions preserve their source direction: 1 means exercise was reported in one field and difficulty was reported in the other. Neither field is converted into a risk score.

One-hot and binary means are proportions. Age/BMI averages are category-code means, not exact ages or BMI. C1-C8 are arbitrary identifiers without a risk order and do not correspond to the previous k=4 labels. These activity and mobility groups do not establish clinical fitness, exercise safety or specialist referral need.

## Fitting and the k curve

The model fits 109,883 training records (70%); 47,094 records (30%) are held out for diagnostics. The recipe uses seed 2026, 100 initializations per fit, candidate k=1-10 and four additional seeds for initialization checks at the selected k=8. Eight clusters are selected following the improvement beyond k=4. Model version 1.1.0 replaces the four-cluster artifact while preserving the input coding and scaling.

For each k, the curve reports `sqrt(mean(sum((scaled_row - assigned_training_centroid)**2)))`. This is RMS Euclidean distance per record across all six scaled columns. It can be compared across unequal training and holdout sample sizes. Raw SSE and sampled silhouette are saved alongside RMS in `results/k_metrics.csv`.

Training centers use training records only. The reported cluster averages include all assigned records, including holdout members, and are saved separately. A reduction in spread alone does not establish a clinically meaningful number of groups.

## Prediction and provenance

The portable model freezes the feature order, coding definitions and scaling factors. All five inputs are required. Unknown/refused/unrepresented sex answers remain missing and raise an explicit incomplete-input error; they are never imputed or treated as No.

Each source record has equal weight. Survey population weights are unavailable in the supplied panel. There are only 128 distinct complete input profiles among the 156,977 records, so identical profiles can occur in both splits. Holdout fit does not test performance on entirely new profile combinations or validate health outcomes.

Original and coded source files remain unchanged. Record-level transformed data and assignments are regenerated locally and excluded from version control. The chart is a standalone PNG/SVG.
