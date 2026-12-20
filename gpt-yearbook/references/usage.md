# Codex 的 Token 用量怎么算

只统计获准读取的本机 Codex 日志。未同步、已删除或未记录用量的对话可能缺失，不能据此推算整个账号的用量、费用或套餐剩余额度

## 先检查覆盖范围

- 在已获准的活动及归档目录中，同时纳入普通和 Zstandard 压缩日志。检查最早和最晚日期、每月分布、是否有压缩文件无法解码。汇总缺失时不要把部分结果当成全年
- 如使用者提供个人页截图，按同一显示精度核对累计，不据此反推精确值。遇到不同的日峰值、连续天数或任务时长，分开注明来源和时区。只引用实际可见的指标，不为对齐数字更改时区、去重或统计范围

## 先分清单次用量和累计值

- [统计脚本](../scripts/token_usage.py) 优先读 `token_usage_record` 的 [单次用量](https://github.com/openai/codex/blob/main/codex-rs/core/src/state/session.rs#L251-L291) `payload.usage`。跨文件按 `thread_id` 和 `response_id` 去重，保留最早时间。同一线程只用一种来源，跨版本时可能漏掉早期只有快照的区段
- 线程没有逐次记录时，按文件顺序计算 `token_count` 中 [累计值](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/protocol.rs#L2513-L2577) `payload.info.total_token_usage` 的增量，再筛年份。重复快照不增加用量。`last_token_usage` 可能是[重算的上下文大小](https://github.com/openai/codex/blob/main/codex-rs/core/src/session/mod.rs#L6441-L6518)，不能逐行累加
- [分叉线程](https://github.com/openai/codex/blob/main/codex-rs/core/src/session/mod.rs#L2022-L2069) 可能继承父线程的计数。旧日志遇到首条基线不明或计数回退时，只计能辨认的增量，结果有误差

## 日期和项目如何归属

按 `--offset` 的固定时差划分年月，全年不自动调整夏令时。`--before` 不含截止时刻。`sessions` 按根会话计数，`threads` 包含子代理线程

优先用已获准的 --state 只读关联 threads.project_id 与 projects.id 和 name。无直接记录时，只允许继承明确父链里一致的登记项目。索引反映当前登记，无法证明过去没有变化。累计、每日和月度总量都必须与关联前一致。不能把项目索引里的累计字段再加到日志上

缺少可靠标识时，用首条[会话元数据](https://github.com/openai/codex/blob/main/codex-rs/rollout/src/list.rs#L946-L982)的工作目录分组。共享目录、同名目录及匿名化的临时目录单列，缺失时注明未知。没有可核实用量的登记项目保留名称，不从相似的目录或相关素材推测用量。展示占比以全部可核实 Token 为分母

## 怎样核对数字

1. 查看 `first`、`last` 和 `warnings`。首末日期只表示有记录的范围，中间可能有缺口。没有可核实记录时写「未知」，分项留空也不能当成零
2. 分别加总 `monthly` 和各项目的 `total`，两者都应等于全局 `total`。子线程用量 `child_total` 已包含在内。`responses` 仅统计逐次记录中去重后的响应
3. 优先用上报的 `total_tokens`，缺失时用输入加输出。[缓存命中和推理](https://github.com/openai/codex/blob/main/codex-rs/codex-api/src/sse/responses.rs#L123-L147) 分别包含在输入和输出中，不能另加

假设输入 1,000，其中缓存命中 800，输出 120，其中推理 40。含缓存总量为 1,120，按 [Codex 终端的显示口径](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/protocol.rs#L2661-L2672) 计算，未命中缓存的输入加输出为 320
