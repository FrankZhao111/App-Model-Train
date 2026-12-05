# Dentist model - k=4

A K-means baseline that groups similar diabetes-care survey profiles using six measurements and twelve coded columns.

Training records: **34,980**; holdout: **14,992**; all assigned records: **49,972**.

The settings follow the Audiologist baseline: fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 100 initializations. Four clusters are retained as requested; they are not claimed to be the optimal number or clinically validated risk levels.

## Fit diagnostics

- Training RMS distance: **0.7051**.
- Holdout RMS distance: **0.7056**.
- Holdout RMS reduction versus k=1: **27.9%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.3062**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

| Baseline diagnostic | Result |
| --- | --- |
| all_four_clusters_present_in_train_and_test | Pass |
| each_training_cluster_at_least_2_percent | Pass |
| holdout_rms_reduction_at_least_15_percent | Pass |
| train_test_rms_gap_within_10_percent | Pass |
| initialization_ari_at_least_0_9 | Pass |
| holdout_sample_silhouette_at_least_0_2 | Pass |
| fit_stopped_before_iteration_limit | Pass |

These thresholds are project heuristics, not statistical significance tests or clinical validation.

## Means of every model input

Unscaled coded means across all assigned records, including holdout members. These can differ slightly from the fitted centroids, which use training members only. C1-C4 are arbitrary identifiers.

| Measurement | C1 | C2 | C3 | C4 |
| --- | ---: | ---: | ---: | ---: |
| Records | 13,793 | 12,114 | 13,902 | 10,163 |
| age_band_code | 1.829044 | 1.701255 | 1.803913 | 1.744465 |
| sex__male | 1.000000 | 1.000000 | 0.000000 | 0.000000 |
| sex__female | 0.000000 | 0.000000 | 1.000000 | 1.000000 |
| bmi_cat_code | 2.358298 | 2.399042 | 2.405481 | 2.417593 |
| smoking__never | 0.000000 | 1.000000 | 1.000000 | 0.000000 |
| smoking__former | 0.770246 | 0.000000 | 0.000000 | 0.688183 |
| smoking__current | 0.229754 | 0.000000 | 0.000000 | 0.311817 |
| toothloss_code | 1.317842 | 0.825574 | 0.975903 | 1.416314 |
| dental_recency__step_1 | 0.438012 | 0.338121 | 0.345957 | 0.450310 |
| dental_recency__step_2 | 0.319039 | 0.224946 | 0.223385 | 0.316491 |
| dental_recency__step_3 | 0.186508 | 0.116890 | 0.111890 | 0.177261 |
| dental_recency__never | 0.009933 | 0.007099 | 0.005395 | 0.007380 |

One-hot and binary means are proportions. Age, BMI and tooth-loss codes are ordered category averages, not actual ages, BMI or tooth counts. Dental step means include 0.5 for never respondents; use `results/cluster_category_rates.csv` for actual last-visit category proportions.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese. Tooth loss: 0=none, 1=1-5, 2=6+ but not all, 3=all.

## Saved files

- `SCALING.md`: exact field weights and interpretation of dental-visit steps.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/dentist_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/dentist_model.json`: portable centers, frozen encoding definitions and scaling.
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

All six inputs are required. Unknown answers remain missing and raise an explicit error; they are never converted to No or Never. The portable artifact includes the encoding definitions used during training.

Every source row is equally weighted; survey weights are not included. Identical feature profiles can appear in both train and holdout splits, so these diagnostics do not measure generalization to entirely new profile combinations.

Codebook version: 1.2.0. Source commit before this training addition: `37700ee7ec4bdd3a8fd29a31c27c3f4849d3b258`. Original and coded input files are preserved. No website changes or graphs are generated.
