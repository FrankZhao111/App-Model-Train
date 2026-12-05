# Optometrist scaling and feature weights

Six original measurements become nine numerical columns under codebook 1.2.0. Record IDs and survey metadata are excluded from clustering.

Every coded column is multiplied by its fixed factor below. No centering, standard-deviation scaling or imputation is applied.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Current insulin use | `insulin` | 1 |
| Smoking status | `smoking__never`, `smoking__former`, `smoking__current` | 1/sqrt(2) |
| Blindness/serious seeing difficulty | `vision_severe` | 1 |

As in the previous models, every original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on fitted groups.

Age/BMI codes 0-3 become 0-1. A sex or smoking-category change alters two one-hot coordinates; their squared differences sum to 1 after scaling. Each binary flag changes from 0 to 1.

## Definitions and averages

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Insulin: currently taking insulin; 0=No, 1=Yes.
- Smoking uses the lifetime 100-cigarette screen and distinguishes never, former and current cigarette smoking.
- Vision: blindness or serious difficulty seeing even when wearing glasses; 0=No, 1=Yes. It is not a five-level eyesight rating, retinopathy diagnosis or measured visual acuity.

Age/BMI means are category-code averages rather than exact ages or BMI. Binary and one-hot means are proportions. C1-C7 are arbitrary profile labels without a risk order and do not correspond to the previous k=4 labels. The binary vision input does not support a multi-level eye-disease severity scale.

## Fitting, k curve and prediction

All 51,445 supplied records are retained. The panel tags all records A_same_construct. The model fits the shuffled 70% training split only, with 30% held out for diagnostics. The recipe uses seed 2026, 100 initializations per fit, candidate k=1-10 and four additional seeds for initialization checks at k=7. Seven clusters are selected as requested. Model version 1.1.0 replaces the initial k=4 model while preserving input coding and scaling.

The k curve reports RMS Euclidean distance per record across all nine scaled columns: `sqrt(mean(sum((scaled_row - assigned_training_centroid)**2)))`. This is comparable across unequal training and holdout sample sizes. Raw SSE and sampled silhouette are saved alongside RMS in `results/k_metrics.csv`. The curve does not establish an automatically optimal or clinically validated k.

The portable model freezes feature order, answer mappings and scaling. All six inputs are required. Unknown/refused/unrepresented sex answers remain missing and produce an explicit incomplete-input error.

Each source record is equally weighted; survey population weights are unavailable. Duplicate feature profiles can occur in both splits. Training centroids and all-record means are saved separately. Record-level transformed rows and assignments are regenerated locally and excluded from version control. The k curve is a standalone PNG/SVG, with no website changes.
