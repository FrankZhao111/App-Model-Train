# Neurologist model - k=6

A K-means baseline that groups similar diabetes-care survey profiles using four measurements and five coded columns.

Training records: **7,427**; holdout: **3,183**; all assigned records: **10,610**.

The settings follow the Audiologist baseline: fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 100 initializations. 6 clusters are selected following the improvement over k=4; they are not claimed to be clinically validated risk levels.

## Fit diagnostics

- Training RMS distance: **0.2902**.
- Holdout RMS distance: **0.2875**.
- Holdout RMS reduction versus k=1: **63.5%**.
- Holdout silhouette on a fixed sample of 2,000 records: **0.7328**.
- Minimum initialization ARI across four additional seeds: **1.0000**.

Compared with k=4, holdout RMS falls from **0.3860** to **0.2875**, a **25.5%** reduction. The sampled holdout silhouette changes from **0.6626** to **0.7328**. The comparison uses identical preprocessing, record splits and fitting settings.

Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.

![Training and holdout k curve](results/k_curve.png)

The y-axis is RMS distance to the assigned training centroid, using all five scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k=6. Exact SSE and RMS values are both saved in the metrics CSV.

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
| Records | 1,767 | 3,267 | 548 | 3,232 | 1,252 | 544 |
| age_band_code | 1.712507 | 1.651056 | 1.925182 | 1.653465 | 1.762780 | 1.961397 |
| sex__male | 0.000000 | 1.000000 | 0.436131 | 0.000000 | 1.000000 | 0.500000 |
| sex__female | 1.000000 | 0.000000 | 0.563869 | 1.000000 | 0.000000 | 0.500000 |
| balance12 | 1.000000 | 0.000000 | 1.000000 | 0.000000 | 1.000000 | 0.000000 |
| stroke_dx | 0.000000 | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 1.000000 |

One-hot and binary means are proportions. Age is an ordered category-code average rather than an exact age. Balance/dizziness means selected symptoms in the past 12 months; stroke means an ever-reported diagnosis. These are descriptive profiles rather than neurological severity levels.

Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. Balance/dizziness and stroke-history flags: 0=No, 1=Yes.

## Saved files

- `SCALING.md`: exact field weights and input definitions.
- `training_config.json` / `train_model.py`: reproducible training settings and code.
- `model/neurologist_pipeline.joblib`: fitted scaling and K-means pipeline.
- `model/neurologist_model.json`: portable centers, frozen encoding definitions and scaling.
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

All four inputs are required. Unknown answers remain missing and raise an explicit error; they are never converted to No. The portable artifact includes the encoding definitions used during training.

## Source comparability

All supplied records are retained, including **5,290** B_relative_judgment rows out of **10,610**. These include broader dizziness/vertigo/lightheadedness or falling screens and different source age eligibility. The balance flag is therefore not one uniform symptom instrument across all records. Source, year and comparability are metadata, not model inputs.

`results/source_comparability_by_cluster.csv` preserves counts and within-cluster shares by survey, year and comparability grade. These are descriptive source checks rather than validation of question equivalence.

Every source row is equally weighted; survey weights are not included. Identical feature profiles can appear in both train and holdout splits, so these diagnostics do not measure generalization to entirely new profile combinations.

Codebook version: 1.2.0. Source commit before this training addition: `92e66f5c6e3a9afd366cbf30e90921ec998b6268`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.
