# clean-v1 报价规则与测试预期

解析器使用 config/cleaning_rules.json 的正则。只对解析副本去首尾空白，保存原文。空串和空值为 missing。先提取末尾“·数字薪”或“•数字薪”，月数必须大于零，未注明留空。再依次匹配以下规则。

1. range 全串匹配两个数与 K/k，分隔符为 -、~ 或 ～。上下界必须有限、为正、下界不超过上界。合法区间取算术中点，逆序或非正数记 invalid_range。
2. other 搜索元、万及日、时、年等其他计价标志，标为 unsupported_unit。保留原文，不折算。
3. single 全串匹配单个数和 K/k，可带以上、以下或起。其余为 unparsed。所有非 valid_range 记录均保留，报价中点为 null。

|输入|状态|中点 K|几薪|
|---|---|---:|---:|
|5-6K|valid_range|5.5|null|
|15-30K·15薪|valid_range|22.5|15|
|6K以上|one_sided|null|null|
|150-200元/天|unsupported_unit|null|null|
|面议|unparsed|null|null|
|空串（构造）|missing|null|null|
|10-5K（构造）|invalid_range|null|null|

原表共 2,774 种文本，详见 clean-v1/salary_patterns.csv。非主口径含 9,438 条其他单位、13 条面议、1 条单边报价。全部 805 种非主口径文本列入 analysis-v1/salary_review_queue.csv。有效中点超过全局 P99 的 4,213 条记录另列 high_salary_review.csv，最大值 255K，示例行 112104。高值暂保留，阈值只用于定位复核对象。
