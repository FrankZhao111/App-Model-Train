# Nephrologist model - k=6

A K-means baseline that groups similar diabetes-care survey profiles using five measurements and six coded columns.

Training records: **72,819**; holdout: **31,209**; all assigned records: **104,028**.

The settings follow the Audiologist baseline: fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 100 initializations. 6 clusters are selected following the reduction in spread beyond k=4; they are not claimed to be clinically validated risk levels.

## Fit diagnostics

- Training RMS distance: **0.3588**.
- Holdout RMS distance: **0.3624**.
- Holdout RMS reduction versus k=1: **55.9%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.6055**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Compared with k=4, holdout RMS falls from **0.4746** to **0.3624**, a **23.7%** reduction. The sampled holdout silhouette changes from **0.4969** to **0.6055**. These comparisons use identical preprocessing, record splits and fitting settings.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

![Training and holdout k curve](results/k_curve.png)

The y-axis is RMS distance to the assigned training centroid, using all six scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k=6. Exact SSE and RMS values are both saved in the metrics CSV.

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
| Records | 30,929 | 33,849 | 12,757 | 12,784 | 6,655 | 7,054 |
| age_band_code | 1.853018 | 1.800378 | 1.540096 | 1.658323 | 1.960030 | 1.971789 |
| sex__male | 0.000000 | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 0.000000 |
| sex__female | 1.000000 | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 1.000000 |
| bmi_cat_code | 2.443855 | 2.434075 | 2.293486 | 2.189456 | 2.354170 | 2.428835 |
| hypertension | 1.000000 | 1.000000 | 0.000000 | 0.000000 | 0.875282 | 0.843493 |
| kidney_dx | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 1.000000 |

One-hot and binary means are proportions. Age and BMI codes are ordered category averages, not exact ages or BMI. Hypertension and kidney disease are reported diagnosis-history flags; this panel has no eGFR, UACR or clinical kidney-stage measurement.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese. Hypertension and kidney-disease history: 0=No, 1=Yes.

## Saved files

- `SCALING.md`: exact field weights and input definitions.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/nephrologist_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/nephrologist_model.json`: portable centers, frozen encoding definitions and scaling.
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

Codebook version: 1.2.0. Source commit before this training addition: `82a7407a0077ddfc34eb5ff42c838529a58ec3d3`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.
