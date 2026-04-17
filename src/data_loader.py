from pathlib import Path

import pandas as pd


def load_excel(path: Path, sheet_name: int | str = 0) -> pd.DataFrame:
    """Read the source Excel file into a DataFrame.

    第一版默认假设：
    - Excel 的第一行就是表头
    - 如果没特别配置，就读取第一个 sheet
    """
    return pd.read_excel(path, sheet_name=sheet_name)


def rename_columns(df: pd.DataFrame, mapping: dict[str, str]) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    """Rename columns from Chinese source names to stable English names.

    同时返回映射记录，供 feature_info.csv 使用。
    """
    renamed_df = df.rename(columns=mapping).copy()
    mapping_records: list[dict[str, str]] = []
    for original_name in df.columns:
        # 如果某个字段没有出现在映射表里，也仍然保留它。
        # 这样第一版尽量不丢信息，方便后续你继续探索数据。
        mapping_records.append(
            {
                "original_name": str(original_name),
                "standard_name": str(mapping.get(original_name, original_name)),
            }
        )
    return renamed_df, mapping_records
