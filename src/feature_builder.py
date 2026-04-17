import pandas as pd

from src.utils import CATEGORICAL_FEATURES


def build_tanshi_score(df: pd.DataFrame) -> pd.DataFrame:
    """Build the core phlegm-dampness score using the source score column available in this dataset.

    这是后续题目最核心的变量之一，所以在清洗层显式产出它，
    后面做特征筛选、风险分层时就不需要每次再手工找原始列。
    """
    built_df = df.copy()

    # 第一版的关键假设：
    # 当前附件数据没有单独的“体质积分总列”，而是九种体质各有一个得分列。
    # 因此这里直接把“痰湿质”对应的标准化列 tanshi_score_source 作为痰湿积分来源。
    if "tanshi_score_source" in built_df.columns:
        built_df["tanshi_score"] = pd.to_numeric(built_df["tanshi_score_source"], errors="coerce")
    elif "constitution_score" in built_df.columns:
        # 这个兼容分支是为了以后如果换成别的格式相近数据表时，主流程不需要大改。
        built_df["tanshi_score"] = pd.to_numeric(built_df["constitution_score"], errors="coerce")
    else:
        built_df["tanshi_score"] = pd.NA

    return built_df


def build_activity_score(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Rebuild activity_score from adl and iadl, while keeping mismatch metadata for validation.

    按规格要求，活动能力总分应等于 adl + iadl。
    所以第一版把重建后的结果视为标准值，原表总分只用于校验。
    """
    built_df = df.copy()
    mismatch_count = 0

    adl_series = pd.to_numeric(built_df.get("adl"), errors="coerce").fillna(0)
    iadl_series = pd.to_numeric(built_df.get("iadl"), errors="coerce").fillna(0)
    computed_score = adl_series + iadl_series

    if "activity_score_raw" in built_df.columns:
        # 如果原始表里已经有总分列，就记录和标准重建值的差异数量。
        raw_series = pd.to_numeric(built_df["activity_score_raw"], errors="coerce")
        mismatch_count = int((raw_series.fillna(-1) != computed_score.fillna(-1)).sum())

    built_df["activity_score"] = computed_score
    return built_df, {"activity_score_mismatch_count": mismatch_count}


def split_feature_types(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Split the DataFrame columns into numeric and categorical lists for later reuse.

    这两个列表会在缺失值处理、summary 输出、后续建模中反复用到。
    """
    categorical_features = [column for column in df.columns if column in CATEGORICAL_FEATURES]
    numeric_features = [
        column
        for column in df.columns
        if column not in categorical_features and pd.api.types.is_numeric_dtype(df[column])
    ]
    return numeric_features, categorical_features
