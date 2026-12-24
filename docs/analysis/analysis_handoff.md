# analysis-v1 算法交接

输入 430,664 条记录；候选职位 20 个；地区 371 个。
报价归一化参考 P05=3.5K，P95=22.5K。

## 周士博如何接入

- 先核对 analysis_manifest 的 data_version 与输入 Parquet 哈希。
- 距离候选只限 distance_candidates；matrix 行列严格按 job_titles 顺序。
- 选择 2～4 个候选职位时从矩阵截取对应子矩阵，同时返回对应 components。
- region_similarity 为每地区前 10 个候选，接口按 limit 截取；不存在目标与空结果分别处理。
- 所有产物均为全局基线，不可冒充过滤后的实时画像。job_profiles 只含20个基线候选；普通画像API仍需实时查询全量数据。
- JSON 为算法数据结构，不是完整 HTTP 响应；请按协作契约包装 meta 和 data。

## 方法

职位类别距离为行业、地区、学历、经验各自总变差；薪资项为中位数差除以全局P95-P05并截断到1，五项等权。
地区相似度仅采用行业占比的1-TV，和地理距离无关。缺失类别计入分母。
样本较少的地区相似度不一定稳定，页面须显示记录量；候选频次筛选不代表现实职业重要性。

## 验证与未完成项

已自动检查矩阵对称、对角为0、数值范围、相似列表不含自己及源文件哈希。
manual_review_100.csv 为待人工标注样本，尚未完成人工审核。salary_review_queue.csv 保留全部非主口径格式。
不自动把元/月转K，因为主数据K的支付周期尚未确认；13条未解析格式也不臆造数值。
五题案例见 question_mapping.md。尚需同伴复算与真实页面验证。没有由结构统计推断新兴、紧缺或增长。

复现：python scripts/build_profiles.py 后执行 python scripts/analyze_cases.py。
