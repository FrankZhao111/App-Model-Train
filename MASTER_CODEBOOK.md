# CareCompass master codebook

Version: **1.2.0**. Machine-readable source: [master_codebook.json](master_codebook.json).

This document is generated from the JSON codebook. Edit the JSON and regenerate; do not maintain separate conflicting mappings.

## Files and row alignment

Each specialist folder contains the original `*_revised_panel.csv` and a new `*_coded_panel.csv`. Original bytes, row order, record IDs, and row counts are preserved.

A coded CSV contains `source_record_id` followed by the numeric model columns listed below. All source/provenance metadata remains in the original and can be joined by the ID. **Drop `source_record_id` before clustering.**

| Specialist | Original CSV | Coded CSV | Rows | Model columns |
| --- | --- | --- | ---: | ---: |
| Dentist | [DENT_revised_panel.csv](Dentist/DENT_revised_panel.csv) | [DENT_coded_panel.csv](Dentist/DENT_coded_panel.csv) | 49,972 | 12 |
| Dermatologist | [DERM_revised_panel.csv](Dermatologist/DERM_revised_panel.csv) | [DERM_coded_panel.csv](Dermatologist/DERM_coded_panel.csv) | 31,983 | 9 |
| Endocrinologist | [ENDO_revised_panel.csv](Endocrinologist/ENDO_revised_panel.csv) | [ENDO_coded_panel.csv](Endocrinologist/ENDO_coded_panel.csv) | 43,566 | 6 |
| Physical Trainer | [EXER_revised_panel.csv](Physical_Trainer/EXER_revised_panel.csv) | [EXER_coded_panel.csv](Physical_Trainer/EXER_coded_panel.csv) | 156,977 | 6 |
| Optometrist | [EYE_revised_panel.csv](Optometrist/EYE_revised_panel.csv) | [EYE_coded_panel.csv](Optometrist/EYE_coded_panel.csv) | 51,445 | 9 |
| Podiatrist | [FOOT_revised_panel.csv](Podiatrist/FOOT_revised_panel.csv) | [FOOT_coded_panel.csv](Podiatrist/FOOT_coded_panel.csv) | 17,627 | 10 |
| Audiologist | [HEAR_revised_panel.csv](Audiologist/HEAR_revised_panel.csv) | [HEAR_coded_panel.csv](Audiologist/HEAR_coded_panel.csv) | 20,722 | 8 |
| Neurologist | [NEURO_revised_panel.csv](Neurologist/NEURO_revised_panel.csv) | [NEURO_coded_panel.csv](Neurologist/NEURO_coded_panel.csv) | 10,610 | 5 |
| Primary Care Doctor | [PCP_revised_panel.csv](Primary_Care_Doctor/PCP_revised_panel.csv) | [PCP_coded_panel.csv](Primary_Care_Doctor/PCP_coded_panel.csv) | 40,644 | 10 |
| Registered Dietitian | [RD_revised_panel.csv](Registered_Dietitian/RD_revised_panel.csv) | [RD_coded_panel.csv](Registered_Dietitian/RD_coded_panel.csv) | 44,417 | 7 |
| Nephrologist | [RENAL_revised_panel.csv](Nephrologist/RENAL_revised_panel.csv) | [RENAL_coded_panel.csv](Nephrologist/RENAL_coded_panel.csv) | 104,028 | 6 |

## General conventions

- All binary fields: **No = 0; Yes = 1**. Existing `0.0`/`1.0` become integer `0`/`1`.
- BMI uses one ordered column, `bmi_cat_code`: **underweight = 0, healthy = 1, overweight = 2, obese = 3**. Version 1.1.0 replaces the previous four BMI one-hot columns.
- One-hot fields: the selected category column is **1** and all other columns for that field are **0**. All documented categories are retained.
- Tooth loss uses one ordered column, `toothloss_code`: **none = 0, 1-5 = 1, 6+ but not all = 2, all = 3**. These are category codes, not tooth counts.
- Dental recency and quarter-mile walking difficulty use cumulative step columns plus a separate special-response flag. Ordinary answers use 0/1 steps; special answers use 0.5 in every step and flag 1.
- Missing/Not sure/refused answers: **empty CSV cells**, represented as Python `None`. Every column for a missing one-hot or ordered-step field, including its status flag, is blank.
- `none`, `never`, and `does_not_do` are valid categories where listed; they are not missing-value labels.
- Trim whitespace, normalize case and range dashes, then apply only documented aliases. Unexpected nonmissing values cause an error.
- Another category / Prefer not to answer for sex remains missing. No male/female response is inferred.
- No records are discarded, synthetic records added, values imputed, or clusters trained.
- Relative-judgment records are retained without changes. Endocrinology has only three configured age bands.

## Descriptive category mappings

### `age_band` — Age band

Age in completed years, grouped.

Output column: `age_band_code`.

| Original category | Actual-value interval | Code |
| --- | --- | ---: |
| `20-39` | 20 to under 40 | 0 |
| `40-59` | 40 to under 60 | 1 |
| `60-79` | 60 to under 80 | 2 |
| `80+` | 80 or more | 3 |

**Endocrinologist override:** `20-39 → 0`, `40-59 → 1`, `60-79 → 2`. No `80+` mapping is configured for this specialist.

- Assign actual age to the same interval; do not substitute a midpoint.
- Endocrinologist uses only 20-39=0, 40-59=1, 60-79=2; no 80+ code is configured.
- These are ordered band codes, not ages or clinical risk scores.

### `sex` — Survey-recorded sex

Sex recorded in the source survey; not gender identity.

| Original category | Meaning / boundary | Column set to 1 |
| --- | --- | --- |
| `male` | Male | `sex__male` |
| `female` | Female | `sex__female` |

- Another category and Prefer not to answer remain missing; neither is mapped to male/female.

Accepted additional labels:

| Answer label | Canonical category |
| --- | --- |
| `m` | `male` |
| `f` | `female` |

### `bmi_cat` — BMI category

Adult BMI from height and weight; not body-fat percentage.

Output column: `bmi_cat_code`.

| Original category | Actual-value interval | Code |
| --- | --- | ---: |
| `underweight` | BMI <18.5 | 0 |
| `healthy` | 18.5 <= BMI <25 | 1 |
| `overweight` | 25 <= BMI <30 | 2 |
| `obese` | BMI >= 30 | 3 |

- BMI = weight_kg / height_m squared.
- Use full precision to assign the category, before rounding for display.
- If currently pregnant, leave BMI unavailable to follow the project intake specification.
- Do not impose an assumed health-risk ranking on BMI categories.
- Height, weight, and BMI must be positive.
- After category assignment, encode underweight=0, healthy=1, overweight=2, obese=3.
- These codes preserve BMI category order, not exact BMI spacing or clinical risk.
- Version 1.1.0 replaces the four BMI one-hot columns with this single ordered code.

Accepted additional labels:

| Answer label | Canonical category |
| --- | --- |
| `healthy weight` | `healthy` |
| `healthy_weight` | `healthy` |
| `normal` | `healthy` |
| `normal weight` | `healthy` |
| `obesity` | `obese` |

### `duration_band` — Diabetes duration band

Completed current age minus exact age at diabetes diagnosis, grouped in years.

Output column: `duration_band_code`.

| Original category | Actual-value interval | Code |
| --- | --- | ---: |
| `0-4` | 0 to under 5 | 0 |
| `5-9` | 5 to under 10 | 1 |
| `10-19` | 10 to under 20 | 2 |
| `20+` | 20 or more | 3 |

- Calculate only from exact current and diagnosis ages, not from age-band midpoints or top-coded ages.
- Diagnosis age must be nonnegative and no greater than current age.
- Codes express order; the interval widths are not equal and 20+ has no midpoint.

### `smoking` — Cigarette smoking status

Cigarette history using the lifetime 100-cigarette screen.

| Original category | Meaning / boundary | Column set to 1 |
| --- | --- | --- |
| `never` | Fewer than 100 cigarettes in lifetime | `smoking__never` |
| `former` | At least 100 lifetime; currently not smoking | `smoking__former` |
| `current` | At least 100 lifetime; currently smoking daily or some days | `smoking__current` |

- If lifetime 100-cigarette screen is No, map to never.
- If Yes, daily/some-days smoking maps to current; currently not at all maps to former.
- An unknown screen or required follow-up stays missing; do not infer cigarette status from vaping.

Accepted additional labels:

| Answer label | Canonical category |
| --- | --- |
| `never smoker` | `never` |
| `former smoker` | `former` |
| `current smoker` | `current` |

### `walk_quartermile` — Quarter-mile walking difficulty

Difficulty walking a quarter mile (about three city blocks), by oneself and without special equipment.

Output columns appear left to right in this exact order.

| Original category | `walk_quartermile__step_1` | `walk_quartermile__step_2` | `walk_quartermile__step_3` | `walk_quartermile__step_4` | `walk_quartermile__does_not_do` |
| --- | --- | --- | --- | --- | --- |
| `none` | 0 | 0 | 0 | 0 | 0 |
| `little` | 1 | 0 | 0 | 0 | 0 |
| `somewhat` | 1 | 1 | 0 | 0 | 0 |
| `very` | 1 | 1 | 1 | 0 | 0 |
| `cannot` | 1 | 1 | 1 | 1 | 0 |
| `does_not_do` | 0.5 | 0.5 | 0.5 | 0.5 | 1 |

Ordinary step meanings:

- `walk_quartermile__step_1`: At least a little difficulty.
- `walk_quartermile__step_2`: At least somewhat difficult.
- `walk_quartermile__step_3`: At least very difficult.
- `walk_quartermile__step_4`: Cannot do at all.

The 0.5 coordinates preserve a constant pairwise distance to every ordinary category; they are not imputed source measurements. The special-response flag identifies the recorded answer.

- For an ordinary ordered response, set each crossed category-boundary column to 1, later boundaries to 0, and the special-response flag to 0.
- For does_not_do, set every step column to 0.5 and the separate does_not_do flag to 1.
- The 0.5 values are numeric encoding coordinates, not estimated visit dates, probabilities, or walking-ability scores.
- The special response has equal squared Euclidean distance to every individual ordinary level in this field before weighting.
- Larger gaps between ordinary ordered levels change more step columns, increasing distance.
- Not sure is missing: all step columns and the flag remain blank/None.
- Special-response flags are observed answers, not missingness indicators. No source answer is imputed.
- Does not do this activity is separate from cannot do at all and does not establish physical ability.
- Ordinary adjacent-level squared distance is 1; first-to-last is 4; does-not-do-to-any-ordinary-level is 2 before weighting.

Accepted additional labels:

| Answer label | Canonical category |
| --- | --- |
| `no difficulty` | `none` |
| `not at all difficult` | `none` |
| `little difficulty` | `little` |
| `only a little difficult` | `little` |
| `somewhat difficult` | `somewhat` |
| `very difficult` | `very` |
| `cannot do at all` | `cannot` |
| `can't do at all` | `cannot` |
| `do not do this activity` | `does_not_do` |
| `does not do this activity` | `does_not_do` |
| `does not do` | `does_not_do` |

### `toothloss` — Permanent tooth loss due to decay/gum disease

Permanent teeth removed because of tooth decay or gum disease; exclude injury/orthodontic removals.

Output column: `toothloss_code`.

| Original category | Meaning | Code |
| --- | --- | ---: |
| `none` | No teeth removed | 0 |
| `1-5` | 1 to 5 teeth | 1 |
| `6+_not_all` | 6 or more, but not all | 2 |
| `all` | All permanent teeth | 3 |

- Encode none=0, 1-5=1, 6+ but not all=2, all=3.
- Codes preserve tooth-loss category order; they are not exact tooth counts.
- Do not replace the source ranges with midpoint tooth-count estimates.

Accepted additional labels:

| Answer label | Canonical category |
| --- | --- |
| `no teeth` | `none` |
| `1 to 5` | `1-5` |
| `6+ but not all` | `6+_not_all` |
| `6 or more but not all` | `6+_not_all` |
| `6 or more, but not all` | `6+_not_all` |
| `all teeth` | `all` |

### `dental_recency` — Time since last dental visit

Time since last visit to a dentist or dental clinic for any reason.

Output columns appear left to right in this exact order.

| Original category | `dental_recency__step_1` | `dental_recency__step_2` | `dental_recency__step_3` | `dental_recency__never` |
| --- | --- | --- | --- | --- |
| `<1_year` | 0 | 0 | 0 | 0 |
| `1-<2_years` | 1 | 0 | 0 | 0 |
| `2-<5_years` | 1 | 1 | 0 | 0 |
| `5+_years` | 1 | 1 | 1 | 0 |
| `never` | 0.5 | 0.5 | 0.5 | 1 |

Ordinary step meanings:

- `dental_recency__step_1`: At least the 1-under-2-years band.
- `dental_recency__step_2`: At least the 2-under-5-years band.
- `dental_recency__step_3`: The 5+ years band.

The 0.5 coordinates preserve a constant pairwise distance to every ordinary category; they are not imputed source measurements. The special-response flag identifies the recorded answer.

- For an ordinary ordered response, set each crossed category-boundary column to 1, later boundaries to 0, and the special-response flag to 0.
- For never, set every step column to 0.5 and the separate never flag to 1.
- The 0.5 values are numeric encoding coordinates, not estimated visit dates, probabilities, or walking-ability scores.
- The special response has equal squared Euclidean distance to every individual ordinary level in this field before weighting.
- Larger gaps between ordinary ordered levels change more step columns, increasing distance.
- Not sure is missing: all step columns and the flag remain blank/None.
- Special-response flags are observed answers, not missingness indicators. No source answer is imputed.
- Never is a valid separate response, not an elapsed-time rank.
- Ordinary adjacent-band squared distance is 1; first-to-last is 3; never-to-any-ordinary-level is 1.75 before weighting.
- Do not invent a midpoint or maximum for 5+ years.

Accepted additional labels:

| Answer label | Canonical category |
| --- | --- |
| `under 1 year` | `<1_year` |
| `less than 1 year` | `<1_year` |
| `1 to under 2 years` | `1-<2_years` |
| `2 to under 5 years` | `2-<5_years` |
| `5+ years` | `5+_years` |
| `5 years or more` | `5+_years` |
| `never visited` | `never` |

## Binary measurements

Every column below uses **0 = No / condition absent** and **1 = Yes / condition present**, under its stated definition. These are response codes, not a common health-risk direction.

| Field / output column | Meaning of Yes = 1 |
| --- | --- |
| `insulin` | Currently taking insulin. |
| `exercise30` | Any leisure physical activity/exercise in the past 30 days, excluding regular job activity. |
| `hypertension` | Ever diagnosed with high blood pressure, excluding pregnancy-only and borderline-only responses. |
| `fruit_daily` | Average fruit plus 100% fruit-juice consumption frequency is at least once per day. |
| `veg_daily` | Average combined vegetable consumption frequency is at least once per day. |
| `vision_severe` | Blindness or serious difficulty seeing, even when wearing glasses. |
| `hearing_any` | Self-rated hearing without hearing aids. |
| `footjoint30` | Ankle/toe joint pain, aching or stiffness in past 30 days, based on joint screen and four side/site follow-ups. |
| `balance12` | Any selected dizziness/balance symptom-family response in the past 12 months. |
| `stroke_dx` | Ever told by a health professional that the person had a stroke. |
| `kidney_dx` | Ever reported a kidney-disease diagnosis; exclude kidney stones, bladder infection, and incontinence. |
| `slow_foot_sore` | Ever had foot sores or irritations taking more than four weeks to heal. |
| `walking_serious` | Serious difficulty walking or climbing stairs. |

### `exercise30` input rules

- 1 means exercise reported; preserve this direction rather than reversing it into a risk score.

### `hypertension` input rules

- Yes -> 1; No, pregnancy-only, or borderline-only -> 0; Not sure -> missing.

| Descriptive answer | Encoded value |
| --- | ---: |
| pregnancy-only | 0 |
| pregnancy only | 0 |
| borderline-only | 0 |
| borderline only | 0 |

### `fruit_daily` input rules

- Collect fruit excluding juice and 100% fruit juice separately, over the past 30 days.
- Convert times per week /7 and times per month /30 to daily frequency; sum fruit and juice.
- At least 1 time/day -> 1; below 1 -> 0. This is frequency, not serving size or dietary adequacy.
- Do not treat an unknown component as zero.

### `veg_daily` input rules

- Collect leafy salads, fried potatoes, other potatoes/sweet potatoes, and other vegetables separately for the past 30 days.
- Convert weekly /7 and monthly /30 to daily frequency, then sum the four groups.
- At least 1 time/day -> 1; below 1 -> 0. This is frequency, not serving size or dietary adequacy.
- Do not treat an unknown component as zero.

### `vision_severe` input rules

- Use a Yes/No response; do not substitute a five-level eyesight rating.

### `hearing_any` input rules

- Excellent/good -> 0; a little/moderate/a lot of trouble/deaf -> 1.

| Descriptive answer | Encoded value |
| --- | ---: |
| excellent | 0 |
| good | 0 |
| a little trouble | 1 |
| little trouble | 1 |
| moderate trouble | 1 |
| a lot of trouble | 1 |
| deaf | 1 |

### `footjoint30` input rules

- A No on the overall joint-symptom screen -> 0.
- If screen is Yes, any Yes for right/left ankle or right/left toes -> 1; all four No -> 0.
- If no positive site and a required site answer is unknown, leave missing. Exclude back/neck-only pain.

### `balance12` input rules

- For the prototype user form, use four symptom screens: vertigo, blurred vision with head movement, unsteadiness, and light-headedness/faintness.
- Exclude episodes due to alcohol, recreational drugs, or medication.
- Any Yes -> 1; all No -> 0; otherwise missing.
- Retain every supplied record, including B_relative_judgment rows; do not change their values.

### `kidney_dx` input rules

- This is a diagnosis-history flag, not an eGFR/UACR result.

### `slow_foot_sore` input rules

- This is lifetime history, not a current rash/wound and not a past-year-only question.

### `walking_serious` input rules

- Keep this binary question separate from the NHIS quarter-mile difficulty scale.

## Exact model column order

Always select columns in this order when fitting or predicting. The same field has the same mapping wherever it appears.

### Dentist (`DENT`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `smoking`, `toothloss`, `dental_recency`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,smoking__never,smoking__former,smoking__current,toothloss_code,dental_recency__step_1,dental_recency__step_2,dental_recency__step_3,dental_recency__never
```

### Dermatologist (`DERM`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `insulin`, `smoking`, `slow_foot_sore`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,insulin,smoking__never,smoking__former,smoking__current,slow_foot_sore
```

### Endocrinologist (`ENDO`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `duration_band`, `insulin`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,duration_band_code,insulin
```

### Physical Trainer (`EXER`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `exercise30`, `walking_serious`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,exercise30,walking_serious
```

### Optometrist (`EYE`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `insulin`, `smoking`, `vision_severe`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,insulin,smoking__never,smoking__former,smoking__current,vision_severe
```

### Podiatrist (`FOOT`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `footjoint30`, `walk_quartermile`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,footjoint30,walk_quartermile__step_1,walk_quartermile__step_2,walk_quartermile__step_3,walk_quartermile__step_4,walk_quartermile__does_not_do
```

### Audiologist (`HEAR`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `smoking`, `hearing_any`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,smoking__never,smoking__former,smoking__current,hearing_any
```

### Neurologist (`NEURO`)

Original inputs: `age_band`, `sex`, `balance12`, `stroke_dx`.

```text
age_band_code,sex__male,sex__female,balance12,stroke_dx
```

### Primary Care Doctor (`PCP`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `insulin`, `smoking`, `exercise30`, `hypertension`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,insulin,smoking__never,smoking__former,smoking__current,exercise30,hypertension
```

### Registered Dietitian (`RD`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `exercise30`, `fruit_daily`, `veg_daily`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,exercise30,fruit_daily,veg_daily
```

### Nephrologist (`RENAL`)

Original inputs: `age_band`, `sex`, `bmi_cat`, `hypertension`, `kidney_dx`.

```text
age_band_code,sex__male,sex__female,bmi_cat_code,hypertension,kidney_dx
```

## Using actual user inputs

1. Confirm age 20+ and diagnosed diabetes, excluding prediabetes and pregnancy-only diabetes. These eligibility facts are not added to the clustering matrix.
2. Use exact current age and diagnosis age to derive bands. Calculate BMI using converted units; retain the original precision until category assignment.
3. Convert the form answers to the canonical categories and binary definitions above. Preserve unknown answers as missing.
4. Call `encode_record(specialist, answers)`, then select `model_columns(specialist)` in order.
5. Apply the saved training preprocessing before predicting. This coding stage does not decide a future model's missing-input fallback.

```python
from prepare_coded_data import age_to_band, bmi_from_measurements, bmi_to_category, duration_to_band, encode_record, model_columns

user_bmi = bmi_from_measurements(height=175, weight=84)  # cm and kg: BMI approximately 27.43
answers = {"age_band": age_to_band(53), "sex": "Female",
           "bmi_cat": bmi_to_category(user_bmi),  # overweight -> bmi_cat_code = 2
           "duration_band": duration_to_band(53, 39), "insulin": "No"}
encoded = encode_record("ENDO", answers)
vector = [encoded[column] for column in model_columns("ENDO")]
# [1, 0, 1, 2, 2, 0] in the documented column order
```

Ordered codes and step coordinates preserve category order; equal contributions per category step are a modeling assumption, not exact physical differences or clinical risk scores.

## Later training preparation

- Coded CSV contains the row ID followed by ordered model columns. Drop the ID before training.
- Ordinal codes are coding values; scaling/fitting is a separate training step. Keep the same preprocessing at inference.
- A simple later scaling choice is age_band_code /3, bmi_cat_code /3, duration_band_code /3, and toothloss_code /3, using fixed denominators; do not fit a new scaler per user.
- Only sex and smoking use one-hot categories. Binary and ordinary ordered-step entries are 0/1; valid special responses use 0.5 in step columns and 1 in their separate status flag.
- Compare equal-step ordinal band encoding with one-hot encoding during model selection.
- All input records are retained in original order, including relative-judgment records. No synthetic records, row filtering, or clustering is performed.
- Dental recency and walking difficulty use ordered step columns plus a special-response flag; do not pass their ranks as an additional duplicate feature.
- The default coded step and status coordinates are unweighted. Their special-to-ordinary squared distances are respectively 1.75 (dental) and 2 (walking).
- Weights should be chosen for each original field as a group. The constant special-to-ordinary distance is a pairwise category property; it does not imply equal distances to fitted cluster centroids.
- Fit future models using version 1.2.0 column order and reuse the same encoder and saved preprocessing for real users.

## Excluded metadata

`source_record_id`, `source`, `source_year`, `source_subset_row_index`, `comparability_grade`, `comparability_note` are provenance, not clustering inputs. Only the ID is copied into the coded CSV for traceability.

## Reproduction and verification

Requires Python 3.11+ and only its standard library.

```bash
python prepare_coded_data.py
python prepare_coded_data.py --check
python -m unittest discover -s tests -v
```

`raw_file_manifest.json` records original hashes and counts from the source commit. `validation_report.json` records row preservation, coded hashes, metadata distributions, special-response counts, and exact model columns.

## Definition sources

- CareCompass_Revised_Measurement_Matrix.csv (project definition source)
- CareCompass_V1_Intake_Form_Guide_Simplified.pdf (project questionnaire source)
- https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html
- https://www.cdc.gov/brfss/annual_data/2023/pdf/2023-calculated-variables-version4-508.pdf
- https://www.cdc.gov/brfss/questionnaires/pdf-ques/2022-BRFSS-Questionnaire-508.pdf
- https://ftp.cdc.gov/pub/health_Statistics/nchs/Survey_Questionnaires/NHIS/2018/english/qadult.pdf
