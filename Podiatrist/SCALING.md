# Podiatrist scaling and feature weights

Five original measurements become ten numerical columns under codebook 1.2.0. Record IDs, survey source/year and comparability notes are excluded from clustering.

Each coded column is multiplied by its fixed factor below. There is no centering, standard-deviation scaling or imputation.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Ankle/toe joint symptoms in past 30 days | `footjoint30` | 1 |
| Quarter-mile walking difficulty | Four `walk_quartermile__step_*` columns plus `walk_quartermile__does_not_do` | 1/2 |

Each original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on fitted clusters. A sex change alters two one-hot coordinates; their squared differences sum to 1 after scaling.

## Input definitions

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Foot symptoms: 0=No, 1=ankle/toe joint pain, aching or stiffness in the past 30 days. A No on the overall joint-symptom screen maps to 0. If the screen is Yes, any Yes for right/left ankle or right/left toes maps to 1; all four No maps to 0. If no positive site and a required site answer is unknown, the result remains missing. Back/neck-only pain is excluded.
- Walking: difficulty walking a quarter mile (about three city blocks) by oneself and without special equipment.

| Walking answer | Step 1 | Step 2 | Step 3 | Step 4 | Does-not-do flag |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 0 | 0 | 0 | 0 | 0 |
| A little | 1 | 0 | 0 | 0 | 0 |
| Somewhat | 1 | 1 | 0 | 0 | 0 |
| Very difficult | 1 | 1 | 1 | 0 | 0 |
| Cannot do at all | 1 | 1 | 1 | 1 | 0 |
| Does not do this activity | 0.5 | 0.5 | 0.5 | 0.5 | 1 |

Adjacent ordinary walking levels differ by squared distance 0.25 after scaling. None versus cannot do at all differs by 1. The separate does-not-do answer is equally distant from every ordinary level, with squared distance 0.5. Its 0.5 coordinates are encoding values; they do not estimate walking ability or fill missing answers.

## Cluster averages

Sex-indicator, foot-symptom and does-not-do-flag averages are proportions. Age/BMI averages are category-code means, not exact ages or BMI. The four walking-step means also contain a 0.5 contribution from each does-not-do response, so they are not direct difficulty rates. For a step's ordinary threshold share among all members, subtract `0.5 * mean_does_not_do` from its coded mean. Exact answer proportions, including does-not-do, are saved in `results/cluster_category_rates.csv`.

C1-C6 are arbitrary identifiers without a risk order and do not correspond to the previous k=4 labels. These groups describe reported joint symptoms and mobility. The panel does not measure foot ulcers, neuropathy or the cause of walking difficulty.

## Fitting and the k curve

The model fits 70% of records and holds out 30% for diagnostics. The recipe uses seed 2026, 100 initializations per fit, candidate k=1-10 and four additional seeds for initialization checks at the selected k=6. Six clusters are selected following the improvement beyond k=4. Model version 1.1.0 replaces the four-cluster artifact while preserving the input coding and scaling.

For each k, the curve reports `sqrt(mean(sum((scaled_row - assigned_training_centroid)**2)))`, RMS Euclidean distance per record across all ten scaled columns. It can be compared across unequal training and holdout sample sizes. Raw SSE and sampled silhouette are saved alongside RMS in `results/k_metrics.csv`. Training centers and averages across all assigned records are saved separately.

## Prediction and provenance

The portable model freezes the feature order, coding definitions and scaling factors. All five canonical inputs are required. Unknown/refused/unrepresented sex answers remain missing and raise an explicit incomplete-input error; they are never imputed or treated as No.

The supplied panel contains 17,627 complete NHIS records from 2008, 2010, 2012, 2015, 2016 and 2018. All records have `A_same_construct` comparability. Each source record has equal weight; survey population weights are unavailable in the supplied panel. Identical input profiles can occur in both splits. Holdout fit does not validate health outcomes or performance on entirely new profile combinations.

Original and coded source files remain unchanged. Record-level transformed data and assignments are regenerated locally and excluded from version control. The k curve is a standalone PNG/SVG.
