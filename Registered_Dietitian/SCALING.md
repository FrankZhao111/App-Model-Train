# Registered Dietitian scaling and feature weights

Six original measurements become seven numerical columns under codebook 1.2.0. Record IDs and survey metadata are excluded from clustering.

Each coded column is multiplied by the fixed factor below. There is no centering, standard-deviation scaling or imputation.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Leisure exercise in past 30 days | `exercise30` | 1 |
| Fruit/100% juice at least daily | `fruit_daily` | 1 |
| Vegetables at least daily | `veg_daily` | 1 |

Each original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on fitted clusters. A sex-category change alters two one-hot coordinates; their squared differences sum to 1 after scaling.

## Definitions and averages

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Exercise: any leisure physical activity/exercise in the past 30 days, excluding regular job activity; 0=No, 1=Yes. Preserve this source direction. The question does not measure exercise frequency or intensity.
- Fruit/juice: average combined fruit and 100% fruit-juice consumption frequency of at least once per day; 1=at least daily, 0=less than daily. Collect fruit excluding juice and 100% fruit juice separately over the past 30 days, convert weekly frequency /7 and monthly frequency /30, then sum. An unknown component stays missing rather than becoming zero.
- Vegetables: average combined vegetable consumption frequency of at least once per day; 1=at least daily, 0=less than daily. Collect leafy salads, fried potatoes, other potatoes/sweet potatoes and other vegetables separately over the past 30 days. Convert weekly frequency /7 and monthly frequency /30, then sum the four groups. An unknown component stays missing rather than becoming zero.

The food indicators measure frequency, not serving size, nutrient intake or overall dietary adequacy. Below daily does not mean never consumed. The nutrition coding preserves inclusion of juice and potatoes from the source questions. It is not a diet-quality score.

One-hot and binary means are proportions. Age/BMI averages are category-code means, not exact ages or BMI. C1-C7 are arbitrary identifiers without a risk order and do not correspond to the previous k=4 labels. The model groups recorded profiles without using a health-outcome or referral target.

## Fitting and the k curve

The model fits 31,091 training records (70%) and holds out 13,326 records (30%) for diagnostics. The recipe uses seed 2026, 1,000 initializations per fit, candidate k=1-10 and four additional seeds for initialization checks at the selected k=7. Seven clusters are selected as requested following review of the k curve. Model version 1.1.0 replaces the four-cluster artifact while preserving the input coding and scaling.

The initial seven-cluster fit with 100 initializations had a minimum check-seed ARI of 0.7831. One check run found training SSE 9,965.04, slightly below the reference fit's 9,972.60. All candidate k values and additional check seeds therefore use 1,000 initializations to reduce dependence on starting points. The input coding, scaling, source-record split, convergence settings and diagnostic thresholds are preserved.

For each k, the curve reports `sqrt(mean(sum((scaled_row - assigned_training_centroid)**2)))`, RMS Euclidean distance per record across all seven scaled columns. It can be compared across unequal training and holdout sample sizes. Raw SSE and sampled silhouette are saved alongside RMS in `results/k_metrics.csv`. Training centers and means across all assigned records are saved separately. A smaller RMS alone does not establish clinical usefulness.

## Prediction and provenance

The portable model freezes the feature order, coding definitions and scaling factors. All six canonical inputs are required. The prediction helper can derive age band and BMI category from actual measurements; the exercise and food fields must be supplied as their canonical flags. Unknown/refused/unrepresented sex answers remain missing and raise an explicit incomplete-input error; they are never imputed or treated as No.

The supplied panel contains 44,417 complete BRFSS records from 2021. All records have `A_same_construct` comparability. Each source record has equal weight; survey population weights are unavailable in the supplied panel. Identical input profiles can occur in both splits. Holdout fit does not validate health outcomes or performance on entirely new profile combinations.

Original and coded source files remain unchanged. Record-level transformed data and assignments are regenerated locally and excluded from version control. The k curve is a standalone PNG/SVG.
