"""Check user-input boundaries and ambiguous-answer handling before deployment."""

import math
import unittest

from prepare_coded_data import (age_to_band, bmi_from_measurements, bmi_to_category,
                                duration_to_band, encode_record, field_columns, model_columns)


class CodingTests(unittest.TestCase):
    def test_age_boundaries_and_ineligible_or_inexact_age(self):
        cases = {20:'20-39',39:'20-39',40:'40-59',59:'40-59',60:'60-79',79:'60-79',80:'80+',95:'80+'}
        for age, expected in cases.items():
            with self.subTest(age=age):
                self.assertEqual(age_to_band(age), expected)
        for age in [19, -1, 53.5, '60-79', math.inf]:
            with self.subTest(age=age), self.assertRaises(ValueError):
                age_to_band(age)
        self.assertIsNone(age_to_band('Not sure'))

    def test_duration_boundaries_and_invalid_diagnosis_age(self):
        for years, expected in [(0,'0-4'),(4,'0-4'),(5,'5-9'),(9,'5-9'),(10,'10-19'),(19,'10-19'),(20,'20+')]:
            with self.subTest(years=years):
                self.assertEqual(duration_to_band(60, 60-years), expected)
        for diagnosis in [61, -1, '40-59', 39.5]:
            with self.subTest(diagnosis=diagnosis), self.assertRaises(ValueError):
                duration_to_band(60, diagnosis)
        self.assertIsNone(duration_to_band(60, None))

    def test_bmi_category_boundaries_use_unrounded_value(self):
        for bmi, expected in [(18.499,'underweight'),(18.5,'healthy'),(24.999,'healthy'),
                              (25,'overweight'),(29.999,'overweight'),(30,'obese')]:
            with self.subTest(bmi=bmi):
                self.assertEqual(bmi_to_category(bmi), expected)
        for bmi in [0,-1,math.inf]:
            with self.subTest(bmi=bmi), self.assertRaises(ValueError):
                bmi_to_category(bmi)

    def test_bmi_units_and_pregnancy_context(self):
        metric = bmi_from_measurements(175, 70)
        imperial = bmi_from_measurements(175/2.54, 70/0.45359237, height_unit='in', weight_unit='lb')
        self.assertAlmostEqual(metric, imperial)
        self.assertIsNone(bmi_from_measurements(175,70,pregnant=True))
        self.assertIsNone(bmi_from_measurements(None,70))
        with self.assertRaises(ValueError):
            bmi_from_measurements(0,70)

    def test_unknown_answers_stay_missing_instead_of_no(self):
        encoded = encode_record('EYE', {'age_band':'40-59','sex':'Prefer not to answer',
                                       'bmi_cat':'Not sure','insulin':'Not sure',
                                       'smoking':None,'vision_severe':'No'})
        self.assertIsNone(encoded['insulin'])
        self.assertIsNone(encoded['sex__male'])
        self.assertIsNone(encoded['bmi_cat_code'])
        self.assertEqual(encoded['vision_severe'],0)

    def test_valid_none_never_and_does_not_do_are_not_missing(self):
        dental = encode_record('DENT', {'toothloss':'none','dental_recency':'never','smoking':'never'})
        self.assertEqual(dental['toothloss_code'],0)
        self.assertEqual(dental['dental_recency__never'],1)
        self.assertEqual(dental['smoking__never'],1)
        walking = encode_record('FOOT', {'walk_quartermile':'Do not do this activity'})
        self.assertEqual(walking['walk_quartermile__does_not_do'],1)
        self.assertEqual(walking['walk_quartermile__step_4'],0.5)
        cannot = encode_record('FOOT', {'walk_quartermile':'cannot'})
        self.assertEqual(cannot['walk_quartermile__step_4'],1)
        self.assertEqual(cannot['walk_quartermile__does_not_do'],0)

    def test_endocrinology_has_no_80_plus_mapping(self):
        self.assertEqual(encode_record('ENDO', {'age_band':'60-79'})['age_band_code'],2)
        with self.assertRaises(ValueError):
            encode_record('ENDO', {'age_band':'80+'})
        self.assertEqual(encode_record('EYE', {'age_band':'80+'})['age_band_code'],3)

    def test_unknown_nonmissing_categories_fail(self):
        for answers in [{'smoking':'occasional'},{'sex':'unrecognized'},{'insulin':'2'}]:
            with self.subTest(answers=answers), self.assertRaises(ValueError):
                encode_record('EYE', answers)

    def test_documented_answer_aliases_and_binary_direction(self):
        encoded = encode_record('PCP', {'age_band':' 40\u201359 ', 'bmi_cat':'Normal weight',
                                      'sex':'FEMALE','smoking':'Former smoker',
                                      'insulin':'0.0','exercise30':'Yes','hypertension':'Pregnancy-only'})
        self.assertEqual(encoded['age_band_code'],1)
        self.assertEqual(encoded['bmi_cat_code'],1)
        self.assertEqual(encoded['sex__female'],1)
        self.assertEqual(encoded['smoking__former'],1)
        self.assertEqual(encoded['exercise30'],1)
        self.assertEqual(encoded['hypertension'],0)
        self.assertEqual(encoded['insulin'],0)

    def test_user_example_has_expected_vector_and_column_order(self):
        encoded = encode_record('Endocrinologist', {'age_band':age_to_band(53),'sex':'Female',
                                                  'bmi_cat':bmi_to_category(27.4),
                                                  'duration_band':duration_to_band(53,39),'insulin':'No'})
        self.assertEqual(list(encoded), model_columns('ENDO'))
        self.assertEqual(list(encoded.values()), [1,0,1,2,2,0])

    def test_height_weight_to_ordered_bmi_code(self):
        for bmi, expected_code in [(17,0),(22,1),(27,2),(32,3)]:
            with self.subTest(bmi=bmi):
                calculated = bmi_from_measurements(height=175, weight=bmi * 1.75**2)
                category = bmi_to_category(calculated)
                encoded = encode_record('ENDO', {'bmi_cat':category})
                self.assertEqual(encoded['bmi_cat_code'],expected_code)
                self.assertFalse(any(column.startswith('bmi_cat__') for column in encoded))

    def test_hearing_trouble_is_not_the_same_as_good_hearing(self):
        self.assertEqual(encode_record('HEAR',{'hearing_any':'Good'})['hearing_any'],0)
        self.assertEqual(encode_record('HEAR',{'hearing_any':'A little trouble'})['hearing_any'],1)

    @staticmethod
    def vector(specialist, field, value):
        encoded = encode_record(specialist, {field:value})
        return [encoded[column] for column in field_columns(field)]

    @staticmethod
    def squared_distance(a, b):
        return sum((x-y)**2 for x,y in zip(a,b,strict=True))

    def test_tooth_loss_preserves_order_and_larger_gaps(self):
        values = ['none','1-5','6+_not_all','all']
        vectors = [self.vector('DENT','toothloss',value) for value in values]
        self.assertEqual(vectors, [[0],[1],[2],[3]])
        self.assertEqual(self.squared_distance(vectors[0],vectors[1]),1)
        self.assertEqual(self.squared_distance(vectors[0],vectors[-1]),9)

    def test_dental_recency_distances_and_never_are_preserved(self):
        values = ['<1_year','1-<2_years','2-<5_years','5+_years']
        vectors = [self.vector('DENT','dental_recency',value) for value in values]
        special = self.vector('DENT','dental_recency','never')
        self.assertEqual(vectors, [[0,0,0,0],[1,0,0,0],[1,1,0,0],[1,1,1,0]])
        self.assertEqual(special,[0.5,0.5,0.5,1])
        self.assertTrue(all(self.squared_distance(a,b)==1 for a,b in zip(vectors,vectors[1:])))
        self.assertEqual(self.squared_distance(vectors[0],vectors[-1]),3)
        self.assertEqual([self.squared_distance(special,v) for v in vectors],[1.75]*4)

    def test_walking_distances_and_does_not_do_are_preserved(self):
        values = ['none','little','somewhat','very','cannot']
        vectors = [self.vector('FOOT','walk_quartermile',value) for value in values]
        special = self.vector('FOOT','walk_quartermile','does_not_do')
        self.assertEqual(vectors, [[0,0,0,0,0],[1,0,0,0,0],[1,1,0,0,0],[1,1,1,0,0],[1,1,1,1,0]])
        self.assertEqual(special,[0.5,0.5,0.5,0.5,1])
        self.assertTrue(all(self.squared_distance(a,b)==1 for a,b in zip(vectors,vectors[1:])))
        self.assertEqual(self.squared_distance(vectors[0],vectors[-1]),4)
        self.assertEqual([self.squared_distance(special,v) for v in vectors],[2]*5)

    def test_missing_ordered_answers_do_not_become_special_responses(self):
        for specialist,field in [('DENT','toothloss'),('DENT','dental_recency'),('FOOT','walk_quartermile')]:
            with self.subTest(field=field):
                self.assertTrue(all(value is None for value in self.vector(specialist,field,'Not sure')))

    def test_unknown_ordered_answer_is_rejected(self):
        for specialist,field in [('DENT','toothloss'),('DENT','dental_recency'),('FOOT','walk_quartermile')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                encode_record(specialist,{field:'unrecognized answer'})


if __name__ == '__main__':
    unittest.main()
