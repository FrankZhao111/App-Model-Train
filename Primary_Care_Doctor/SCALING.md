# Primary Care Doctor scaling and feature weights

Seven original measurements become ten numerical columns under codebook 1.2.0. Record IDs and survey metadata are excluded from clustering.

Each coded column is multiplied by the fixed factor below. There is no centering, standard-deviation scaling or imputation.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Current insulin use | `insulin` | 1 |
| Smoking status | `smoking__never`, `smoking__former`, `smoking__current` | 1/sqrt(2) |
| Leisure exercise in past 30 days | `exercise30` | 1 |
| Reported hypertension diagnosis | `hypertension` | 1 |

Each original measurement has a maximum squared distance contribution of 1 between its allowed answers. Equal maximum distances do not imply equal observed variance or influence on fitted clusters. A sex or smoking-category change alters two one-hot coordinates; their squared differences sum to 1 after scaling.

## Definitions and averages

- Age: 0=20-39, 1=40-59, 2=60-79, 3=80+.
- BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese.
- Insulin: currently taking insulin; 0=No, 1=Yes. This is a treatment flag, not a measure of diabetes severity or control.
- Smoking: fewer than 100 lifetime cigarettes maps to never; at least 100 and currently not smoking maps to former; at least 100 and smoking daily or some days maps to current. Unknown screen/follow-up answers remain missing. Vaping does not determine cigarette status.
- Exercise: any leisure physical activity/exercise in the past 30 days, excluding regular job activity; 0=No, 1=Yes. Preserve this source direction. The question does not measure exercise frequency or intensity.
- Hypertension: ever diagnosed with high blood pressure; Yes=1. No, pregnancy-only or borderline-only responses map to 0 under the codebook; Not sure remains missing. This is reported diagnosis history rather than a measured blood-pressure value.

One-hot and binary means are proportions. Age/BMI averages are category-code means, not exact ages or BMI. C1-C4 are arbitrary identifiers without a risk order. The model groups recorded profiles without using a health-outcome or referral target.

## Fitting and the k curve

The model fits 70% of records and holds out 30% for diagnostics. The recipe uses seed 2026, 1,000 initializations per fit, candidate k=1-10 and four additional seeds for initialization checks at the selected k=4. Four clusters are the starting baseline, not a claim of an optimal k.

The initial 100-initialization recipe produced a worse local optimum for check seed 2028: training SSE 23,281.27 versus 23,032.06 for the reference fit, with holdout ARI 0.4068. Increasing that run to 1,000 initializations recovered the reference grouping. Every candidate k and every additional check seed therefore uses 1,000 initializations in the final recipe. Coding, scaling, record split, convergence tolerance and diagnostic thresholds are preserved.

For each k, the curve reports `sqrt(mean(sum((scaled_row - assigned_training_centroid)**2)))`, RMS Euclidean distance per record across all ten scaled columns. It can be compared across unequal training and holdout sample sizes. Raw SSE and sampled silhouette are saved alongside RMS in `results/k_metrics.csv`. Training centers and means across all assigned records are saved separately. A smaller RMS alone does not establish clinical usefulness.

## Prediction and provenance

The portable model freezes the feature order, coding definitions and scaling factors. All seven canonical inputs are required. Unknown/refused/unrepresented sex answers remain missing and raise an explicit incomplete-input error; they are never imputed or treated as No.

The supplied panel contains 40,644 complete BRFSS records from 2021 and 2023. All records have `A_same_construct` comparability. Each source record has equal weight; survey population weights are unavailable in the supplied panel. Identical input profiles can occur in both splits. Holdout fit does not validate health outcomes or performance on entirely new profile combinations.

Original and coded source files remain unchanged. Record-level transformed data and assignments are regenerated locally and excluded from version control. The k curve is a standalone PNG/SVG.
