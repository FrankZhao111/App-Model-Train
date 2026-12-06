# Registered Dietitian model - k=7

A K-means baseline that groups similar diabetes-care survey profiles using six measurements and seven coded columns.

Training records: **31,091**; holdout: **13,326**; all assigned records: **44,417**.

The settings use fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 1,000 initializations per fit. 7 clusters are selected as requested following review of the k curve; they are not claimed to be clinically validated risk levels.

Baseline status: **All baseline diagnostics passed**.

## Fit diagnostics

- Training RMS distance: **0.5661**.
- Holdout RMS distance: **0.5642**.
- Holdout RMS reduction versus k=1: **43.9%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.4405**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Compared with k=4, holdout RMS falls from **0.7118** to **0.5642**, a **20.7%** reduction using the identical split and preprocessing.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

![Training and holdout k curve](results/k_curve.png)

The y-axis is RMS distance to the assigned training centroid, using all seven scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k=7. Exact SSE and RMS values are both saved in the metrics CSV.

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
| Records | 8,816 | 4,863 | 8,208 | 6,080 | 5,365 | 4,259 | 6,826 |
| age_band_code | 1.773707 | 1.782439 | 1.767422 | 1.645230 | 1.839888 | 1.621742 | 1.841195 |
| sex__male | 1.000000 | 0.465762 | 0.000000 | 1.000000 | 1.000000 | 0.000000 | 0.000000 |
| sex__female | 0.000000 | 0.534238 | 1.000000 | 0.000000 | 0.000000 | 1.000000 | 1.000000 |
| bmi_cat_code | 2.303766 | 2.466996 | 2.335648 | 2.404276 | 2.465051 | 2.437661 | 2.516115 |
| exercise30 | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 0.000000 | 1.000000 | 0.000000 |
| fruit_daily | 1.000000 | 0.376517 | 1.000000 | 0.000000 | 0.555452 | 0.000000 | 0.618957 |
| veg_daily | 0.856624 | 0.000000 | 0.890595 | 0.717599 | 1.000000 | 0.740784 | 1.000000 |

One-hot and binary means are proportions. Age and BMI means are category-code averages rather than exact ages or BMI. Exercise indicates any leisure activity in the past 30 days. Fruit/juice and vegetable flags indicate consumption frequency of at least once per day, not serving sizes, nutrient intake or overall dietary adequacy. These groups describe recorded profiles; no health-outcome or referral target was used during fitting.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. BMI: 0=underweight, 1=healthy, 2=overweight, 3=obese. Exercise: 1=any leisure activity in the past 30 days, excluding regular job activity. Fruit/juice and vegetables: 1=combined consumption frequency at least once per day; 0=less than daily. Fruit includes 100% juice; vegetables include leafy salads, fried potatoes, other potatoes/sweet potatoes and other vegetables. See SCALING.md for the exact definitions.

## Saved files

- `SCALING.md`: exact field weights and input definitions.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/registered_dietitian_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/registered_dietitian_model.json`: portable centers, frozen encoding definitions and scaling.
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

Codebook version: 1.2.0. Source commit before this training addition: `d7cf66ceb1bfdc6cf25ad1c96044efcd3e5f9989`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.
