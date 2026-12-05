# Physical Trainer model - k=8

A K-means baseline that groups similar diabetes-care survey profiles using five measurements and six coded columns.

Training records: **109,883**; holdout: **47,094**; all assigned records: **156,977**.

The settings follow the Audiologist baseline: fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 100 initializations. 8 clusters are selected following the improvement beyond k=4; they are not claimed to be clinically validated risk levels.

## Fit diagnostics

- Training RMS distance: **0.3381**.
- Holdout RMS distance: **0.3377**.
- Holdout RMS reduction versus k=1: **63.0%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.6405**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Compared with k=4, holdout RMS falls from **0.5695** to **0.3377**, a **40.7%** reduction using the identical split and preprocessing.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

![Training and holdout k curve](results/k_curve.png)

The y-axis is RMS distance to the assigned training centroid, using all six scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k=8. Exact SSE and RMS values are both saved in the metrics CSV.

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

Unscaled coded means across all assigned records, including holdout members. These can differ slightly from the fitted centroids, which use training members only. C1-C8 are arbitrary identifiers and do not correspond to the previous k=4 labels.

| Measurement | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Records | 41,208 | 18,879 | 30,309 | 14,417 | 14,665 | 11,314 | 13,580 | 12,605 |
| age_band_code | 1.710809 | 1.922242 | 1.690290 | 1.767635 | 1.748108 | 1.899770 | 1.915317 | 1.888695 |
| sex__male | 1.000000 | 0.000000 | 0.000000 | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 0.000000 |
| sex__female | 0.000000 | 1.000000 | 1.000000 | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 1.000000 |
| bmi_cat_code | 2.307853 | 2.549235 | 2.279818 | 2.395020 | 2.407433 | 2.414531 | 2.484315 | 2.480444 |
| exercise30 | 1.000000 | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 1.000000 | 0.000000 | 1.000000 |
| walking_serious | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 1.000000 | 1.000000 |

One-hot and binary means are proportions. Age and BMI codes are ordered category averages rather than exact ages or BMI. Exercise means any leisure activity in the past 30 days, excluding regular job activity; walking difficulty means serious difficulty walking or climbing stairs. These are activity/mobility profiles rather than measured fitness or exercise-safety assessments.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese. Exercise: 1=activity reported. Walking/stair difficulty: 1=difficulty reported. Both use 0=No, 1=Yes, without reversing the exercise code into a risk score.

## Saved files

- `SCALING.md`: exact field weights and input definitions.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/physical_trainer_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/physical_trainer_model.json`: portable centers, frozen encoding definitions and scaling.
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

Codebook version: 1.2.0. Source commit before this training addition: `9236a6934664aae1865f670eaeac7993101fdde5`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.
