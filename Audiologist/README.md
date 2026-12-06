# Audiologist model - k=4

A fitted K-means model for grouping similar diabetes-care input profiles. Hearing trouble is an input; the model returns a cluster ID, not a fitted clinical-priority score.

The portable JSON includes the shared integration metadata: `specialist: HEAR` and `source_codebook_sha256`. These identify the specialist and verify its frozen input coding.

**Kept k=4 as requested.** Training rows: 14,505; holdout rows: 6,217; all 20,722 source records have assignments.

## Results

- Holdout RMS distance: **0.6451**; training RMS: **0.6449**.
- Holdout RMS reduction versus k=1: **31.7%**.
- Holdout silhouette on a fixed random sample of 2,000 rows: **0.3789**.
- Minimum adjusted Rand index across four other initialization seeds: **1.0000** (1 means identical assignments, allowing label renaming).

The elbow does not uniquely select four clusters. Larger k values continue to reduce spread and can improve silhouette. Four is retained as a compact segmentation because the size, holdout-fit and initialization checks below pass. It is not claimed to be the metric-optimal k.

| Practical k=4 retention check | Result |
| --- | --- |
| all_four_clusters_present_in_train_and_test | Pass |
| each_training_cluster_at_least_2_percent | Pass |
| holdout_rms_reduction_at_least_15_percent | Pass |
| train_test_rms_gap_within_10_percent | Pass |
| initialization_ari_at_least_0_9 | Pass |
| holdout_sample_silhouette_at_least_0_2 | Pass |
| fit_stopped_before_iteration_limit | Pass |

These are documented project heuristics, not statistical significance tests or clinical validation thresholds. Initialization checks reuse the same training sample; they do not establish resampling or temporal stability.

Fits use 100 initializations each, seed 2026, and tolerance 1e-06. The fit settings are saved in training_config.json.

## Cluster profiles

These summaries use all records assigned by the saved training model. C1-C4 are arbitrary IDs, not a risk ranking.

| Cluster | Members | Share | Female | Never smoker | Former smoker | Current smoker | Hearing trouble |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C1 | 6,211 | 30.0% | 0.0% | 46.3% | 37.1% | 16.6% | 0.0% |
| C2 | 2,952 | 14.2% | 100.0% | 56.1% | 29.9% | 14.0% | 100.0% |
| C3 | 3,607 | 17.4% | 0.0% | 35.7% | 49.7% | 14.6% | 100.0% |
| C4 | 7,952 | 38.4% | 100.0% | 61.1% | 24.5% | 14.4% | 0.0% |

**Interpretation limit:** the four clusters coincide exactly with the four combinations of survey-recorded sex and reported hearing trouble in all observed rows. Age, BMI and smoking vary within those groups; under this weighting they do not change the existing-record assignments. This is a compact baseline profile segmentation, not four hearing-risk levels. See `results/sex_hearing_cross_table.csv`.

Age/BMI group means are reported as category codes rather than converted into invented exact ages or BMI.

## Graphics

![Elbow / spread comparison](results/elbow_plot.png)

The vertical line marks k=4. Both curves use RMS distance across all eight scaled columns, so training and test curves can be compared despite different row counts.

![Cluster profiles](results/cluster_profiles.png)

[Optional 2D cluster view](results/cluster_scatter.png): PCA is used only for display; clustering still uses all eight columns.

## Files

| Path | Contents |
| --- | --- |
| `HEAR_revised_panel.csv` / `HEAR_coded_panel.csv` | Preserved original and approved coded input data. |
| `SCALING.md` | Exact factors, feature weights, examples and missing-input behavior. |
| `training_config.json` / `train_model.py` | Reproducible parameters and training script. |
| `model/audiologist_pipeline.joblib` | Fitted scikit-learn scaling + K-means pipeline. |
| `model/audiologist_model.json` | Portable centers, feature order, scaling and frozen answer mappings. |
| `model/centroids_scaled.csv` / `centroids_coded.csv` | Training centroids in model space and original coded units. |
| `work_data/train_scaled.csv` / `test_scaled.csv` | Actual transformed rows with record IDs; IDs are not features. |
| `work_data/record_assignments.csv` | Every original row, split, assigned cluster and Euclidean distance. |
| `results/k_metrics.csv` / `summary.json` | Fit comparison, decision checks, source hashes and environment. |
| `results/initialization_stability.csv` | Seed checks at fixed k=4. |
| `results/cluster_profiles.csv` / `cluster_category_rates.csv` | Member summaries and all category proportions. |
| `results/source_split_counts.csv` | Source-year composition of the random split. |
| `tests/test_model.py` | Scaling, split, mapping and export checks. |

## Reproduce

From this folder, with Python 3.11+:

```bash
python -m pip install -r requirements.txt
python train_model.py
python -m unittest discover -s tests -v
python predict.py --example
```

The split is shuffled 70/30 by source record ID, seed 2026. Models fit only the training rows. The holdout is used for diagnostics; the exported model is not refitted on the full dataset. Duplicate feature profiles may legitimately occur in both splits, so this is not a test of performance on entirely unseen profile combinations.

Each source row has equal weight. Survey sampling weights are not included in the supplied panel or used in this model; cluster shares describe these source records, not population prevalence.

All five inputs are required for prediction in this first version. Not sure remains missing and produces an explicit incomplete-input error; it is never converted to No.

Frozen coding version: 1.2.0. Source commit before this training addition: `2be398bf79b8a10f753a154fd20e3b085aa23613`. Training and input files are local to the Audiologist folder; no other specialist model is trained.
