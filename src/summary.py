from pathlib import Path

import pandas as pd

from src.utils import FIELD_DESCRIPTIONS


def generate_summary(
    cleaned_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    input_path: Path,
    missing_stats: dict,
    outlier_stats: dict,
    validation_results: dict,
    mapping_records: list[dict[str, str]],
    numeric_features: list[str],
    categorical_features: list[str],
) -> dict[str, pd.DataFrame | str]:
    """Assemble all summary tables and a plain-text log from the pipeline outputs.

    之所以把摘要逻辑拆出来，是为了让 main.py 更像一个“流程总控”，
    而不是把所有输出细节都堆在入口文件里。
    """
    missing_report = pd.DataFrame(
        [
            {
                "column": column,
                "missing_before": details.get("missing_before", 0),
                "strategy": details.get("strategy", ""),
                "filled_with": details.get("filled_with", ""),
            }
            for column, details in missing_stats.items()
        ]
    )
    if missing_report.empty:
        missing_report = pd.DataFrame(columns=["column", "missing_before", "strategy", "filled_with"])

    summary_rows = [
        {"metric": "input_file", "value": str(input_path)},
        {"metric": "row_count", "value": int(len(cleaned_df))},
        {"metric": "column_count", "value": int(len(cleaned_df.columns))},
        {"metric": "raw_column_count", "value": int(len(raw_df.columns))},
        {"metric": "missing_columns_filled", "value": int(len(missing_stats))},
        {
            "metric": "outlier_columns_processed",
            "value": int(sum(1 for details in outlier_stats.values() if details.get("clipped_count", 0) >= 0)),
        },
        {
            "metric": "outlier_values_clipped",
            "value": int(sum(int(details.get("clipped_count", 0)) for details in outlier_stats.values())),
        },
        {"metric": "numeric_feature_count", "value": int(len(numeric_features))},
        {"metric": "categorical_feature_count", "value": int(len(categorical_features))},
        {"metric": "numeric_features", "value": ", ".join(numeric_features)},
        {"metric": "categorical_features", "value": ", ".join(categorical_features)},
    ]

    for group_name, group_result in validation_results.items():
        if isinstance(group_result, dict):
            for key, value in group_result.items():
                if isinstance(value, dict):
                    summary_rows.append(
                        {
                            "metric": f"{group_name}.{key}.issues",
                            "value": int(
                                value.get("out_of_range_count", value.get("missing_count", value.get("issue_count", 0)))
                            ),
                        }
                    )
                else:
                    summary_rows.append({"metric": f"{group_name}.{key}", "value": value})

    summary_report = pd.DataFrame(summary_rows)

    feature_info_rows: list[dict[str, str]] = []
    mapping_lookup = {item["standard_name"]: item["original_name"] for item in mapping_records}
    key_fields = {"tanshi_score", "adl", "iadl", "activity_score", "tc", "tg", "ldl", "hdl", "glucose", "uric_acid", "bmi"}
    for column in cleaned_df.columns:
        # 这里的 field_type 是“建模用途上的分类”，不是 pandas 的底层 dtype。
        feature_type = "categorical" if column in categorical_features else "numeric"
        if column == "sample_id":
            feature_type = "identifier"
        feature_info_rows.append(
            {
                "original_name": mapping_lookup.get(column, column),
                "standard_name": column,
                "field_type": feature_type,
                "description": FIELD_DESCRIPTIONS.get(column, "Retained from the source data for downstream modeling."),
                "is_key_field": "yes" if column in key_fields else "no",
            }
        )
    feature_info = pd.DataFrame(feature_info_rows)

    log_lines = [
        "Data cleaning log",
        f"Input file: {input_path}",
        f"Rows: {len(cleaned_df)}",
        f"Columns: {len(cleaned_df.columns)}",
        f"Missing columns handled: {len(missing_stats)}",
        f"Outlier columns processed: {len(outlier_stats)}",
        f"Outlier values clipped: {sum(int(details.get('clipped_count', 0)) for details in outlier_stats.values())}",
        f"Activity score raw mismatch count: {validation_results.get('consistency_checks', {}).get('activity_score_mismatch_count', 0)}",
    ]

    return {
        "missing_report": missing_report,
        "summary_report": summary_report,
        "feature_info": feature_info,
        "cleaning_log": "\n".join(log_lines) + "\n",
    }


def save_summary(project_root: Path, cleaned_df: pd.DataFrame, outputs: dict[str, pd.DataFrame | str]) -> None:
    """Persist the cleaned dataset, summary tables, and plain-text log to disk."""
    cleaned_df.to_csv(project_root / "data" / "processed" / "cleaned_data.csv", index=False, encoding="utf-8-sig")
    outputs["missing_report"].to_csv(
        project_root / "output" / "tables" / "missing_report.csv", index=False, encoding="utf-8-sig"
    )
    outputs["summary_report"].to_csv(
        project_root / "output" / "tables" / "summary_report.csv", index=False, encoding="utf-8-sig"
    )
    outputs["feature_info"].to_csv(
        project_root / "output" / "tables" / "feature_info.csv", index=False, encoding="utf-8-sig"
    )
    (project_root / "output" / "logs" / "cleaning_log.txt").write_text(
        str(outputs["cleaning_log"]),
        encoding="utf-8",
    )
