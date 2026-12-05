"""Verify source preservation, ordered-step semantics, means and prediction exports."""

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
from prepare_coded_data import encode_record


class DentistModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.artifact = json.loads((ROOT / "model/dentist_model.json").read_text())
        cls.summary = json.loads((ROOT / "results/summary.json").read_text())
        cls.pipeline = joblib.load(ROOT / "model/dentist_pipeline.joblib")
        cls.coded = pd.read_csv(ROOT / "DENT_coded_panel.csv")
        cls.raw = pd.read_csv(ROOT / "DENT_revised_panel.csv")
        cls.assignments = pd.read_csv(ROOT / "work_data/record_assignments.csv")
        cls.features = cls.artifact["feature_order"]

    def test_inputs_and_frozen_codebook_remain_unchanged(self):
        for name, expected in self.artifact["source_sha256"].items():
            with (ROOT / name).open("rb") as source:
                self.assertEqual(hashlib.file_digest(source, "sha256").hexdigest(), expected)
        with (ROOT.parent / "master_codebook.json").open("rb") as source:
            self.assertEqual(hashlib.file_digest(source, "sha256").hexdigest(),
                             self.artifact["source_codebook_sha256"])

    def test_split_is_disjoint_and_preserves_all_source_records(self):
        assignments = self.assignments
        self.assertEqual(assignments["source_record_id"].tolist(), self.coded["source_record_id"].tolist())
        self.assertEqual(self.raw["source_record_id"].tolist(), self.coded["source_record_id"].tolist())
        train = set(assignments.loc[assignments["split"] == "train", "source_record_id"])
        test = set(assignments.loc[assignments["split"] == "test", "source_record_id"])
        self.assertFalse(train & test)
        self.assertEqual((len(train), len(test), len(train | test)), (34980, 14992, 49972))

    def test_maximum_distance_is_balanced_across_six_original_fields(self):
        base = np.array([0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0], dtype=float)
        alternatives = []
        for indices, values in [([0], [3]), ([1, 2], [0, 1]), ([3], [3]),
                                ([4, 5, 6], [0, 0, 1]), ([7], [3]), ([8, 9, 10], [1, 1, 1])]:
            row = base.copy()
            row[indices] = values
            alternatives.append(row)
        scaled = self.pipeline["scaling"].transform(pd.DataFrame([base, *alternatives], columns=self.features))
        np.testing.assert_allclose(np.sum((scaled[1:] - scaled[0]) ** 2, axis=1), 1, atol=1e-14)

    def test_never_dental_visit_preserves_constant_distance_and_valid_encoding(self):
        base = np.array([1, 1, 0, 2, 1, 0, 0, 1, 0, 0, 0, 0], dtype=float)
        rows = []
        for recency in ([0, 0, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0], [1, 1, 1, 0], [.5, .5, .5, 1]):
            row = base.copy()
            row[8:] = recency
            rows.append(row)
        scaled = self.pipeline["scaling"].transform(pd.DataFrame(rows, columns=self.features))
        np.testing.assert_allclose(np.sum((scaled[:4] - scaled[4]) ** 2, axis=1), 7 / 12, atol=1e-14)
        np.testing.assert_allclose(np.sum(np.diff(scaled[:4], axis=0) ** 2, axis=1), 1 / 3, atol=1e-14)

    def test_portable_answer_encoding_matches_master_codebook_for_every_profile(self):
        fields = self.artifact["input_fields"]
        for values in self.raw[fields].drop_duplicates().to_dict(orient="records"):
            expected = encode_record("DENT", values)
            self.assertEqual(encode_answers(values, self.artifact), [expected[name] for name in self.features])

    def test_portable_predictions_match_pipeline_for_every_observed_profile(self):
        unique = self.coded[self.features].drop_duplicates()
        portable = [predict_coded(row, self.artifact) for row in unique.to_numpy()]
        np.testing.assert_array_equal([row["cluster_id"] for row in portable], self.pipeline.predict(unique) + 1)
        np.testing.assert_allclose([row["distance_to_centroid"] for row in portable],
                                   self.pipeline.transform(unique).min(axis=1), atol=1e-12, rtol=0)
        np.testing.assert_array_equal(self.pipeline.predict(self.coded[self.features]) + 1,
                                      self.assignments["cluster_id"])

    def test_saved_means_and_category_rates_match_all_assigned_records(self):
        profiles = pd.read_csv(ROOT / "results/cluster_profiles.csv").set_index("cluster_id")
        joined = self.coded.merge(self.assignments[["source_record_id", "cluster_id"]],
                                 on="source_record_id", validate="one_to_one")
        means = joined.groupby("cluster_id")[self.features].mean()
        np.testing.assert_allclose(profiles[[f"mean_{feature}" for feature in self.features]], means, atol=1e-14, rtol=0)
        np.testing.assert_array_equal(profiles["member_count"], joined.groupby("cluster_id").size())
        rates = pd.read_csv(ROOT / "results/cluster_category_rates.csv")
        for (cluster, field), group in rates.groupby(["cluster_id", "field"]):
            self.assertEqual(int(group["count"].sum()), int(profiles.loc[cluster, "member_count"]))
            self.assertAlmostEqual(group["share"].sum(), 1)
        never = rates.loc[(rates["field"] == "dental_recency") & (rates["category"] == "never")].set_index("cluster_id")
        np.testing.assert_allclose(never["share"], profiles["mean_dental_recency__never"], atol=1e-14)

    def test_scaled_work_rows_centroids_and_rms_match_training_pipeline(self):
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
        np.testing.assert_allclose(centers, train.groupby("cluster_id")[self.features].mean(), atol=1e-10, rtol=0)

    def test_actual_user_measurements_and_special_answers(self):
        values = {"age": 53, "sex": "Female", "height": 175, "weight": 84,
                  "smoking": "former", "toothloss": "6+ but not all", "dental_recency": "never visited"}
        vector = encode_answers(values, self.artifact)
        self.assertEqual(vector, [1, 0, 1, 2, 0, 1, 0, 2, .5, .5, .5, 1])
        expected = int(self.pipeline.predict(pd.DataFrame([vector], columns=self.features))[0]) + 1
        self.assertEqual(predict(values)["cluster_id"], expected)

    def test_missing_and_invalid_recency_vectors_are_rejected(self):
        answers = {"age_band": "40-59", "sex": "female", "bmi_cat": "overweight",
                   "smoking": "former", "toothloss": "1-5", "dental_recency": "Not sure"}
        with self.assertRaisesRegex(ValueError, "missing: dental_recency"):
            encode_answers(answers, self.artifact)
        answers["dental_recency"] = "never"
        vector = encode_answers(answers, self.artifact)
        for invalid in ([1, 0, 1, 0], [.5, .5, .5, 0], [1, 1, 1, 1], [0, 0, 0, 1]):
            with self.assertRaisesRegex(ValueError, "dental_recency: invalid"):
                predict_coded(vector[:8] + list(invalid), self.artifact)
        answers["sex"] = "Prefer not to answer"
        with self.assertRaisesRegex(ValueError, "missing: sex"):
            encode_answers(answers, self.artifact)


if __name__ == "__main__":
    unittest.main()
