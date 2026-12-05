"""Train the selected Neurologist model and export results and the k curve."""

import os

for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_key, "1")

import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import subprocess
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
GROUPS = [
    ("age", ["age_band_code"], 1 / 3),
    ("sex", ["sex__male", "sex__female"], 1 / math.sqrt(2)),
    ("balance12", ["balance12"], 1.0),
    ("stroke_dx", ["stroke_dx"], 1.0),
]
FEATURES = [column for _, columns, _ in GROUPS for column in columns]
FACTORS = np.array([factor for _, columns, factor in GROUPS for _ in columns])


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def make_scaler():
    return ColumnTransformer(
        [(name, "passthrough", columns) for name, columns, _ in GROUPS],
        transformer_weights={name: factor for name, _, factor in GROUPS},
        remainder="drop", sparse_threshold=0, verbose_feature_names_out=False,
    )


def estimator(k, seed, config):
    return KMeans(
        n_clusters=k, init="k-means++", n_init=config["n_init"],
        max_iter=config["max_iter"], tol=config["tol"],
        algorithm="lloyd", random_state=seed,
    )


def plot_k_curve(metrics, selected_k):
    """Plot comparable RMS spread rather than raw sums for unequal split sizes."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11,
        "axes.spines.top": False, "axes.spines.right": False,
        "figure.facecolor": "white", "savefig.facecolor": "white",
    })
    fig, ax = plt.subplots(figsize=(9.6, 5.5), layout="constrained")
    train_n, test_n = int(metrics.iloc[0]["train_rows"]), int(metrics.iloc[0]["test_rows"])
    ax.plot(metrics["k"], metrics["train_rms_distance"], "o-", color="#14667A",
            linewidth=2.4, markersize=6, markerfacecolor="white",
            label=f"Training: {train_n:,} records (70%)")
    ax.plot(metrics["k"], metrics["test_rms_distance"], "x--", color="#C66A33",
            linewidth=1.8, markersize=7, label=f"Holdout: {test_n:,} records (30%)")
    ax.axvline(selected_k, color="#637383", linestyle=":", linewidth=1.6,
               label=f"k={selected_k}: selected model")
    ax.set(title="Neurologist: K-means elbow curve", xlabel="Number of clusters (k)",
           ylabel="RMS distance to assigned centroid\n(across all five scaled columns)",
           xticks=metrics["k"], xlim=(0.7, 10.3), ylim=(0, None))
    ax.grid(axis="y", alpha=0.18)
    ax.legend(frameon=False, loc="upper right")
    fig.get_layout_engine().set(rect=(0, 0.075, 1, 0.925))
    fig.text(0.5, 0.015,
             "Lower RMS = tighter groups. The curve alone does not establish the best k or clinical usefulness.",
             ha="center", fontsize=9, color="#52616C")
    fig.savefig(ROOT / "results/k_curve.png", dpi=200)
    svg = ROOT / "results/k_curve.svg"
    fig.savefig(svg)
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    plt.close(fig)


def documentation(summary, profiles):
    selected = summary["selected_k_metrics"]
    k = summary["selected_k"]
    comparison = summary["comparison_to_k4"]
    cluster_names = [f"C{int(cluster)}" for cluster in profiles["cluster_id"]]
    lines = [
        f"# Neurologist model - k={k}", "",
        "A K-means baseline that groups similar diabetes-care survey profiles using four measurements and five coded columns.", "",
        f"Training records: **{summary['training_rows']:,}**; holdout: **{summary['test_rows']:,}**; all assigned records: **{summary['all_rows']:,}**.", "",
        f"The settings follow the Audiologist baseline: fixed scaling that balances each original field's maximum squared distance, a shuffled 70/30 split, seed 2026, and 100 initializations. {k} clusters are selected following the improvement over k=4; they are not claimed to be clinically validated risk levels.", "",
        "## Fit diagnostics", "",
        f"- Training RMS distance: **{selected['train_rms_distance']:.4f}**.",
        f"- Holdout RMS distance: **{selected['test_rms_distance']:.4f}**.",
        f"- Holdout RMS reduction versus k=1: **{summary['test_rms_reduction_vs_k1']:.1%}**.",
        f"- Holdout silhouette on a fixed sample of 2,000 records: **{selected['test_sample_silhouette']:.4f}**.",
        f"- Minimum initialization ARI across four additional seeds: **{summary['minimum_initialization_ari']:.4f}**.", "",
        f"Compared with k=4, holdout RMS falls from **{comparison['test_rms_k4']:.4f}** to **{selected['test_rms_distance']:.4f}**, a **{comparison['relative_test_rms_reduction']:.1%}** reduction. The sampled holdout silhouette changes from **{comparison['silhouette_k4']:.4f}** to **{selected['test_sample_silhouette']:.4f}**. The comparison uses identical preprocessing, record splits and fitting settings.", "",
        "Candidate k=1-10 results are saved in `results/k_metrics.csv`; initialization checks reuse the same training records and do not establish resampling or temporal stability.", "",
        "![Training and holdout k curve](results/k_curve.png)", "",
        f"The y-axis is RMS distance to the assigned training centroid, using all five scaled columns. RMS is the square root of mean squared Euclidean distance per record; it is comparable across unequal train/holdout sample sizes. The vertical line marks the selected k={k}. Exact SSE and RMS values are both saved in the metrics CSV.", "",
        "| Baseline diagnostic | Result |", "| --- | --- |",
    ]
    lines += [f"| {name} | {'Pass' if passed else 'Needs review'} |"
              for name, passed in summary["retention_checks"].items()]
    lines += [
        "", "These thresholds are project heuristics, not statistical significance tests or clinical validation.", "",
        "## Means of every model input", "",
        f"Unscaled coded means across all assigned records, including holdout members. These can differ slightly from the fitted centroids, which use training members only. C1-C{k} are arbitrary identifiers and do not correspond to the previous k=4 labels.", "",
        "| Measurement | " + " | ".join(cluster_names) + " |",
        "| --- | " + " | ".join(["---:"] * k) + " |",
        "| Records | " + " | ".join(f"{int(n):,}" for n in profiles["member_count"]) + " |",
    ]
    for feature in FEATURES:
        lines.append("| " + feature + " | " + " | ".join(
            f"{value:.6f}" for value in profiles[f"mean_{feature}"]) + " |")
    lines += [
        "", "One-hot and binary means are proportions. Age is an ordered category-code average rather than an exact age. Balance/dizziness means selected symptoms in the past 12 months; stroke means an ever-reported diagnosis. These are descriptive profiles rather than neurological severity levels.", "",
        "Age: 0=20-39, 1=40-59, 2=60-79, 3=80+. Balance/dizziness and stroke-history flags: 0=No, 1=Yes.", "",
        "## Saved files", "",
        "- `SCALING.md`: exact field weights and input definitions.",
        "- `training_config.json` / `train_model.py`: reproducible training settings and code.",
        "- `model/neurologist_pipeline.joblib`: fitted scaling and K-means pipeline.",
        "- `model/neurologist_model.json`: portable centers, frozen encoding definitions and scaling.",
        "- `model/centroids_coded.csv` / `centroids_scaled.csv`: training centers in each coordinate system.",
        "- `results/cluster_profiles.csv`: counts, split counts and means for every coded input.",
        "- `results/cluster_category_rates.csv`: proportions of every source answer, including zero-count categories.",
        "- `results/summary.json`, `k_metrics.csv`, `initialization_stability.csv`, `source_split_counts.csv`: provenance and diagnostics.",
        "- `work_data/record_assignments.csv`: every source record, split, cluster and distance; generated locally and excluded from version control.",
        "- `work_data/train_scaled.csv` / `test_scaled.csv`: transformed feature rows; generated locally and excluded from version control.",
        "- `predict.py`: standalone prediction from answers or coded features using only the Python standard library.", "",
        "## Reproduce", "", "```bash",
        "python -m pip install -r requirements.txt", "python train_model.py",
        "python -m unittest discover -s tests -v", "python predict.py --example", "```", "",
        "All four inputs are required. Unknown answers remain missing and raise an explicit error; they are never converted to No. The portable artifact includes the encoding definitions used during training.", "",
        "## Source comparability", "",
        f"All supplied records are retained, including **{summary['comparability_counts']['B_relative_judgment']:,}** B_relative_judgment rows out of **{summary['all_rows']:,}**. These include broader dizziness/vertigo/lightheadedness or falling screens and different source age eligibility. The balance flag is therefore not one uniform symptom instrument across all records. Source, year and comparability are metadata, not model inputs.", "",
        "`results/source_comparability_by_cluster.csv` preserves counts and within-cluster shares by survey, year and comparability grade. These are descriptive source checks rather than validation of question equivalence.", "",
        "Every source row is equally weighted; survey weights are not included. Identical feature profiles can appear in both train and holdout splits, so these diagnostics do not measure generalization to entirely new profile combinations.", "",
        f"Codebook version: {summary['codebook_version']}. Source commit before this training addition: `{summary['source_commit']}`. Original and coded input files are preserved. The k curve is generated as a standalone image; no website is changed.", "",
    ]
    (ROOT / "README.md").write_text("\n".join(lines))


def main():
    started = time.perf_counter()
    config = json.loads((ROOT / "training_config.json").read_text())
    book = json.loads((REPO / "master_codebook.json").read_text())
    if book["codebook_version"] != config["codebook_version"]:
        raise ValueError("Training requires the configured codebook version")
    for name in ("model", "work_data", "results"):
        (ROOT / name).mkdir(exist_ok=True)
    source_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    raw_path = ROOT / "NEURO_revised_panel.csv"
    coded_path = ROOT / "NEURO_coded_panel.csv"
    source_hashes = {path.name: digest(path) for path in (raw_path, coded_path)}
    raw, coded = pd.read_csv(raw_path), pd.read_csv(coded_path)
    if coded.columns.tolist() != ["source_record_id", *FEATURES] or coded.isna().any().any():
        raise ValueError("Unexpected coded columns or missing values")
    if not coded["source_record_id"].is_unique or not raw["source_record_id"].equals(coded["source_record_id"]):
        raise ValueError("Source record IDs must be unique and aligned")
    X = coded[FEATURES]
    train_idx, test_idx = train_test_split(
        np.arange(len(X)), test_size=config["test_fraction"], random_state=config["random_state"])
    scaler = make_scaler().fit(X.iloc[train_idx])
    if scaler.get_feature_names_out().tolist() != FEATURES:
        raise ValueError("Scaler changed the feature order")
    scaled = scaler.transform(X)
    if not np.isfinite(scaled).all():
        raise ValueError("Non-finite model inputs")
    np.testing.assert_allclose(scaled, X.to_numpy() * FACTORS, rtol=0, atol=1e-15)
    models, metric_rows = {}, []
    with threadpool_limits(limits=config["thread_limit"]):
        for k in config["candidate_ks"]:
            fit_start = time.perf_counter()
            model = estimator(k, config["random_state"], config).fit(scaled[train_idx])
            train_dist = model.transform(scaled[train_idx]).min(axis=1)
            test_dist = model.transform(scaled[test_idx]).min(axis=1)
            test_labels = model.predict(scaled[test_idx])
            score = float(silhouette_score(
                scaled[test_idx], test_labels,
                sample_size=min(config["silhouette_sample_size"], len(test_idx)),
                random_state=config["random_state"],
            )) if k > 1 else None
            metric_rows.append({
                "k": k, "train_rows": len(train_idx), "test_rows": len(test_idx),
                "train_sse": float(np.sum(train_dist ** 2)),
                "test_sse": float(np.sum(test_dist ** 2)),
                "train_rms_distance": float(np.sqrt(np.mean(train_dist ** 2))),
                "test_rms_distance": float(np.sqrt(np.mean(test_dist ** 2))),
                "test_sample_silhouette": score, "iterations": int(model.n_iter_),
                "fit_seconds": time.perf_counter() - fit_start,
            })
            models[k] = model
            print(f"k={k}: holdout RMS={metric_rows[-1]['test_rms_distance']:.4f}; silhouette={score}", flush=True)
        selected = models[config["preferred_k"]]
        reference = selected.predict(scaled[test_idx])
        stability = []
        for seed in config["initialization_check_seeds"]:
            alternative = estimator(config["preferred_k"], seed, config).fit(scaled[train_idx])
            stability.append({
                "seed": seed,
                "adjusted_rand_index": float(adjusted_rand_score(reference, alternative.predict(scaled[test_idx]))),
                "train_inertia": float(alternative.inertia_),
            })
    labels = selected.predict(scaled)
    selected_row = next(row for row in metric_rows if row["k"] == config["preferred_k"])
    baseline = next(row for row in metric_rows if row["k"] == 1)
    reduction = 1 - selected_row["test_rms_distance"] / baseline["test_rms_distance"]
    train_counts = np.bincount(labels[train_idx], minlength=config["preferred_k"])
    test_counts = np.bincount(reference, minlength=config["preferred_k"])
    if np.any(train_counts == 0) or np.any(test_counts == 0):
        raise RuntimeError("All selected clusters must have training and holdout members")
    minimum_ari = min(row["adjusted_rand_index"] for row in stability)
    limits = config["retention_checks"]
    checks = {
        "all_selected_clusters_present_in_train_and_test": bool(np.all(train_counts > 0) and np.all(test_counts > 0)),
        "each_training_cluster_at_least_2_percent": bool(train_counts.min() / len(train_idx) >= limits["minimum_cluster_share"]),
        "holdout_rms_reduction_at_least_15_percent": bool(reduction >= limits["minimum_test_rms_reduction_vs_k1"]),
        "train_test_rms_gap_within_10_percent": bool(abs(selected_row["test_rms_distance"] / selected_row["train_rms_distance"] - 1) <= limits["maximum_absolute_relative_test_train_rms_gap"]),
        "initialization_ari_at_least_0_9": bool(minimum_ari >= limits["minimum_initialization_ari"]),
        "holdout_sample_silhouette_at_least_0_2": bool(selected_row["test_sample_silhouette"] >= limits["minimum_test_sample_silhouette"]),
        "fit_stopped_before_iteration_limit": bool(selected.n_iter_ < config["max_iter"]),
    }
    split = np.full(len(X), "train", dtype=object)
    split[test_idx] = "test"
    assignments = pd.DataFrame({
        "data_row": np.arange(1, len(X) + 1), "source_record_id": coded["source_record_id"],
        "split": split, "cluster_id": labels + 1,
        "distance_to_centroid": selected.transform(scaled).min(axis=1),
    })
    assignments.to_csv(ROOT / "work_data/record_assignments.csv", index=False)
    for name, indices in (("train", train_idx), ("test", test_idx)):
        export = pd.DataFrame(scaled[indices], columns=FEATURES)
        export.insert(0, "source_record_id", coded.iloc[indices]["source_record_id"].to_numpy())
        export.to_csv(ROOT / f"work_data/{name}_scaled.csv", index=False)
    profiles, category_rates = [], []
    for cluster in range(config["preferred_k"]):
        mask = labels == cluster
        members, n = X.loc[mask], int(mask.sum())
        profile = {
            "cluster_id": cluster + 1, "member_count": n, "member_share": n / len(X),
            "train_members": int(mask[train_idx].sum()), "test_members": int(mask[test_idx].sum()),
        }
        profile.update({f"mean_{column}": float(members[column].mean()) for column in FEATURES})
        profiles.append(profile)
        for field in book["specialists"]["NEURO"]["input_fields"]:
            counts = raw.loc[mask, field].value_counts()
            for value in sorted(raw[field].unique()):
                count = int(counts.get(value, 0))
                category_rates.append({"cluster_id": cluster + 1, "field": field,
                                       "category": value, "count": count, "share": count / n})
    profiles = pd.DataFrame(profiles)
    profiles.to_csv(ROOT / "results/cluster_profiles.csv", index=False)
    pd.DataFrame(category_rates).to_csv(ROOT / "results/cluster_category_rates.csv", index=False)
    pd.DataFrame(metric_rows).to_csv(ROOT / "results/k_metrics.csv", index=False)
    pd.DataFrame(stability).to_csv(ROOT / "results/initialization_stability.csv", index=False)
    source_mix = raw[["source", "source_year"]].copy()
    source_mix["split"] = split
    source_mix.groupby(["source", "source_year", "split"]).size().reset_index(name="rows").to_csv(
        ROOT / "results/source_split_counts.csv", index=False)
    comparability = raw[["source", "source_year", "comparability_grade"]].copy()
    comparability["cluster_id"] = labels + 1
    comparability = comparability.groupby(
        ["cluster_id", "source", "source_year", "comparability_grade"]
    ).size().reset_index(name="rows")
    comparability["within_cluster_share"] = comparability["rows"] / comparability.groupby(
        "cluster_id")["rows"].transform("sum")
    comparability.to_csv(ROOT / "results/source_comparability_by_cluster.csv", index=False)
    for name, centers in (("scaled", selected.cluster_centers_), ("coded", selected.cluster_centers_ / FACTORS)):
        export = pd.DataFrame(centers, columns=FEATURES)
        export.insert(0, "cluster_id", np.arange(1, config["preferred_k"] + 1))
        export.to_csv(ROOT / f"model/centroids_{name}.csv", index=False)
    pipeline = Pipeline([("scaling", scaler), ("kmeans", selected)])
    joblib.dump(pipeline, ROOT / "model/neurologist_pipeline.joblib", compress=3)
    artifact = {
        "model_type": "KMeans", "specialist": "NEURO", "model_version": config["model_version"],
        "codebook_version": book["codebook_version"], "k": config["preferred_k"], "cluster_id_offset": 1,
        "feature_order": FEATURES, "scaling_multipliers": FACTORS.tolist(),
        "centroids_scaled": selected.cluster_centers_.tolist(),
        "input_fields": book["specialists"]["NEURO"]["input_fields"],
        "encoding_fields": {name: book["fields"][name] for name in book["specialists"]["NEURO"]["input_fields"]},
        "missing_policy": book["missing_policy"], "binary_input_codes": book["binary_input_codes"],
        "source_commit": source_commit, "source_sha256": source_hashes,
        "source_codebook_sha256": digest(REPO / "master_codebook.json"),
        "training_rows": len(train_idx), "test_rows": len(test_idx), "random_state": config["random_state"],
    }
    write_json(ROOT / "model/neurologist_model.json", artifact)
    k4 = next(row for row in metric_rows if row["k"] == 4)
    summary = {
        "model_version": config["model_version"], "codebook_version": book["codebook_version"],
        "selected_k": config["preferred_k"], "all_rows": len(X), "training_rows": len(train_idx),
        "test_rows": len(test_idx), "numeric_features": len(FEATURES),
        "original_measurements": len(GROUPS), "unique_input_profiles": len(np.unique(scaled, axis=0)),
        "comparability_counts": {str(name): int(count) for name, count in raw["comparability_grade"].value_counts().items()},
        "feature_order": FEATURES, "source_commit": source_commit, "source_sha256": source_hashes,
        "source_codebook_sha256": artifact["source_codebook_sha256"], "config": config,
        "selected_k_metrics": {key: value for key, value in selected_row.items() if key != "fit_seconds"},
        "test_rms_reduction_vs_k1": reduction, "minimum_initialization_ari": minimum_ari,
        "retention_checks": checks, "retained_selected_k": True, "review_required": not all(checks.values()),
        "comparison_to_k4": {
            "test_rms_k4": k4["test_rms_distance"],
            "relative_test_rms_reduction": 1 - selected_row["test_rms_distance"] / k4["test_rms_distance"],
            "silhouette_k4": k4["test_sample_silhouette"],
        },
        "original_files_unchanged": True, "graphs_generated": True,
        "timing_seconds": time.perf_counter() - started,
        "environment": {name: importlib.metadata.version(name) for name in (
            "numpy", "pandas", "scikit-learn", "joblib", "threadpoolctl", "matplotlib")},
    }
    for path in (raw_path, coded_path):
        if digest(path) != source_hashes[path.name]:
            raise RuntimeError("Input data changed during training")
    write_json(ROOT / "results/summary.json", summary)
    plot_k_curve(pd.DataFrame(metric_rows), config["preferred_k"])
    documentation(summary, profiles)
    print(json.dumps({"kept_k": config["preferred_k"], "checks": checks,
                      "profiles": profiles.to_dict(orient="records"),
                      "seconds": summary["timing_seconds"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
