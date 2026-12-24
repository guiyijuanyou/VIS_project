# 廖杰｜数据分析交接清单

分支 feat/data-clean-v1，schema 1.0，数据 clean-v1，算法 analysis-v1。原始工作簿与远端 main 22d4d8e 一致。校验值见 clean-v1/manifest.json 和 analysis-v1/analysis_manifest.json。

|阶段|可交付内容|待确认|
|---|---|---|
|A01–04 / H1、H2|[初检](../data/inventory.md)、[字典](../data/metrics.md)、[规则](../data/salary_rules.md)、50 条样例、全量 Parquet、5 组对照|周士博导入核对，陶嘉义核对标签与空值|
|A05–07 / H4|职位索引、20 个职位画像、190 对距离、371 个地区画像及相似列表|周士博复算并对接 API，陶嘉义验证全局提示|
|A08–09|[五题分析](question_mapping.md)、三个案例、离线图表、case_checks.json|100 条人工复核、真实界面逐项对照及 H5 截图|

## 直接使用已提交的数据

本分支已含清洗数据和算法结果。接入前可在装有数据依赖的环境中直接运行 `python -m unittest discover -s tests/data -v`，检查 18 个文件的校验值和统计结果。人工抽样请另存[薪资复核表](../data/薪资复核100条.xlsx)，填写后用 import_review.py 导入。仅需重新生成时才执行下方完整流程。

## 复现

使用 Python 3.12，依赖见 docs/data/runtime_versions.txt（另需 pandas 自带依赖 NumPy）。远端 requirements.txt 尚缺 jsonschema。交接包已含清洗数据，重新清洗时需仓库原文件 data/JobWanted.xlsx。

```powershell
python -m pip install -r docs/data/runtime_versions.txt
python scripts/clean_data.py
python scripts/profile_data.py
python scripts/build_profiles.py
python scripts/analyze_cases.py
python scripts/audit_source.py
python scripts/handoff_checks.py
python -m unittest discover -s tests/data -v
```

重新清洗的 Parquet 哈希与原清单一致。23 项测试通过。用各类别最小占比之和复算分布重叠度，核对全部职位对和地区前十，容差 1e-8。未代替接收人验收。[全量核查与人工复核说明](../data/source_audit.md)列出 100 条样本的填写和导入方法。全表自动核对通过，人工意见待填写。

## 给周士博和赵梓迪的核对文件

在项目根目录按相对路径读取。交接包不含原始工作簿，重新读取原表时使用仓库 data/JobWanted.xlsx。包内不含后端及前端代码。

- H1 使用 contracts/v1/data.schema.json 和 data/processed/clean-v1/sample_records.json。
- H2 使用 clean-v1/manifest.json、jobs_clean.parquet、reference_checks.json。analysis-v1/handoff_checks.json 的 h2_records 提供 10 条对照明细，含重复、高报价和非主口径样本。
- H4 使用 analysis-v1/analysis_manifest.json、job_distance.json、region_similarity.json。handoff_checks.json 的 AC-09 和 AC-10 是两个算法接口的预期 data 内容。AC-03 和 AC-06 给出筛选条件和逐地区预期，按 city 匹配。case_checks.json 保留三个案例及大小写对照。
- analysis-v1/handoff_hashes.json 列出生成结果的 SHA-256。可填写的人工表独立保存。交接文件提供离线预期，接口实际值由接收人另行记录。

## 真实模式验收预期

远端 main 22d4d8e 的 backend/scripts/import_data.py 仍为占位，repository.py 真实查询分支调用 _require_real_impl。以下为数据侧预期。后端就绪后关闭模拟回退，用 clean-v1 和 analysis-v1 核验。

|操作|预期|
|---|---|
|清空筛选|430,664 条，421,212 条有效，中位 7.5K|
|F047 加 GI|6,324 条，6,283 条有效，中位 9.5K|
|F047 或 P949 再限定 type_BLfSmG|4,300 条，4,048 条有效，中位 20K|
|分别选择 GI 和 Gi|136,346 条和 13 条，后者无有效报价，中位数 null|
|全量按每页 20 条翻页|第 21,534 页 4 条，下一页为空，总数不变|
|比较案例三两个职位|距离 0.2466695822254791，对角线为零|
|F047 相似地区|首位 K115，得分 0.8547298727050233，不含自身|

算法文件保存全局数据。按请求抽取子矩阵、分量及相似列表后再封装 API，不能直接返回整个文件。距离的 salary_reference.lower 和 upper 分别是 P05、P95，单位 K。地区 method 为文本。普通筛选改变时这两项基线保持不变。行业标准化与企业集中度是离线计算，当前页面未提供这些聚合时可导出明细复核。

## 答辩提示

K 代表区间报价单位，支付周期未知。类别代码保留原文与大小写。重复按七字段完全相同标注，敏感性比较见报告。样本缺少时间与求职供给信息，无法从发布量推出实际就业率或增长趋势。
