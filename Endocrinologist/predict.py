"""Portable Endocrinologist prediction using frozen JSON and the standard library."""

import argparse
import json
import math
from pathlib import Path

DEFAULT_MODEL = Path(__file__).resolve().parent / "model" / "endocrinologist_model.json"


def normalize(value, artifact):
    if value is None:
        return None
    text = " ".join(str(value).strip().lower().split())
    for dash in "\u2010\u2011\u2012\u2013\u2014\u2212":
        text = text.replace(dash, "-")
    return None if text in artifact["missing_policy"]["accepted_labels"] else text


def number(value, name, artifact, *, whole=False):
    normalized = normalize(value, artifact)
    if normalized is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a number")
    try:
        result = float(normalized)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} must be a number") from error
    if not math.isfinite(result) or (whole and not result.is_integer()):
        raise ValueError(f"{name} must be a finite {'whole ' if whole else ''}number")
    return result


def prepare_answers(values, artifact):
    answers = dict(values)
    age = number(values.get("age"), "age", artifact, whole=True)
    if age is not None:
        if not 20 <= age < 80:
            raise ValueError("Endocrinologist v1 supports ages 20-79 only")
        if "age_band" not in answers:
            answers["age_band"] = "20-39" if age < 40 else "40-59" if age < 60 else "60-79"
    diagnosed = number(values.get("diagnosis_age"), "diagnosis_age", artifact, whole=True)
    if diagnosed is not None:
        if diagnosed < 0 or (age is not None and diagnosed > age):
            raise ValueError("diagnosis_age must be nonnegative and no greater than current age")
        if "duration_band" not in answers and age is not None:
            duration = age - diagnosed
            answers["duration_band"] = "0-4" if duration < 5 else "5-9" if duration < 10 else "10-19" if duration < 20 else "20+"
    if values.get("pregnant") is True:
        answers["bmi_cat"] = None
    if "bmi_cat" not in answers:
        bmi = number(values.get("bmi"), "BMI", artifact)
        if bmi is None:
            height = number(values.get("height"), "height", artifact)
            weight = number(values.get("weight"), "weight", artifact)
            if height is not None and weight is not None:
                hf = {"cm": 0.01, "m": 1, "in": 0.0254, "ft": 0.3048}
                wf = {"kg": 1, "lb": 0.45359237, "lbs": 0.45359237}
                hu, wu = values.get("height_unit", "cm"), values.get("weight_unit", "kg")
                if hu not in hf or wu not in wf:
                    raise ValueError("Unsupported height/weight unit")
                if height <= 0 or weight <= 0:
                    raise ValueError("Height and weight must be positive")
                bmi = weight * wf[wu] / (height * hf[hu]) ** 2
        if bmi is not None:
            if not math.isfinite(bmi) or bmi <= 0:
                raise ValueError("BMI must be a positive finite number")
            answers["bmi_cat"] = "underweight" if bmi < 18.5 else "healthy" if bmi < 25 else "overweight" if bmi < 30 else "obese"
    return answers


def encode_answers(values, artifact):
    answers = prepare_answers(values, artifact)
    result, missing = {}, []
    for name in artifact["input_fields"]:
        spec = artifact["encoding_fields"][name]
        value = normalize(answers.get(name), artifact)
        if name == "sex" and value in artifact["missing_policy"]["sex_extra_missing"]:
            value = None
        value = spec.get("aliases", {}).get(value, value)
        if value is None:
            missing.append(name)
            continue
        if spec["encoding"] == "one_hot":
            if value not in [category["value"] for category in spec["categories"]]:
                raise ValueError(f"{name}: unrecognized category {value!r}")
            result.update({category["output_column"]: int(value == category["value"])
                           for category in spec["categories"]})
        else:
            codes = artifact["binary_input_codes"] if spec["encoding"] == "binary" else spec["codes"]
            if value not in codes:
                raise ValueError(f"{name}: unrecognized answer {value!r}")
            result[spec["output_column"]] = codes[value]
    if missing:
        raise ValueError("Endocrinologist v1 requires complete inputs; missing: " + ", ".join(missing))
    return [result[column] for column in artifact["feature_order"]]


def predict_coded(coded, artifact):
    if len(coded) != len(artifact["feature_order"]):
        raise ValueError("Wrong number of coded features")
    try:
        finite = all(math.isfinite(float(value)) for value in coded)
    except (TypeError, ValueError) as error:
        raise ValueError("Coded inputs must be finite numbers") from error
    if not finite:
        raise ValueError("Coded inputs must be finite numbers")
    values = dict(zip(artifact["feature_order"], coded))
    for name, spec in artifact["encoding_fields"].items():
        if spec["encoding"] == "one_hot":
            group = [values[category["output_column"]] for category in spec["categories"]]
            if any(value not in (0, 1) for value in group) or sum(group) != 1:
                raise ValueError(f"{name}: invalid one-hot values")
        else:
            allowed = (0, 1) if spec["encoding"] == "binary" else list(spec["codes"].values())
            if values[spec["output_column"]] not in allowed:
                raise ValueError(f"{name}: invalid coded value")
    scaled = [float(value) * factor for value, factor in zip(coded, artifact["scaling_multipliers"])]
    distances = [math.sqrt(sum((value - center) ** 2 for value, center in zip(scaled, centroid)))
                 for centroid in artifact["centroids_scaled"]]
    index = min(range(len(distances)), key=distances.__getitem__)
    cluster_id = index + artifact["cluster_id_offset"]
    return {
        "cluster_id": cluster_id, "cluster": f"C{cluster_id}", "distance_to_centroid": distances[index],
        "distances_by_cluster": {f"C{i + artifact['cluster_id_offset']}": value for i, value in enumerate(distances)},
        "coded_features": dict(zip(artifact["feature_order"], coded)),
        "model_version": artifact["model_version"], "codebook_version": artifact["codebook_version"],
    }


def predict(values, model_path=DEFAULT_MODEL):
    artifact = json.loads(Path(model_path).read_text())
    return predict_coded(encode_answers(values, artifact), artifact)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="JSON answers or actual user measurements")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--example", action="store_true")
    args = parser.parse_args()
    if args.example:
        values = {"age": 53, "sex": "Female", "height": 175, "weight": 84,
                  "diagnosis_age": 39, "insulin": "No"}
    elif args.input:
        values = json.loads(args.input.read_text())
    else:
        parser.error("Provide --input or --example")
    print(json.dumps(predict(values, args.model), indent=2))


if __name__ == "__main__":
    main()
