import math

import pandas as pd


# 这些字符串都会被统一视作缺失值。
MISSING_TOKENS = {"", "NA", "na", "null", "NULL", "--", "None", "none"}


def handle_missing(
    df: pd.DataFrame,
    numeric_features: list[str],
    categorical_features: list[str],
) -> tuple[pd.DataFrame, dict[str, dict[str, int | float | str]]]:
    """Normalize missing tokens and fill numeric/categorical columns with simple defaults.

    v1 的默认策略：
    - 数值列 -> 中位数
    - 分类列 -> 众数

    这个策略不是最复杂的，但足够稳，也适合作为后续三问共用的基础版本。
    """
    cleaned_df = df.replace(list(MISSING_TOKENS), pd.NA).copy()
    stats: dict[str, dict[str, int | float | str]] = {}

    for column in cleaned_df.columns:
        before_missing = int(cleaned_df[column].isna().sum())
        if before_missing == 0:
            continue

        if column in numeric_features:
            # 数值列先强制转成 numeric，再计算中位数。
            # 这样能兼容“看起来是字符串、实际内容是数字”的情况。
            numeric_series = pd.to_numeric(cleaned_df[column], errors="coerce")
            fill_value = float(numeric_series.median()) if not numeric_series.dropna().empty else 0.0
            cleaned_df[column] = numeric_series.fillna(fill_value)
            stats[column] = {"missing_before": before_missing, "filled_with": fill_value, "strategy": "median"}
        else:
            # 分类列使用众数。
            # 如果整列都没有有效值，就退回 unknown，保证主流程继续可跑。
            mode_series = cleaned_df[column].mode(dropna=True)
            fill_value = mode_series.iloc[0] if not mode_series.empty else "unknown"
            cleaned_df[column] = cleaned_df[column].fillna(fill_value)
            strategy = "mode" if column in categorical_features else "mode_fallback"
            stats[column] = {"missing_before": before_missing, "filled_with": str(fill_value), "strategy": strategy}

    return cleaned_df, stats


def convert_types(
    df: pd.DataFrame,
    int_features: set[str],
    float_features: set[str],
    categorical_features: list[str],
) -> pd.DataFrame:
    """Convert core fields to stable numeric or categorical-friendly Python types.

    这一步的目标是把“可用于建模的数据类型”尽早固定下来，
    这样后面写统计分析和模型代码会顺很多。
    """
    converted_df = df.copy()

    for column in converted_df.columns:
        if column in int_features:
            # round() 用来处理 1.0 / 2.0 这类本质上是整数编码的列。
            converted_df[column] = pd.to_numeric(converted_df[column], errors="coerce").fillna(0).round().astype(int)
        elif column in float_features:
            converted_df[column] = pd.to_numeric(converted_df[column], errors="coerce").astype(float)
        elif column in categorical_features:
            converted_df[column] = pd.to_numeric(converted_df[column], errors="coerce").fillna(0).round().astype(int)

    return converted_df


def handle_outliers(
    df: pd.DataFrame,
    columns: list[str],
) -> tuple[pd.DataFrame, dict[str, dict[str, float | int]]]:
    """Clip extreme values with the IQR rule while keeping all rows.

    第一版不删除任何样本，只做截断。
    这样对比赛数据更稳，也避免后续三问因为样本数变化而重复处理。
    """
    clipped_df = df.copy()
    stats: dict[str, dict[str, float | int]] = {}

    for column in columns:
        if column not in clipped_df.columns:
            continue

        series = pd.to_numeric(clipped_df[column], errors="coerce")
        if series.dropna().empty:
            continue

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        if math.isclose(float(iqr), 0.0):
            # IQR 为 0 说明这一列太集中，没必要继续做异常值截断。
            continue

        lower = float(q1 - 1.5 * iqr)
        upper = float(q3 + 1.5 * iqr)
        clipped_series = series.clip(lower=lower, upper=upper)
        clipped_count = int((series != clipped_series).sum())

        clipped_df[column] = clipped_series
        stats[column] = {"lower_bound": lower, "upper_bound": upper, "clipped_count": clipped_count}

    return clipped_df, stats


def apply_scaling(df: pd.DataFrame, scaling: str, columns: list[str]) -> pd.DataFrame:
    """Apply optional simple scaling so the interface is ready for later modeling stages.

    默认仍然是 none。
    因为清洗阶段通常更适合输出“接近原始业务意义”的数据，
    标准化更常见于具体建模阶段。
    """
    if scaling not in {"none", "standard", "minmax"}:
        scaling = "none"

    if scaling == "none":
        return df

    scaled_df = df.copy()
    for column in columns:
        if column not in scaled_df.columns:
            continue

        series = pd.to_numeric(scaled_df[column], errors="coerce").astype(float)
        if series.dropna().empty:
            continue

        if scaling == "standard":
            # 手写标准化，避免第一版对 sklearn 形成强依赖。
            std = float(series.std(ddof=0))
            if math.isclose(std, 0.0):
                continue
            scaled_df[column] = (series - float(series.mean())) / std
        elif scaling == "minmax":
            min_value = float(series.min())
            max_value = float(series.max())
            if math.isclose(max_value - min_value, 0.0):
                continue
            scaled_df[column] = (series - min_value) / (max_value - min_value)

    return scaled_df
