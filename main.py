from pathlib import Path

from src.cleaner import apply_scaling, convert_types, handle_missing, handle_outliers
from src.data_loader import load_excel, rename_columns
from src.feature_builder import (
    build_activity_score,
    build_tanshi_score,
    split_feature_types,
)
from src.summary import generate_summary, save_summary
from src.utils import (
    DEFAULT_CONFIG,
    DEFAULT_FLOAT_FEATURES,
    DEFAULT_INT_FEATURES,
    OUTLIER_COLUMNS,
    ensure_directories,
    find_input_file,
    load_config,
)
from src.validator import check_consistency, check_missing, check_ranges


def main() -> None:
    """Run the end-to-end cleaning pipeline for the modeling dataset."""
    # 项目根目录就是当前 main.py 所在目录。
    # 后续所有路径都从这里展开，能避免不同启动方式下的相对路径混乱。
    project_root = Path(__file__).resolve().parent
    ensure_directories(project_root)

    # 读取最小配置。
    # 第一版刻意保持简单，只保留输入路径、sheet、是否缩放等几个核心开关。
    config = load_config(project_root / "config" / "config.yaml")
    merged_config = {**DEFAULT_CONFIG, **config}

    # 自动定位原始 Excel。
    # 优先使用配置路径，找不到时再扫描根目录和 clean/ 目录。
    input_path = find_input_file(
        project_root=project_root,
        configured_path=merged_config.get("input_path"),
    )
    if input_path is None:
        raise FileNotFoundError("No Excel file was found in the project root or clean/ directory.")

    # Step 1-2: 读取 Excel 并标准化列名。
    raw_df = load_excel(input_path, sheet_name=merged_config.get("sheet_name", 0))
    cleaned_df, mapping_records = rename_columns(raw_df, merged_config.get("column_mapping", {}))

    # Step 3: 先粗分数值列/分类列，方便决定缺失值填充策略。
    numeric_features, categorical_features = split_feature_types(cleaned_df)
    cleaned_df, missing_stats = handle_missing(cleaned_df, numeric_features, categorical_features)

    # Step 4: 强制统一关键字段类型，保证后续建模可直接使用。
    cleaned_df = convert_types(
        cleaned_df,
        int_features=DEFAULT_INT_FEATURES,
        float_features=DEFAULT_FLOAT_FEATURES,
        categorical_features=categorical_features,
    )

    # Step 5: 构造比赛后续三问最常用的衍生字段。
    cleaned_df = build_tanshi_score(cleaned_df)
    cleaned_df, consistency_meta = build_activity_score(cleaned_df)

    # 新增特征后，重新识别字段类型。
    numeric_features, categorical_features = split_feature_types(cleaned_df)

    # Step 6: 用 IQR 截断异常值，但保留全部样本。
    cleaned_df, outlier_stats = handle_outliers(cleaned_df, OUTLIER_COLUMNS)

    # 标准化默认关闭。
    # 这里保留接口，是为了后续建模阶段少改主流程。
    cleaned_df = apply_scaling(
        cleaned_df,
        scaling=merged_config.get("scaling", "none"),
        columns=[col for col in numeric_features if col in cleaned_df.columns and col != "sample_id"],
    )

    # Step 7: 做三类校验。
    validation_results = {
        "range_checks": check_ranges(cleaned_df),
        "missing_checks": check_missing(cleaned_df),
        "consistency_checks": check_consistency(cleaned_df, consistency_meta),
    }

    # Step 8-9: 生成并保存结果文件。
    outputs = generate_summary(
        cleaned_df=cleaned_df,
        raw_df=raw_df,
        input_path=input_path,
        missing_stats=missing_stats,
        outlier_stats=outlier_stats,
        validation_results=validation_results,
        mapping_records=mapping_records,
        numeric_features=numeric_features,
        categorical_features=categorical_features,
    )
    save_summary(project_root=project_root, cleaned_df=cleaned_df, outputs=outputs)

    # 控制台只打印最关键的信息，避免运行时输出过长。
    print("Cleaning finished successfully.")
    print(f"Input file: {input_path}")
    print(f"Rows: {len(cleaned_df)}, Columns: {len(cleaned_df.columns)}")
    print(f"Output CSV: {project_root / 'data' / 'processed' / 'cleaned_data.csv'}")


if __name__ == "__main__":
    main()
