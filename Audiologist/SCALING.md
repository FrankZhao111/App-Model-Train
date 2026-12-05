# Audiologist scaling and feature weights

The fitted model uses the approved coding version 1.2.0. Five original measurements become eight numerical columns. Record IDs, survey source/year, row indices and comparability notes are excluded from the model.

## Exact transformation

For every column, `scaled_value = coded_value * multiplier`. There is no centering, learned mean, fitted standard deviation or imputation.

| Original measurement | Coded column(s) | Multiplier for each column |
| --- | --- | ---: |
| Age band | `age_band_code` | 1/3 = 0.3333333333333333 |
| Survey-recorded sex | `sex__male`, `sex__female` | 1/sqrt(2) = 0.7071067811865475 |
| BMI category | `bmi_cat_code` | 1/3 = 0.3333333333333333 |
| Smoking status | `smoking__never`, `smoking__former`, `smoking__current` | 1/sqrt(2) = 0.7071067811865475 |
| Any hearing trouble | `hearing_any` | 1 |

The group order in this table is the exact model column order. The original source order and approved mappings are preserved.

## Why these factors

- Age and BMI category codes 0-3 become 0-1. The category intervals remain approximate ordered steps, not exact numerical distances or risk levels.
- A change between two one-hot categories changes two columns. Multiplying both columns by 1/sqrt(2) makes that group's squared distance equal to 1: `(1/sqrt(2))^2 + (1/sqrt(2))^2 = 1`.
- Hearing No/Yes is 0/1, so a change also contributes squared distance 1.

Each of the five original measurements therefore has the same **maximum squared distance contribution of 1**. They do not necessarily have equal observed variance or influence on the fitted clusters. This is a transparent baseline weighting choice, not medically learned importance.

Column-wise standard-deviation scaling is not used: rare categories are not automatically given extra weight simply because they are rare. The fixed factors do not depend on the training or test distribution.

## Actual-user example

Age 53 -> age band 40-59 -> code 1 -> scaled 1/3.

Height 175 cm and weight 84 kg -> BMI approximately 27.43 -> overweight -> code 2 -> scaled 2/3.

Female -> `[0,1]` -> `[0,0.7071067811865475]`.

Former smoker -> `[0,1,0]` -> `[0,0.7071067811865475,0]`.

A little hearing trouble without aids -> `hearing_any=1` -> scaled 1.

The complete vector is `[1/3, 0, 1/sqrt(2), 2/3, 0, 1/sqrt(2), 0, 1]` in the documented eight-column order.

## Prediction and missing inputs

The saved scikit-learn pipeline contains the fixed transformation and the fitted K-means model. The portable JSON artifact stores the same factors, column order, centroids and frozen source-answer mappings. The standalone `predict.py` uses the JSON artifact and requires only Python's standard library.

All five measurements are required in this first model. Not sure, refused or an unrepresented sex category remains missing and raises an explicit incomplete-input error. No mean/mode is filled, and missing never becomes No.

The supplied Audiologist data has no missing inputs. All future users must use this same coding and scaling before centroid comparison.

## Centroids and charts

`centroids_scaled.csv` contains fitted centers in the weighted model space. `centroids_coded.csv` divides by these factors to express centers as original category-code means and one-hot/binary proportions.

The cluster-profile graphic summarizes all assigned source records. Its means can differ slightly from the training centroids because it also includes holdout members.

RMS spread is `sqrt(mean(squared Euclidean distance to the assigned centroid))`, summed across all eight scaled columns for each row. The 2D PCA scatter is a display only and does not change cluster membership.
