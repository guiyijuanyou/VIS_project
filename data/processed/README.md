# 数据文件索引

- [clean-v1](clean-v1) 包含全量 jobs_clean.parquet、50 条样例、manifest、质量与薪资频次表、5 组统计对照。原始表初检见 [profile.json](profile.json)。
- [analysis-v1](analysis-v1) 包含职位索引、职位和地区画像、差异矩阵、相似排名、来源核查与案例结果。周士博和赵梓迪可用 [handoff_checks.json](analysis-v1/handoff_checks.json) 逐项对照。
- 使用 [handoff_hashes.json](analysis-v1/handoff_hashes.json) 核对已提交文件。请保留原始字节，避免编辑器自动转码。人工复核请另存副本。

[复现命令与验收方法](../../docs/analysis/delivery.md)
