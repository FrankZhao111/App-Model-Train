# Neurologist scaling and feature weights

Four original measurements become five numerical columns under codebook 1.2.0. Record IDs, source/year and comparability notes are excluded from clustering.

Each coded column is multiplied by its fixed factor below. No centering, standard-deviation scaling or imputation is applied.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| Past-year dizziness/balance symptoms | `balance12` | 1 |
| Ever-reported stroke diagnosis | `stroke_dx` | 1 |

As in the preceding models, every original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on the fitted clusters.

Age codes 0-3 become 0-1. A sex change alters two one-hot coordinates; their squared differences sum to 1 after scaling. Each binary flag changes from 0 to 1.

## Definitions and averages

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- Balance/dizziness: any selected symptom-family response in the past 12 months. The prototype form combines vertigo, blurred vision with head movement, unsteadiness and light-headedness/faintness, excluding episodes attributed to alcohol, recreational drugs or medication. Any Yes means 1; all No means 0; otherwise the answer stays missing.
- Stroke history: ever told by a health professional that the person had a stroke; 0=No, 1=Yes.

Age averages are category-code means rather than exact ages. Binary/one-hot means are proportions. C1-C6 are arbitrary identifiers without a risk order and do not correspond to the previous k=4 labels. Symptoms and diagnosis histories do not measure neurological disease severity or current urgency.

## Source comparability

All 10,610 supplied records are retained: 5,320 A_same_construct and 5,290 B_relative_judgment. The latter include broader dizziness/vertigo/lightheadedness questions, an NHANES screen that includes falling, and different age eligibility across source periods. Exclusions for substance/medication-related symptoms also differ. The balance flag is not one uniform symptom instrument across all records.

`results/source_comparability_by_cluster.csv` records source/year/comparability counts and within-cluster shares. The source metadata is retained for interpretation but is never used as a clustering feature.

## Fitting, k curve and prediction

The model fits the 70% training split only; 30% is held out for diagnostics. The recipe uses seed 2026, 100 initializations per fit, candidate k=1-10 and four additional seeds for initialization checks at k=6. Six clusters are selected following the improvement over the initial k=4 baseline. Model version 1.1.0 replaces the four-cluster artifact; the input coding and scaling are preserved.

The k curve is RMS Euclidean distance per record across all five scaled columns: `sqrt(mean(sum((scaled_row - assigned_training_centroid)**2)))`. It is comparable across unequal training and holdout sample sizes. Raw SSE and sampled silhouette are saved with RMS in `results/k_metrics.csv`. The curve does not establish clinical validity or an automatically optimal k.

The portable model freezes its feature order, answer mappings and scaling. All four canonical inputs are required. Unknown/refused/unrepresented sex answers remain missing and produce an explicit incomplete-input error.

Each source record is equally weighted; survey population weights are unavailable. Duplicate feature profiles can occur in both splits. Training centroids and all-record cluster means are saved separately. Record-level transformed data and assignments are regenerated locally and excluded from version control. The k curve is a standalone PNG/SVG, with no website changes.
