# Primary Care Doctor model - k=4

A K-means baseline that groups similar diabetes-care survey profiles using seven measurements and ten coded columns.

Training records: **28,450**; holdout: **12,194**; all assigned records: **40,644**.

The settings use fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 1,000 initializations per fit. The initialization count is higher than in the earlier specialist models because one 100-initialization check found a worse local optimum. 4 clusters are retained as the starting baseline; they are not claimed to be clinically validated risk levels.

Baseline status: **All baseline diagnostics passed**.

## Fit diagnostics

- Training RMS distance: **0.8998**.
- Holdout RMS distance: **0.9007**.
- Holdout RMS reduction versus k=1: **21.3%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.2369**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

![Training and holdout k curve](results/k_curve.png)

The y-axis is RMS distance to the assigned training centroid, using all ten scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k=4. Exact SSE and RMS values are both saved in the metrics CSV.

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

Unscaled coded means across all assigned records, including holdout members. These can differ slightly from the fitted centroids, which use training members only. C1-C4 are arbitrary identifiers.

| Measurement | C1 | C2 | C3 | C4 |
| --- | ---: | ---: | ---: | ---: |
| Records | 13,429 | 8,849 | 11,065 | 7,301 |
| age_band_code | 1.764763 | 1.882473 | 1.771984 | 1.869333 |
| sex__male | 1.000000 | 0.000000 | 0.000000 | 1.000000 |
| sex__female | 0.000000 | 1.000000 | 1.000000 | 0.000000 |
| bmi_cat_code | 2.336213 | 2.477568 | 2.354089 | 2.451719 |
| insulin | 0.308214 | 0.359024 | 0.289833 | 0.378304 |
| smoking__never | 0.500484 | 0.550797 | 0.617171 | 0.406520 |
| smoking__former | 0.403753 | 0.306475 | 0.278897 | 0.444871 |
| smoking__current | 0.095763 | 0.142728 | 0.103931 | 0.148610 |
| exercise30 | 1.000000 | 0.000000 | 1.000000 | 0.000000 |
| hypertension | 0.728945 | 0.761442 | 0.704022 | 0.786194 |

One-hot and binary means are proportions. Age and BMI means are category-code averages rather than exact ages or BMI. Insulin use is a current treatment flag; hypertension is a reported diagnosis history rather than a blood-pressure reading; exercise indicates any leisure activity in the past 30 days rather than its frequency or intensity. These groups describe recorded profiles; no health-outcome or referral target was used during fitting.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese. Insulin, exercise and hypertension: 0=No, 1=Yes. Smoking uses the lifetime 100-cigarette screen to distinguish never, former and current smoking. Exercise excludes regular job activity. Hypertension excludes pregnancy-only and borderline-only responses. See SCALING.md for the exact definitions.

## Saved files

- `SCALING.md`: exact field weights and input definitions.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/primary_care_doctor_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/primary_care_doctor_model.json`: portable centers, frozen encoding definitions and scaling.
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

All seven inputs are required. Unknown answers remain missing and raise an explicit error; they are never converted to No. The portable artifact includes the encoding definitions used during training.

Every source row is equally weighted; survey weights are not included. Identical feature profiles can appear in both train and holdout splits, so these diagnostics do not measure generalization to entirely new profile combinations.

Codebook version: 1.2.0. Source commit before this training addition: `6f19d2a1a65e34495a8aa88face6ccca07b5fc81`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.
