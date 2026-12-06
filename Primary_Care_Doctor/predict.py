"""Portable Primary Care Doctor prediction from frozen JSON, using only the standard library."""

import argparse
import json
import math
from pathlib import Path

DEFAULT_MODEL = Path(__file__).resolve().parent / "model" / "primary_care_doctor_model.json"


def normalize(value, artifact):
    if value is None:
        return None
    text = " ".join(str(value).strip().lower().split())
    for dash in "\u2010\u2011\u2012\u2013\u2014\u2212":
        text = text.replace(dash, "-")
    return None if text in artifact["missing_policy"]["accepted_labels"] else text


def prepare_answers(values):
    answers = dict(values)
    if values.get("pregnant") is True:
        answers["bmi_cat"] = None
    if "age_band" not in answers and values.get("age") is not None:
        age = float(values["age"])
        if not math.isfinite(age) or age < 20 or not age.is_integer():
            raise ValueError("age must be a whole number of years, at least 20")
        answers["age_band"] = "20-39" if age < 40 else "40-59" if age < 60 else "60-79" if age < 80 else "80+"
    if "bmi_cat" not in answers:
        bmi = values.get("bmi")
        if bmi is None and values.get("height") is not None and values.get("weight") is not None:
            hfactor = {"cm": 0.01, "m": 1, "in": 0.0254, "ft": 0.3048}
            wfactor = {"kg": 1, "lb": 0.45359237, "lbs": 0.45359237}
            hu, wu = values.get("height_unit", "cm"), values.get("weight_unit", "kg")
            if hu not in hfactor or wu not in wfactor:
                raise ValueError("Unsupported height/weight unit")
            height, weight = float(values["height"]), float(values["weight"])
            if not all(math.isfinite(value) and value > 0 for value in (height, weight)):
                raise ValueError("Height and weight must be positive finite numbers")
            bmi = weight * wfactor[wu] / (height * hfactor[hu]) ** 2
        if bmi is not None:
            bmi = float(bmi)
            if not math.isfinite(bmi) or bmi <= 0:
                raise ValueError("BMI must be a positive finite number")
            answers["bmi_cat"] = "underweight" if bmi < 18.5 else "healthy" if bmi < 25 else "overweight" if bmi < 30 else "obese"
    return answers


def ordered_vectors(spec):
    """All valid complete vectors for one ordered-step field."""
    ordinary = [
        [int(category["rank"] >= step["minimum_rank"]) for step in spec["step_columns"]] + [0]
        for category in spec["ordered_categories"]
    ]
    special = spec["special_response"]
    return ordinary + [[special["step_fill_value"]] * len(spec["step_columns"]) + [1]]


def encode_answers(values, artifact):
    answers = prepare_answers(values)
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
        kind = spec["encoding"]
        if kind == "one_hot":
            if value not in [category["value"] for category in spec["categories"]]:
                raise ValueError(f"{name}: unrecognized category {value!r}")
            result.update({category["output_column"]: int(value == category["value"])
                           for category in spec["categories"]})
        elif kind == "ordered_steps":
            special = spec["special_response"]
            ranks = {category["value"]: category["rank"] for category in spec["ordered_categories"]}
            if value == special["value"]:
                result.update({step["output_column"]: special["step_fill_value"]
                               for step in spec["step_columns"]})
                result[special["output_column"]] = 1
            elif value in ranks:
                result.update({step["output_column"]: int(ranks[value] >= step["minimum_rank"])
                               for step in spec["step_columns"]})
                result[special["output_column"]] = 0
            else:
                raise ValueError(f"{name}: unrecognized category {value!r}")
        elif kind in ("ordinal", "binary"):
            codes = artifact["binary_input_codes"] if kind == "binary" else spec["codes"]
            if value not in codes:
                raise ValueError(f"{name}: unrecognized answer {value!r}")
            result[spec["output_column"]] = codes[value]
        else:
            raise ValueError(f"Unknown encoding {kind!r}")
    if missing:
        raise ValueError("Primary Care Doctor v1 requires complete inputs; missing: " + ", ".join(missing))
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
        kind = spec["encoding"]
        if kind == "one_hot":
            group = [values[category["output_column"]] for category in spec["categories"]]
            if any(value not in (0, 1) for value in group) or sum(group) != 1:
                raise ValueError(f"{name}: invalid one-hot values")
        elif kind == "ordered_steps":
            group = [values[step["output_column"]] for step in spec["step_columns"]]
            group.append(values[spec["special_response"]["output_column"]])
            if group not in ordered_vectors(spec):
                raise ValueError(f"{name}: invalid ordered-step values")
        else:
            allowed = (0, 1) if kind == "binary" else list(spec["codes"].values())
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
                  "insulin": "Yes", "smoking": "former", "exercise30": "Yes", "hypertension": "No"}
    elif args.input:
        values = json.loads(args.input.read_text())
    else:
        parser.error("Provide --input or --example")
    print(json.dumps(predict(values, args.model), indent=2))


if __name__ == "__main__":
    main()
