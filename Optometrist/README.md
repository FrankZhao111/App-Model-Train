# Optometrist model - k=7

A K-means baseline that groups similar diabetes-care survey profiles using six measurements and nine coded columns.

Training records: **36,011**; holdout: **15,434**; all assigned records: **51,445**.

The settings follow the Audiologist baseline: fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 100 initializations. 7 clusters are selected as requested following the improvement over k=4; they are not claimed to be clinically validated risk levels.

## Fit diagnostics

- Training RMS distance: **0.5640**.
- Holdout RMS distance: **0.5644**.
- Holdout RMS reduction versus k=1: **42.7%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.4305**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Compared with k=4, holdout RMS falls from **0.7012** to **0.5644**, a **19.5%** reduction. The sampled holdout silhouette changes from **0.3453** to **0.4305**. The comparison uses identical preprocessing, record splits and fitting settings.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

![Training and holdout k curve](results/k_curve.png)

The y-axis is RMS distance to the assigned training centroid, using all nine scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k=7. Exact SSE and RMS values are both saved in the metrics CSV.

| Baseline diagnostic | Result |
| --- | --- |
| all_selected_clusters_present_in_train_and_test | Pass |
| each_training_cluster_at_least_2_percent | Pass |
| holdout_rms_reduction_at_least_15_percent | Pass |
| train_test_rms_gap_within_10_percent | Pass |
| initialization_ari_at_least_0_9 | Pass |
| holdout_sample_silhouette_at_least_0_2 | Pass |
| fit_stopped_before_iteration_limit | Pass |

These thresholds are project heuristics, not statistical significance tests or clinical validation.

## Means of every model input

Unscaled coded means across all assigned records, including holdout members. These can differ slightly from the fitted centroids, which use training members only. C1-C7 are arbitrary identifiers and do not correspond to the previous k=4 labels.

| Measurement | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Records | 8,744 | 4,976 | 7,284 | 8,103 | 10,006 | 4,179 | 8,153 |
| age_band_code | 1.776075 | 1.930667 | 1.956892 | 1.756880 | 1.868679 | 1.550132 | 1.768919 |
| sex__male | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 0.000000 | 0.496052 | 0.000000 |
| sex__female | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 1.000000 | 0.503948 | 1.000000 |
| bmi_cat_code | 2.396157 | 2.417605 | 2.378638 | 2.388868 | 2.386168 | 2.299354 | 2.459217 |
| insulin | 1.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |
| smoking__never | 0.462260 | 0.000000 | 0.000000 | 1.000000 | 1.000000 | 0.000000 | 0.572918 |
| smoking__former | 0.423376 | 1.000000 | 1.000000 | 0.000000 | 0.000000 | 0.000000 | 0.299154 |
| smoking__current | 0.114364 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 0.127928 |
| vision_severe | 0.121798 | 0.096463 | 0.072900 | 0.064667 | 0.088447 | 0.122517 | 0.152705 |

One-hot and binary means are proportions. Age and BMI codes are ordered category averages rather than exact ages or BMI. The eye-specific field reports blindness or serious difficulty seeing even when wearing glasses; it is not a retinopathy diagnosis, an acuity examination or a multi-level eye-disease severity scale.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese. Current insulin use and serious seeing difficulty: 0=No, 1=Yes.

## Saved files

- `SCALING.md`: exact field weights and input definitions.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/optometrist_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/optometrist_model.json`: portable centers, frozen encoding definitions and scaling.
- `model/centroids_coded.csv` / `centroids_scaled.csv`: training centers in each coordinate system.
- `results/cluster_profiles.csv`: counts, split counts and means for every coded input.
- `results/cluster_category_rates.csv`: proportions of every source answer, including zero-count categories.
- `results/summary.json`, `k_metrics.csv`, `initialization_stability.csv`, `source_split_counts.csv`: provenance and diagnostics.
- `work_data/record_assignments.csv`: every source record, split, cluster and distance; generated locally and excluded from version control.
- `work_data/train_scaled.csv` / `test_scaled.csv`: transformed feature rows; generated locally and excluded from version control.
- `predict.py`: standalone prediction from answers or coded features using only the Python standard library.

## Reproduce

```bash
python -m pip install -r requirements.txt
python train_model.py
python -m unittest discover -s tests -v
python predict.py --example
```

All six inputs are required. Unknown answers remain missing and raise an explicit error; they are never converted to No. The portable artifact includes the encoding definitions used during training.

Every source row is equally weighted; survey weights are not included. Identical feature profiles can appear in both train and holdout splits, so these diagnostics do not measure generalization to entirely new profile combinations.

Codebook version: 1.2.0. Source commit before this training addition: `b3b25ce5b913c78119f9da9dad592a3a6b116141`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.
