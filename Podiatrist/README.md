# Podiatrist model - k=6

A K-means baseline that groups similar diabetes-care survey profiles using five measurements and ten coded columns.

Training records: **12,338**; holdout: **5,289**; all assigned records: **17,627**.

The settings follow the Audiologist baseline: fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 100 initializations. 6 clusters are selected following the improvement beyond k=4; they are not claimed to be clinically validated risk levels.

## Fit diagnostics

- Training RMS distance: **0.4698**.
- Holdout RMS distance: **0.4741**.
- Holdout RMS reduction versus k=1: **44.5%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.4083**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Compared with k=4, holdout RMS falls from **0.5592** to **0.4741**, a **15.2%** reduction using the identical split and preprocessing.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

![Training and holdout k curve](results/k_curve.png)

The y-axis is RMS distance to the assigned training centroid, using all ten scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k=6. Exact SSE and RMS values are both saved in the metrics CSV.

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

Unscaled coded means across all assigned records, including holdout members. These can differ slightly from the fitted centroids, which use training members only. C1-C6 are arbitrary identifiers and do not correspond to the previous k=4 labels.

| Measurement | C1 | C2 | C3 | C4 | C5 | C6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Records | 4,914 | 4,382 | 3,280 | 1,651 | 2,267 | 1,133 |
| age_band_code | 1.540904 | 1.473300 | 1.913110 | 1.662023 | 1.928981 | 1.628420 |
| sex__male | 1.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 1.000000 |
| sex__female | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 0.000000 | 0.000000 |
| bmi_cat_code | 2.308913 | 2.281150 | 2.436585 | 2.507571 | 2.384208 | 2.470432 |
| footjoint30 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 0.000000 | 1.000000 |
| walk_quartermile__step_1 | 0.122914 | 0.178686 | 0.913110 | 0.756511 | 0.937583 | 0.651809 |
| walk_quartermile__step_2 | 0.000000 | 0.000228 | 0.913110 | 0.661417 | 0.937583 | 0.547661 |
| walk_quartermile__step_3 | 0.000000 | 0.000228 | 0.688110 | 0.537856 | 0.643802 | 0.417034 |
| walk_quartermile__step_4 | 0.000000 | 0.000228 | 0.485976 | 0.380376 | 0.412219 | 0.260812 |
| walk_quartermile__does_not_do | 0.000000 | 0.000456 | 0.173780 | 0.090854 | 0.124835 | 0.060900 |

Sex-indicator, foot-symptom and does-not-do-flag means are proportions. Age and BMI means are category-code averages rather than exact ages or BMI. The four walking-step means also contain a 0.5 contribution from each does-not-do response; they are not direct difficulty rates. Exact source-answer proportions are saved in cluster_category_rates.csv. These groups describe reported joint symptoms and mobility; the data do not measure foot ulcers, neuropathy or the cause of walking difficulty.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese. Foot symptoms: 1=ankle/toe joint pain, aching or stiffness in the past 30 days. Walking steps indicate crossing four boundaries: a little, somewhat, very difficult and cannot do at all. Does not do this activity is encoded as [0.5, 0.5, 0.5, 0.5, 1], separately from cannot do at all [1, 1, 1, 1, 0]. See SCALING.md for the complete mapping.

## Saved files

- `SCALING.md`: exact field weights and input definitions.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/podiatrist_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/podiatrist_model.json`: portable centers, frozen encoding definitions and scaling.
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

All five inputs are required. Unknown answers remain missing and raise an explicit error; they are never converted to No. The portable artifact includes the encoding definitions used during training.

Every source row is equally weighted; survey weights are not included. Identical feature profiles can appear in both train and holdout splits, so these diagnostics do not measure generalization to entirely new profile combinations.

Codebook version: 1.2.0. Source commit before this training addition: `beed01c1c2d4f3f1ce2bb21a40d0110faef93de0`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.
