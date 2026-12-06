"""Check source preservation, encoding, exported predictions, means and k metrics."""

import os

for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_key, "1")

import hashlib
import json
from pathlib import Path
import sys
import unittest

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from predict import encode_answers, predict, predict_coded

sys.path.insert(0, str(ROOT.parent))
from prepare_coded_data import encode_record, model_columns


class RegisteredDietitianModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.artifact = json.loads((ROOT / "model/registered_dietitian_model.json").read_text())
        cls.summary = json.loads((ROOT / "results/summary.json").read_text())
        cls.pipeline = joblib.load(ROOT / "model/registered_dietitian_pipeline.joblib")
        cls.coded = pd.read_csv(ROOT / "RD_coded_panel.csv")
        cls.raw = pd.read_csv(ROOT / "RD_revised_panel.csv")
        cls.assignments = pd.read_csv(ROOT / "work_data/record_assignments.csv")
        cls.features = cls.artifact["feature_order"]

    def test_inputs_and_master_codebook_remain_unchanged(self):
        for name, expected in self.artifact["source_sha256"].items():
            with (ROOT / name).open("rb") as source:
                self.assertEqual(hashlib.file_digest(source, "sha256").hexdigest(), expected)
        with (ROOT.parent / "master_codebook.json").open("rb") as source:
            self.assertEqual(hashlib.file_digest(source, "sha256").hexdigest(),
                             self.artifact["source_codebook_sha256"])
        self.assertEqual(self.features, model_columns("RD"))
        self.assertEqual(self.coded.columns.tolist(), ["source_record_id", *self.features])

    def test_split_is_disjoint_and_preserves_all_source_records(self):
        assignments = self.assignments
        self.assertEqual(assignments["source_record_id"].tolist(), self.coded["source_record_id"].tolist())
        self.assertEqual(self.raw["source_record_id"].tolist(), self.coded["source_record_id"].tolist())
        train = set(assignments.loc[assignments["split"] == "train", "source_record_id"])
        test = set(assignments.loc[assignments["split"] == "test", "source_record_id"])
        self.assertFalse(train & test)
        self.assertEqual((len(train), len(test), len(train | test)), (31091, 13326, 44417))
        self.assertEqual(sorted(assignments["cluster_id"].unique()), list(range(1, 8)))

    def test_selected_model_and_all_exports_have_seven_clusters(self):
        self.assertEqual(self.artifact["k"], 7)
        self.assertEqual(self.summary["selected_k"], 7)
        self.assertEqual(self.pipeline["kmeans"].n_clusters, 7)
        self.assertEqual(len(self.artifact["centroids_scaled"]), 7)
        for name in ("coded", "scaled"):
            centers = pd.read_csv(ROOT / f"model/centroids_{name}.csv")
            self.assertEqual(centers["cluster_id"].tolist(), list(range(1, 8)))

    def test_maximum_distance_is_balanced_across_six_original_fields(self):
        base = np.array([0, 1, 0, 0, 0, 0, 0], dtype=float)
        alternatives = []
        for indices, values in [([0], [3]), ([1, 2], [0, 1]), ([3], [3]),
                                ([4], [1]), ([5], [1]), ([6], [1])]:
            row = base.copy()
            row[indices] = values
            alternatives.append(row)
        scaled = self.pipeline["scaling"].transform(pd.DataFrame([base, *alternatives], columns=self.features))
        np.testing.assert_allclose(np.sum((scaled[1:] - scaled[0]) ** 2, axis=1), 1, atol=1e-14)

    def test_portable_encoding_matches_master_codebook_for_every_profile(self):
        fields = self.artifact["input_fields"]
        for values in self.raw[fields].drop_duplicates().to_dict(orient="records"):
            expected = encode_record("RD", values)
            self.assertEqual(encode_answers(values, self.artifact), [expected[name] for name in self.features])

    def test_portable_predictions_match_pipeline_for_every_observed_profile(self):
        unique = self.coded[self.features].drop_duplicates()
        portable = [predict_coded(row, self.artifact) for row in unique.to_numpy()]
        np.testing.assert_array_equal([row["cluster_id"] for row in portable], self.pipeline.predict(unique) + 1)
        np.testing.assert_allclose([row["distance_to_centroid"] for row in portable],
                                   self.pipeline.transform(unique).min(axis=1), atol=1e-12, rtol=0)
        np.testing.assert_array_equal(self.pipeline.predict(self.coded[self.features]) + 1,
                                      self.assignments["cluster_id"])

    def test_saved_cluster_means_and_category_rates_match_assigned_records(self):
        profiles = pd.read_csv(ROOT / "results/cluster_profiles.csv").set_index("cluster_id")
        joined = self.coded.merge(self.assignments[["source_record_id", "cluster_id"]],
                                 on="source_record_id", validate="one_to_one")
        means = joined.groupby("cluster_id")[self.features].mean()
        np.testing.assert_allclose(profiles[[f"mean_{feature}" for feature in self.features]], means,
                                   atol=1e-14, rtol=0)
        np.testing.assert_array_equal(profiles["member_count"], joined.groupby("cluster_id").size())
        raw = self.raw.merge(self.assignments[["source_record_id", "cluster_id"]],
                             on="source_record_id", validate="one_to_one")
        rates = pd.read_csv(ROOT / "results/cluster_category_rates.csv")
        for row in rates.itertuples():
            observed = raw.loc[raw["cluster_id"] == row.cluster_id, row.field]
            count = int((observed.astype(str) == row.category).sum())
            self.assertEqual(row.count, count)
            self.assertAlmostEqual(row.share, count / len(observed))

    def test_scaled_work_rows_training_centroids_and_rms_match_pipeline(self):
        lookup = self.coded.set_index("source_record_id")
        for split in ("train", "test"):
            work = pd.read_csv(ROOT / f"work_data/{split}_scaled.csv")
            X = lookup.loc[work["source_record_id"], self.features]
            np.testing.assert_allclose(work.drop(columns="source_record_id"),
                                       self.pipeline["scaling"].transform(X), atol=1e-14, rtol=0)
            rms = np.sqrt(np.mean(self.pipeline.transform(X).min(axis=1) ** 2))
            self.assertAlmostEqual(rms, self.summary["selected_k_metrics"][f"{split}_rms_distance"])
        train = self.coded[self.features].loc[self.assignments["split"] == "train"].copy()
        train["cluster_id"] = self.assignments.loc[self.assignments["split"] == "train", "cluster_id"]
        centers = pd.read_csv(ROOT / "model/centroids_coded.csv").set_index("cluster_id")
        np.testing.assert_allclose(centers, train.groupby("cluster_id")[self.features].mean(),
                                   atol=1e-10, rtol=0)

    def test_k_curve_metrics_are_comparable_and_match_selected_model(self):
        metrics = pd.read_csv(ROOT / "results/k_metrics.csv")
        self.assertEqual(metrics["k"].tolist(), list(range(1, 11)))
        np.testing.assert_allclose(metrics["train_rms_distance"] ** 2,
                                   metrics["train_sse"] / metrics["train_rows"], atol=1e-14)
        np.testing.assert_allclose(metrics["test_rms_distance"] ** 2,
                                   metrics["test_sse"] / metrics["test_rows"], atol=1e-14)
        selected = metrics.loc[metrics["k"] == 7].iloc[0]
        self.assertAlmostEqual(selected["test_rms_distance"],
                               self.summary["selected_k_metrics"]["test_rms_distance"])
        reduction = 1 - selected["test_rms_distance"] / metrics.iloc[0]["test_rms_distance"]
        self.assertAlmostEqual(reduction, self.summary["test_rms_reduction_vs_k1"])
        k4 = metrics.loc[metrics["k"] == 4].iloc[0]
        improvement = 1 - selected["test_rms_distance"] / k4["test_rms_distance"]
        self.assertAlmostEqual(improvement, self.summary["comparison_to_k4"]["relative_test_rms_reduction"])

    def test_actual_measurements_preserve_frequency_and_exercise_direction(self):
        values = {"age": 53, "sex": "Female", "height": 175, "weight": 84,
                  "exercise30": "Yes", "fruit_daily": "No", "veg_daily": "Yes"}
        vector = encode_answers(values, self.artifact)
        self.assertEqual(vector, [1, 0, 1, 2, 1, 0, 1])
        expected = int(self.pipeline.predict(pd.DataFrame([vector], columns=self.features))[0]) + 1
        self.assertEqual(predict(values)["cluster_id"], expected)
        self.assertEqual(encode_answers({**values, "exercise30": "No"}, self.artifact)[4], 0)
        self.assertEqual(encode_answers({**values, "fruit_daily": "Yes"}, self.artifact)[5], 1)
        self.assertEqual(encode_answers({**values, "veg_daily": "No"}, self.artifact)[6], 0)

    def test_missing_and_invalid_answers_are_rejected(self):
        answers = {"age_band": "40-59", "sex": "female", "bmi_cat": "overweight",
                   "exercise30": "Yes", "fruit_daily": "No", "veg_daily": "Yes"}
        for field in self.artifact["input_fields"]:
            with self.subTest(missing=field):
                with self.assertRaisesRegex(ValueError, f"missing: {field}"):
                    encode_answers({**answers, field: "Not sure"}, self.artifact)
        for field, index in (("exercise30", 4), ("fruit_daily", 5), ("veg_daily", 6)):
            vector = encode_answers(answers, self.artifact)
            vector[index] = 2
            with self.assertRaisesRegex(ValueError, f"{field}: invalid"):
                predict_coded(vector, self.artifact)
        vector = encode_answers(answers, self.artifact)
        vector[1:3] = [0, 0]
        with self.assertRaisesRegex(ValueError, "sex: invalid one-hot"):
            predict_coded(vector, self.artifact)
        answers["sex"] = "Prefer not to answer"
        with self.assertRaisesRegex(ValueError, "missing: sex"):
            encode_answers(answers, self.artifact)
        answers["sex"] = "female"
        answers["pregnant"] = True
        with self.assertRaisesRegex(ValueError, "missing: bmi_cat"):
            encode_answers(answers, self.artifact)


if __name__ == "__main__":
    unittest.main()
