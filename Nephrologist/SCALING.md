# Nephrologist scaling and feature weights

Five original measurements become six numerical columns under codebook 1.2.0. Record IDs and survey metadata are excluded from clustering.

Every coded column is multiplied by its fixed factor below. No centering, standard-deviation scaling or imputation is applied.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Hypertension history | `hypertension` | 1 |
| Kidney-disease history | `kidney_dx` | 1 |

As in the preceding models, each original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on fitted clusters.

Age/BMI codes 0-3 become 0-1. A sex change alters two one-hot coordinates; their squared differences sum to 1 after scaling. Each binary flag changes from 0 to 1.

## Input definitions and means

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Hypertension: ever diagnosed with high blood pressure; pregnancy-only or borderline-only answers map to No under the codebook.
- Kidney-disease history: ever reporting a kidney-disease diagnosis, excluding kidney stones, bladder infection and incontinence.

Binary and one-hot means are proportions. Age/BMI averages are category-code means rather than exact ages or BMI. C1-C6 are arbitrary identifiers without a risk order and do not correspond to the previous k=4 labels. Diagnosis history is not an eGFR/UACR result or a clinical kidney-stage measurement.

## Fitting and the k curve

The model fits the 70% training split only; 30% is held out for diagnostics. The recipe uses seed 2026, 100 initializations per fit, candidate k=1-10 and four additional seeds for initialization checks at k=6. Six clusters are selected because of the improvement beyond the previous k=4 baseline. Model version 1.1.0 replaces the four-cluster artifact while preserving the input coding and scaling.

For each k, the curve reports `sqrt(mean(sum((scaled_row - assigned_training_centroid)**2)))`. This is RMS Euclidean distance per record across all six scaled columns. It can be compared across unequal training and holdout sample sizes. Raw SSE and silhouette are saved alongside RMS in `results/k_metrics.csv`.

The k curve illustrates reductions in spread. A smaller RMS alone does not establish an optimal or clinically meaningful number of groups. The summary and README compare k=6 with k=4 using the identical split and preprocessing. Training centers and means across all assigned records are saved separately.

## Prediction and provenance

The portable model freezes the feature order, coding definitions and scaling factors. All five inputs are required. Unknown/refused/unrepresented sex answers remain missing and raise an explicit incomplete-input error; they are never imputed or treated as No.

Each source record has equal weight. Survey population weights are unavailable in the supplied panel. Identical feature profiles can occur in both splits, so holdout fit is not a test on entirely new profile combinations. Record-level transformed data and assignments are regenerated locally and excluded from version control. The chart is a standalone PNG/SVG, with no website changes.
