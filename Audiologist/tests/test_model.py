"""Check exported artifacts, preprocessing and source-row preservation."""

import hashlib
import json
from pathlib import Path
import sys
import unittest

import joblib
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from predict import encode_answers,predict,predict_coded

sys.path.insert(0,str(ROOT.parent))
from prepare_coded_data import model_columns


class AudiologistModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.artifact=json.loads((ROOT/'model/audiologist_model.json').read_text())
        cls.summary=json.loads((ROOT/'results/summary.json').read_text())
        cls.pipeline=joblib.load(ROOT/'model/audiologist_pipeline.joblib')
        cls.coded=pd.read_csv(ROOT/'HEAR_coded_panel.csv')
        cls.assignments=pd.read_csv(ROOT/'work_data/record_assignments.csv')

    def test_source_files_remain_unchanged(self):
        for name,expected in self.artifact['source_sha256'].items():
            with (ROOT/name).open('rb') as stream:
                self.assertEqual(hashlib.file_digest(stream,'sha256').hexdigest(),expected)

    def test_shared_integration_metadata_resolves_the_frozen_codebook(self):
        book_path=ROOT.parent/'master_codebook.json'
        book=json.loads(book_path.read_text())
        self.assertEqual(self.artifact['specialist'],'HEAR')
        spec=book['specialists'][self.artifact['specialist']]
        self.assertEqual(self.artifact['input_fields'],spec['input_fields'])
        self.assertEqual(self.artifact['feature_order'],model_columns(self.artifact['specialist']))
        self.assertEqual(self.artifact['codebook_version'],book['codebook_version'])
        self.assertEqual(self.artifact['encoding_fields'],
                         {name:book['fields'][name] for name in spec['input_fields']})
        with book_path.open('rb') as stream:
            expected=hashlib.file_digest(stream,'sha256').hexdigest()
        self.assertEqual(self.artifact['source_codebook_sha256'],expected)
        self.assertEqual(self.summary['source_codebook_sha256'],expected)

    def test_train_test_ids_are_disjoint_and_all_rows_retained(self):
        a=self.assignments
        self.assertEqual(a['source_record_id'].tolist(),self.coded['source_record_id'].tolist())
        train=set(a.loc[a['split']=='train','source_record_id'])
        test=set(a.loc[a['split']=='test','source_record_id'])
        self.assertFalse(train&test)
        self.assertEqual(len(train),14505)
        self.assertEqual(len(test),6217)
        self.assertEqual(len(train|test),20722)

    def test_scaling_balances_original_measurement_maximum_distances(self):
        columns=self.artifact['feature_order']
        baseline=np.array([0,1,0,0,1,0,0,0],dtype=float)
        alternatives=[]
        age=baseline.copy();age[0]=3;alternatives.append(age)
        sex=baseline.copy();sex[1:3]=[0,1];alternatives.append(sex)
        bmi=baseline.copy();bmi[3]=3;alternatives.append(bmi)
        smoking=baseline.copy();smoking[4:7]=[0,0,1];alternatives.append(smoking)
        hearing=baseline.copy();hearing[-1]=1;alternatives.append(hearing)
        scaled=self.pipeline['scaling'].transform(pd.DataFrame([baseline,*alternatives],columns=columns))
        for vector in scaled[1:]:self.assertAlmostEqual(float(np.sum((vector-scaled[0])**2)),1.0)

    def test_portable_json_matches_pipeline_on_every_observed_record(self):
        X=self.coded[self.artifact['feature_order']]
        expected=self.pipeline.predict(X)+1
        portable=[predict_coded(row,self.artifact) for row in X.to_numpy()]
        np.testing.assert_array_equal([row['cluster_id'] for row in portable],expected)
        np.testing.assert_array_equal(expected,self.assignments['cluster_id'])
        distance=self.pipeline.transform(X).min(axis=1)
        np.testing.assert_allclose([row['distance_to_centroid'] for row in portable],distance,atol=1e-12,rtol=0)

    def test_scaled_work_data_matches_saved_preprocessing(self):
        lookup=self.coded.set_index('source_record_id')
        for name in ['train','test']:
            work=pd.read_csv(ROOT/f'work_data/{name}_scaled.csv')
            X=lookup.loc[work['source_record_id'],self.artifact['feature_order']]
            np.testing.assert_allclose(work.drop(columns='source_record_id'),self.pipeline['scaling'].transform(X),atol=1e-14,rtol=0)

    def test_user_measurements_follow_the_same_coding(self):
        values={'age':53,'sex':'Female','height':175,'weight':84,'smoking':'former','hearing_any':'A little trouble'}
        vector=encode_answers(values,self.artifact)
        self.assertEqual(vector,[1,0,1,2,0,1,0,1])
        expected=int(self.pipeline.predict(pd.DataFrame([vector],columns=self.artifact['feature_order']))[0])+1
        self.assertEqual(predict(values)['cluster_id'],expected)

    def test_missing_or_invalid_answers_are_not_silently_assigned(self):
        answers={'age_band':'40-59','sex':'female','bmi_cat':'overweight','smoking':'former','hearing_any':'Not sure'}
        with self.assertRaisesRegex(ValueError,'missing: hearing_any'):encode_answers(answers,self.artifact)
        answers['hearing_any']='Yes';answers['pregnant']=True
        with self.assertRaisesRegex(ValueError,'missing: bmi_cat'):encode_answers(answers,self.artifact)
        with self.assertRaises(ValueError):predict_coded([1,0,0,2,1,0,0,1],self.artifact)
        with self.assertRaises(ValueError):predict_coded([1,1,0,99,1,0,0,1],self.artifact)

    def test_k4_results_are_reproducible_and_metrics_match_artifacts(self):
        self.assertEqual(self.artifact['k'],4)
        self.assertTrue(all(self.summary['retention_checks'].values()))
        X=self.coded[self.artifact['feature_order']]
        test=self.assignments['split'].eq('test').to_numpy()
        rms=float(np.sqrt(np.mean(self.pipeline.transform(X.loc[test]).min(axis=1)**2)))
        self.assertAlmostEqual(rms,self.summary['selected_k_metrics']['test_rms_distance'])
        self.assertEqual(self.summary['minimum_initialization_ari'],1.0)


if __name__=='__main__':
    unittest.main()
