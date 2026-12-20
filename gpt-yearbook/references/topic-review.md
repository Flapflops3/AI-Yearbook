# 未关联用量的逐轮复核

只在用户明确允许从未关联主会话中识别主题后运行。授予本地用量或项目索引的读取权限，不代表同意读取对话。请单独确认能否在用户原话缺少主题线索时参考助手回复。未取得相应许可时，保留目录统计，不运行此脚本或不加助手选项

## 本地操作

先用 scripts/token_usage.py 和已授权的项目索引生成带截止时间的汇总。复用相同的会话目录、归档目录、项目索引及需排除的主会话。汇总中的 year、offset、before 决定查询范围。以下为示例，替换大写占位符，输出应放在现有私有工作目录，文件须尚未创建

~~~sh
python -B scripts/topic_review.py --allow-unassigned --usage PRIVATE/mapped-tokens.json --state STATE_FILE --sessions SESSIONS --sessions ARCHIVE --exclude-id CURRENT_THREAD --out PRIVATE/review-local.json
~~~

- --sessions 和 --exclude-id 均可重复。固定本次报告的截止时间及排除范围。首次运行不加 --allow-assistant
- 另获明确授权后可追加 --allow-assistant，再指定新的私有输出文件。助手白名单仅用于用户消息未命中的轮次
- 脚本先核对总量、正式项目用量、未关联余量、响应数、每日用量及子代理计量，再处理索引中项目 ID 为空的主会话。子代理只取计量，按 root_turn_id 归入主轮次。脚本不会读取会话标题或给项目自动定性
- 压缩会话需要可用的 Zstandard 解码器。缺少逐响应计量、关键轮次标识或索引，或分母不一致时停止。检查输入范围、项目归属变化及解压支持，无法复核时保留原汇总
- 私有结果仅保留匿名会话序号、轮次序号、最早计量时间、用量和固定主题标签。child 包含在 total 中。空标签表示白名单没有找到足够线索，不代表没有活动
- 主题命中可能来自引用、跨主题讨论或泛称。助手线索只能辅助核查。多个主题标签不能各自全额计量。私有逐轮结果仍可能反映个人兴趣，不嵌入年报、不对外发送，用毕按用户要求清理

## 人工整理 reviewed

在本地为每个匿名轮次选一个归类。只有独立的、已获准核查的当轮工作目录与项目根目录唯一精确匹配时才考虑“目录”。用户线索和上下文足以支持某个已登记项目时可记为“推断”。只知道活动类型时记为“主题”。多种活动不能可靠拆分时记为“混合”。其余记为“待定”。不要用项目当前目录反推历史，不要把同一轮计入多个分组

仅将人工汇总写入年报输入 JSON 的 reviewed 字段。以下例子使用虚构项目和 100 Token 未关联用量

~~~json
{
  "reviewed": {
    "rows": [
      {"method":"目录","name":"样例项目甲","total":35,"reason":"当轮工作目录与唯一项目根一致"},
      {"method":"推断","name":"样例项目乙","total":20,"reason":"多轮线索一致，仍缺项目标识"},
      {"method":"主题","name":"音乐创作","total":25,"reason":"仅能确认主题"},
      {"method":"混合","name":"跨主题讨论","total":12,"reason":"同一轮涉及多个方向"},
      {"method":"待定","name":"线索不足","total":8,"reason":"缺少稳定依据"}
    ],
    "missing": [
      {"name":"样例项目甲","reason":"没有直接项目标识，可按目录复核"}
    ]
  }
}
~~~

“目录”和“推断”的 name 必须逐字匹配登记项目名。missing 可省略，仅能列 coverage.no_usage_projects 中的项目。rows 各项的非负整数 total 之和必须等于 coverage.folder_total 加 coverage.unknown_total。与 coverage.project_total 相加应等于整份报告总用量。复核明细是原有用量的一种解释，不追加到原始项目统计。reason 只写依据类别，不写对话原文、私有路径、标识符或个人细节
