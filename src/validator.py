import pandas as pd


def check_ranges(df: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    """Check whether core biomarkers and scores stay inside loose expected ranges.

    这些范围设置得比较宽松。
    目的只是抓明显可疑值，不是做严格医学诊断。
    """
    rules = {
        "tc": (1.0, 20.0),
        "tg": (0.1, 20.0),
        "ldl": (0.1, 15.0),
        "hdl": (0.1, 5.0),
        "glucose": (1.0, 30.0),
        "uric_acid": (50.0, 1000.0),
        "bmi": (10.0, 60.0),
        "adl": (0.0, 100.0),
        "iadl": (0.0, 100.0),
        "activity_score": (0.0, 200.0),
        "tanshi_score": (0.0, 100.0),
    }
    results: dict[str, dict[str, float | int]] = {}

    for column, (lower, upper) in rules.items():
        if column not in df.columns:
            continue

        series = pd.to_numeric(df[column], errors="coerce")
        invalid_mask = (series < lower) | (series > upper)
        results[column] = {
            "lower_bound": lower,
            "upper_bound": upper,
            "out_of_range_count": int(invalid_mask.sum()),
        }

    return results


def check_missing(df: pd.DataFrame) -> dict[str, int]:
    """Report missing counts in the key fields that later modeling is expected to consume."""
    key_columns = [
        "tanshi_score",
        "adl",
        "iadl",
        "activity_score",
        "tc",
        "tg",
        "ldl",
        "hdl",
        "glucose",
        "uric_acid",
        "bmi",
        "hyperlipidemia",
        "constitution_type",
    ]
    return {column: int(df[column].isna().sum()) for column in key_columns if column in df.columns}


def check_consistency(df: pd.DataFrame, consistency_meta: dict[str, int] | None = None) -> dict[str, int]:
    """Check whether rebuilt activity scores remain consistent with their components."""
    results = consistency_meta.copy() if consistency_meta else {}

    if {"adl", "iadl", "activity_score"}.issubset(df.columns):
        # 再做一次自校验，防止后续流程不小心改坏 activity_score。
        rebuilt = pd.to_numeric(df["adl"], errors="coerce").fillna(0) + pd.to_numeric(
            df["iadl"], errors="coerce"
        ).fillna(0)
        actual = pd.to_numeric(df["activity_score"], errors="coerce").fillna(0)
        results["activity_score_self_check_mismatch_count"] = int((rebuilt != actual).sum())

    return results
