import json
from pathlib import Path
from typing import Any


# 这一份映射表是整个清洗工程的关键基础设施。
# 它不是通用翻译表，而是专门服务这道题后续三问的字段标准化表。
DEFAULT_COLUMN_MAPPING = {
    "样本ID": "sample_id",
    "体质标签": "constitution_type",
    "平和质": "pinghe_score",
    "气虚质": "qixu_score",
    "阳虚质": "yangxu_score",
    "阴虚质": "yinxu_score",
    "痰湿质": "tanshi_score_source",
    "湿热质": "shire_score",
    "血瘀质": "xueyu_score",
    "气郁质": "qiyu_score",
    "特禀质": "tebing_score",
    "ADL用厕": "adl_toilet",
    "ADL吃饭": "adl_eating",
    "ADL步行": "adl_walking",
    "ADL穿衣": "adl_dressing",
    "ADL洗澡": "adl_bathing",
    "ADL总分": "adl",
    "IADL购物": "iadl_shopping",
    "IADL做饭": "iadl_cooking",
    "IADL理财": "iadl_finance",
    "IADL交通": "iadl_transport",
    "IADL服药": "iadl_medication",
    "IADL总分": "iadl",
    "活动量表总分（ADL总分+IADL总分）": "activity_score_raw",
    "HDL-C（高密度脂蛋白）": "hdl",
    "LDL-C（低密度脂蛋白）": "ldl",
    "TG（甘油三酯）": "tg",
    "TC（总胆固醇）": "tc",
    "空腹血糖": "glucose",
    "血尿酸": "uric_acid",
    "BMI": "bmi",
    "高血脂症二分类标签": "hyperlipidemia",
    "血脂异常分型标签（确诊病例）": "dyslipidemia_type",
    "年龄组": "age_group",
    "性别": "gender",
    "吸烟史": "smoking",
    "饮酒史": "drinking",
}

# 第一版配置尽量小。
# 这些选项已经足够把比赛数据清洗流程跑通。
DEFAULT_CONFIG = {
    "input_path": "",
    "sheet_name": 0,
    "keep_all_columns": True,
    "scaling": "none",
    "column_mapping": DEFAULT_COLUMN_MAPPING,
}

# 这些列在当前比赛语义中更适合保留为整数编码或整数分值。
DEFAULT_INT_FEATURES = {
    "sample_id",
    "constitution_type",
    "pinghe_score",
    "qixu_score",
    "yangxu_score",
    "yinxu_score",
    "tanshi_score_source",
    "shire_score",
    "xueyu_score",
    "qiyu_score",
    "tebing_score",
    "tanshi_score",
    "adl_toilet",
    "adl_eating",
    "adl_walking",
    "adl_dressing",
    "adl_bathing",
    "adl",
    "iadl_shopping",
    "iadl_cooking",
    "iadl_finance",
    "iadl_transport",
    "iadl_medication",
    "iadl",
    "activity_score_raw",
    "activity_score",
    "hyperlipidemia",
    "dyslipidemia_type",
    "age_group",
    "gender",
    "smoking",
    "drinking",
}

# 血脂、血糖、BMI 等本来就是连续指标，保留 float 更自然。
DEFAULT_FLOAT_FEATURES = {
    "hdl",
    "ldl",
    "tg",
    "tc",
    "glucose",
    "uric_acid",
    "bmi",
}

# 注意：这里的 categorical 是“建模意义上的分类变量”，不是 pandas category dtype。
CATEGORICAL_FEATURES = {
    "constitution_type",
    "hyperlipidemia",
    "dyslipidemia_type",
    "age_group",
    "gender",
    "smoking",
    "drinking",
}

# 这些列会执行 IQR 截断。
OUTLIER_COLUMNS = [
    "tc",
    "tg",
    "ldl",
    "hdl",
    "glucose",
    "uric_acid",
    "bmi",
    "adl",
    "iadl",
    "activity_score",
    "tanshi_score",
]

# 这里的文本会写入 feature_info.csv，帮助你把标准字段和业务含义对上。
FIELD_DESCRIPTIONS = {
    "sample_id": "Sample identifier retained for row tracking.",
    "constitution_type": "Main constitution label used in downstream modeling.",
    "tanshi_score": "Phlegm-dampness score used as a core feature in later questions.",
    "tanshi_score_source": "Original phlegm-dampness constitution score from the source table.",
    "adl": "ADL total score from the source table.",
    "iadl": "IADL total score from the source table.",
    "activity_score": "Rebuilt activity score equal to adl + iadl.",
    "activity_score_raw": "Original activity score column for consistency checks only.",
    "tc": "Total cholesterol.",
    "tg": "Triglycerides.",
    "ldl": "Low-density lipoprotein cholesterol.",
    "hdl": "High-density lipoprotein cholesterol.",
    "glucose": "Fasting blood glucose.",
    "uric_acid": "Blood uric acid.",
    "bmi": "Body mass index.",
    "hyperlipidemia": "Binary hyperlipidemia label.",
    "dyslipidemia_type": "Subtype label for diagnosed lipid abnormality cases.",
    "age_group": "Age group code in the original dataset.",
    "gender": "Gender code in the original dataset.",
    "smoking": "Smoking history label.",
    "drinking": "Drinking history label.",
}


def load_config(config_path: Path) -> dict[str, Any]:
    """Load config from a JSON-compatible YAML file and fall back to defaults on failure.

    v1 为了尽量少依赖第三方库，优先把 config 当作 JSON 读取。
    如果环境里恰好安装了 PyYAML，也兼容标准 YAML。
    """
    if not config_path.exists():
        return DEFAULT_CONFIG.copy()

    raw_text = config_path.read_text(encoding="utf-8").strip()
    if not raw_text:
        return DEFAULT_CONFIG.copy()

    try:
        config = json.loads(raw_text)
    except json.JSONDecodeError:
        try:
            import yaml  # type: ignore

            config = yaml.safe_load(raw_text) or {}
        except Exception:
            return DEFAULT_CONFIG.copy()

    if not isinstance(config, dict):
        return DEFAULT_CONFIG.copy()

    merged = DEFAULT_CONFIG.copy()
    merged.update(config)
    merged["column_mapping"] = {
        **DEFAULT_COLUMN_MAPPING,
        **config.get("column_mapping", {}),
    }
    return merged


def ensure_directories(project_root: Path) -> None:
    """Create the minimal output folders required by the pipeline."""
    required_dirs = [
        project_root / "data" / "processed",
        project_root / "output" / "tables",
        project_root / "output" / "logs",
        project_root / "output" / "reports",
        project_root / "src",
        project_root / "config",
    ]
    for directory in required_dirs:
        directory.mkdir(parents=True, exist_ok=True)


def find_input_file(project_root: Path, configured_path: str | None = None) -> Path | None:
    """Locate the source Excel file without hard-coding the Chinese filename.

    Search order:
    1. configured path
    2. project root
    3. clean/ directory
    """
    candidate_paths: list[Path] = []
    if configured_path:
        candidate_paths.append(Path(configured_path))
        candidate_paths.append(project_root / configured_path)

    search_dirs = [project_root, project_root / "clean"]
    for directory in search_dirs:
        if directory.exists():
            candidate_paths.extend(sorted(directory.glob("*.xlsx")))

    for path in candidate_paths:
        if path.exists() and path.is_file():
            return path
    return None
