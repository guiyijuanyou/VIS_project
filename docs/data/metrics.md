# 数据字典与统计口径

|字段|类型与缺失|来源与含义|
|---|---|---|
|record_id|必填字符串|工作簿哈希前 12 位、工作表名、来源行号，以冒号连接|
|source_row|必填整数|Excel 行号，从 2 开始|
|job_title、city、experience、education、company、company_type|字符串或 null|依次为职位、地区、经验、学历、企业、行业代码，区分大小写，去首尾空白|
|salary_raw|字符串或 null|原始 salary 文本|
|salary_lower、salary_upper、salary_mid|数值或 null|报价区间上下界及中点，主口径仅使用合法 K 区间|
|salary_unit|字符串或 null|K 或 other，无法识别留空|
|pay_months|正整数或 null|明确标注的几薪|
|salary_status|必填枚举|见[规则与测试表](salary_rules.md)|
|is_extra_duplicate|必填布尔|七个原始字段完全相同，首条以外为真|

发布量统计包含全部记录。企业数和地区数按非空代码去重。各维占比以组内发布量为分母，空类别单列。报价有效率为合法 K 区间数除以发布量，分位数线性插值，无有效值返回 null。有效数低于 30 时标记小样本。

job_index.csv 保存所有职位的统计和短标签，按原代码升序从 J000001 编号，仅在同一数据版本内稳定。按发布量降序、同频按代码升序，取有效报价至少 30 条的前 20 项生成完整基线分布。筛选后的画像须从清洗表重新聚合。

总变差 TV = 0.5 × 各类别占比差绝对值之和，未出现类别补零。职位距离为四个类别 TV 与归一化报价差的等权平均。地区相似度为 1 − 行业 TV，同分按地区代码升序。详见[报告](../analysis/question_mapping.md)。
