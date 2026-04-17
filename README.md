# MATHORCUP 数据清洗项目说明

这是一个为当前建模比赛题目准备的最小可运行数据清洗项目。
它的目标不是做通用数据平台，而是把 `附件1：样例数据.xlsx` 清洗成后续问题一、问题二、问题三都能直接复用的标准化数据表。

## 这个项目能做什么

运行后会自动完成下面这些事：

1. 找到原始 Excel 文件
2. 读取数据表
3. 把中文列名统一成英文列名
4. 识别并填充缺失值
5. 把关键字段转成稳定的数据类型
6. 构造 `tanshi_score` 和 `activity_score`
7. 对核心数值列做 IQR 异常值截断
8. 检查关键字段是否合理
9. 输出清洗后的数据和说明文件

## 目录结构

```text
MATHORCUP/
├─ clean/
│  ├─ main.py
│  └─ 附件1：样例数据.xlsx
├─ config/
│  └─ config.yaml
├─ data/
│  └─ processed/
│     └─ cleaned_data.csv
├─ output/
│  ├─ logs/
│  │  └─ cleaning_log.txt
│  ├─ reports/
│  └─ tables/
│     ├─ feature_info.csv
│     ├─ missing_report.csv
│     └─ summary_report.csv
├─ src/
│  ├─ cleaner.py
│  ├─ data_loader.py
│  ├─ feature_builder.py
│  ├─ summary.py
│  ├─ utils.py
│  └─ validator.py
└─ main.py
```

## 怎么运行

在仓库根目录执行：

```bash
python main.py
```

如果你当前在 IDE 里打开的是 `clean/main.py`，也可以直接运行它：

```bash
python clean/main.py
```

## 主流程怎么理解

[main.py](/d:/MATHORCUP/main.py) 是整个清洗流程的总入口。

它按下面顺序执行：

1. 创建输出目录
2. 读取配置
3. 自动寻找 Excel 文件
4. 读取原始数据
5. 重命名列名
6. 处理缺失值
7. 转换类型
8. 构造关键特征
9. 截断异常值
10. 做数据校验
11. 输出结果文件

你可以把它理解成“调度器”，真正的细节逻辑都拆到了 `src/` 目录下。

## 每个模块是做什么的

### `src/data_loader.py`

负责读取 Excel 和列名标准化。

- `load_excel()`
- `rename_columns()`

### `src/cleaner.py`

负责基础清洗动作。

- `handle_missing()`
- `convert_types()`
- `handle_outliers()`
- `apply_scaling()`

### `src/feature_builder.py`

负责构造比赛后面要用的关键变量。

- `build_tanshi_score()`
- `build_activity_score()`
- `split_feature_types()`

### `src/validator.py`

负责做基础合理性检查。

- `check_ranges()`
- `check_missing()`
- `check_consistency()`

### `src/summary.py`

负责生成最终交付文件。

- `generate_summary()`
- `save_summary()`

### `src/utils.py`

负责放公共常量和配置。

包括：

- 列名映射表
- 默认配置
- 默认整数字段/浮点字段
- 异常值处理列
- 字段说明
- 自动找输入文件的工具函数

## 关键字段说明

下面这些字段是后续建模最值得优先关注的：

- `constitution_type`：体质标签
- `tanshi_score`：痰湿积分，当前版本直接来自原始表中的“痰湿质”列
- `adl`：ADL 总分
- `iadl`：IADL 总分
- `activity_score`：活动能力总分，按 `adl + iadl` 重建
- `tc`：总胆固醇
- `tg`：甘油三酯
- `ldl`：低密度脂蛋白
- `hdl`：高密度脂蛋白
- `glucose`：空腹血糖
- `uric_acid`：血尿酸
- `bmi`：体重指数
- `hyperlipidemia`：高血脂二分类标签

## 第一版中的关键假设

为了先保证项目能跑、结构清晰，这一版做了几个简单假设：

1. 原始 Excel 默认读取第一个 sheet
2. `tanshi_score` 直接取“痰湿质”这一列
3. `activity_score` 以 `adl + iadl` 为标准值
4. 默认保留全部原始字段的标准化版本，不急着删列
5. 标准化默认关闭，留到建模阶段决定

这些假设都已经尽量写进代码注释里了，后面改起来会比较容易。

## 输出文件怎么看

`data/processed/cleaned_data.csv`
这是最重要的结果文件，后续建模优先从这里读。

`output/tables/missing_report.csv`
记录哪些列做过缺失填充，以及用了什么策略。

`output/tables/summary_report.csv`
记录样本数、列数、异常值截断次数、数值列数量等总览信息。

`output/tables/feature_info.csv`
最适合快速理解字段，里面有原始字段名、标准字段名、字段类型、字段说明、是否关键字段。

`output/logs/cleaning_log.txt`
这是简化版运行日志。

## 推荐阅读顺序

如果你想快速看懂代码，我建议按这个顺序读：

1. [main.py](/d:/MATHORCUP/main.py)
2. [src/utils.py](/d:/MATHORCUP/src/utils.py)
3. [src/feature_builder.py](/d:/MATHORCUP/src/feature_builder.py)
4. [src/cleaner.py](/d:/MATHORCUP/src/cleaner.py)
5. [src/validator.py](/d:/MATHORCUP/src/validator.py)
6. [src/summary.py](/d:/MATHORCUP/src/summary.py)

## 下一步可以做什么

1. 直接从 `cleaned_data.csv` 生成问题一建模用的 `X` 和 `y`
2. 按年龄组、性别做分组填充
3. 补更细的医学规则校验
4. 输出 Markdown 版数据报告，方便后续写论文
