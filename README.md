# App-Model-Train

CareCompass specialist datasets, preserved originals, and reproducible numerical coding.

Start with the [master codebook](MASTER_CODEBOOK.md) for every descriptive answer, numerical code, interval boundary, and model column order. Its machine-readable source is [master_codebook.json](master_codebook.json).

| Specialist | Folder |
| --- | --- |
| Audiologist | [Audiologist](Audiologist/) |
| Dentist | [Dentist](Dentist/) |
| Dermatologist | [Dermatologist](Dermatologist/) |
| Endocrinologist | [Endocrinologist](Endocrinologist/) |
| Nephrologist | [Nephrologist](Nephrologist/) |
| Neurologist | [Neurologist](Neurologist/) |
| Optometrist | [Optometrist](Optometrist/) |
| Physical Trainer | [Physical_Trainer](Physical_Trainer/) |
| Podiatrist | [Podiatrist](Podiatrist/) |
| Primary Care Doctor | [Primary_Care_Doctor](Primary_Care_Doctor/) |
| Registered Dietitian | [Registered_Dietitian](Registered_Dietitian/) |

Every folder contains:

- `*_revised_panel.csv`: original file, moved with its bytes unchanged.
- `*_coded_panel.csv`: new numerical features in the same record order, plus `source_record_id` for matching back to the original.

Age, BMI, diabetes duration, and tooth loss use documented ordered integer codes. BMI uses `bmi_cat_code`: underweight = 0, healthy = 1, overweight = 2, obese = 3. Tooth loss uses `toothloss_code`: none = 0, 1-5 = 1, 6+ but not all = 2, all = 3. Sex and smoking use one-hot 0/1 columns. Existing binary fields retain their 0/1 meanings.

Version **1.2.0** adds ordered step columns for dental recency and quarter-mile walking difficulty. Each crossed ordinary category boundary changes another step from 0 to 1, so larger category gaps produce larger distances. `never` and `does_not_do` use 0.5 in every step column plus their own flag set to 1; ordinary responses have that flag set to 0. This keeps each special response equally distant from every individual ordinary level, without assigning an elapsed time or walking ability. These are encoding coordinates, not imputed medical measurements.

Missing/Not sure answers leave the entire field blank, including its status flag. Coding does not impute, scale, discard records, or train models. The relative weight of each original field and special-response flag is a later training choice. Constant distance to individual categories does not imply constant distance to fitted cluster centroids.

The BMI flow introduced in version 1.1.0 is retained: height/weight -> calculated BMI -> category -> code 0-3. Use the same codebook version and column order for training and later predictions.

**Drop `source_record_id` before training.** Use the exact feature order in the codebook. Source metadata and comparability notes remain available in the original CSVs. All relative-judgment records are retained. Endocrinology configures only its three observed age bands, with no 80+ code.

## Reproduce and verify

Python 3.11+; no additional packages required.

```bash
python prepare_coded_data.py
python prepare_coded_data.py --check
python -m unittest discover -s tests -v
```

[prepare_coded_data.py](prepare_coded_data.py) also provides `encode_record`, `model_columns`, `age_to_band`, `duration_to_band`, `bmi_from_measurements`, and `bmi_to_category` for later app integration. Unknown/Not sure answers remain missing; unexpected nonmissing labels raise an error.

[raw_file_manifest.json](raw_file_manifest.json) records the original file hashes and row counts. [validation_report.json](validation_report.json) records generated output hashes, exact model columns, and preserved row counts.
