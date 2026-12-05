# Dentist scaling and feature weights

Six original measurements become twelve numerical columns, using codebook 1.2.0. The record ID and survey metadata are excluded from clustering.

Each column is multiplied by the following fixed factor. There is no centering, standard-deviation scaling, imputation or learned feature weighting.

| Measurement | Columns | Multiplier per column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) |
| BMI category | `bmi_cat_code` | 1/3 |
| Smoking status | `smoking__never`, `smoking__former`, `smoking__current` | 1/sqrt(2) |
| Permanent tooth loss | `toothloss_code` | 1/3 |
| Last dental visit | `dental_recency__step_1`, `dental_recency__step_2`, `dental_recency__step_3`, `dental_recency__never` | 1/sqrt(3) |

As in the Audiologist baseline, each original measurement has a maximum squared distance of 1 between its allowed answers. This balances maximum field distances; observed variances and effects on fitted clusters can still differ.

Age, BMI and tooth loss use codes 0-3. Their endpoints become 0 and 1. A change between one-hot categories changes two columns, so the two squared differences sum to 1 after scaling.

## Dental-visit history

| Answer | Step 1 | Step 2 | Step 3 | Never flag |
| --- | ---: | ---: | ---: | ---: |
| Under 1 year | 0 | 0 | 0 | 0 |
| 1 to under 2 years | 1 | 0 | 0 | 0 |
| 2 to under 5 years | 1 | 1 | 0 | 0 |
| 5+ years | 1 | 1 | 1 | 0 |
| Never visited | 0.5 | 0.5 | 0.5 | 1 |

All four coordinates use the same factor, preserving the relative distances in the approved encoding:

- Adjacent ordinary answers: squared distance 1/3.
- Under 1 year versus 5+ years: squared distance 1.
- Never versus any individual ordinary answer: squared distance 7/12, approximately 0.583333.

The never flag is part of this one field, rather than an additional independently weighted measurement. A step mean includes 0.5 for each never respondent, so it is not exactly the proportion who crossed that time boundary. The separate category-proportion file reports actual response shares.

Age/BMI/tooth-loss means are category-code averages, not exact ages, BMI or numbers of teeth. Dental recency is not converted into invented elapsed years. C1-C4 have no risk order.

## Fitting and prediction

Use the saved twelve-column order and multipliers for every prediction. All six measurements are required. Not sure/refused/unrepresented sex categories remain missing and raise an incomplete-input error. Never visited is a valid answer, not missing.

The pipeline is fitted only on 70% of source records, with the remaining 30% used for diagnostics. The exported training centroids and the means across all assigned records are saved separately. Each survey row has equal weight; survey population weights are not available in these panels.

No graphs or website changes are produced by this training script.
