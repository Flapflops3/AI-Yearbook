# 用 DeepSeek Harness 生成个人年报

这里的 DSH 指 DeepSeek Harness，使用者不需要安装 Codex

## 交给 DSH

把年报工具包放在助手可读的工作区，发送下面这句话

> 请打开年报工具包，为我生成今年的互动 HTML 年报。只使用我提供的资料，缺少内容时先问我，不要扫描我的电脑

只想回顾几件事时，提供自己的年度片段即可。需要统计真实对话时，另行提供允许统计的 DSH 会话日志。如果当前环境无法解压附件，可以先解压工具包，再让助手阅读其中的 SKILL.md

想在项目内反复使用时，可把包含 SKILL.md 的整个 gpt-yearbook 目录放在项目根目录的 `.dsh/skills/` 下，保留目录里的脚本与素材，避免多套一层目录。此方式需要当前环境已启用 [DSH 文件系统技能提供方](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.zh.md)

## 哪些记录可以用

支持日志导出的 DSH Web 环境中，打开要统计的会话，从会话菜单选择「下载 Session 日志」，也可以输入 `/export`。每次导出一段会话，可按需选择多个会话分别导出。统计只覆盖所给记录。详见 [DeepSeek 官方导出说明](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/session-query/session-log-export/README.zh.md)

导出 ZIP 可能包含工具调用、附件和子智能体记录。优先在本机处理。若要传给其他服务，先检查会话内容和服务的数据处理方式，只选已授权的文件。可以单独提供压缩包根目录里的 `session.v4.jsonl`，不同会话的同名文件可改名并保留 .jsonl 后缀。单独的 JSONL 仍可能包含敏感内容

## 给生成助手

- 仅对明确选择的文件使用 `dsh_import.recognizes(path)`。不可主动搜索本机目录或拿账号凭据
- 调用 `dsh_import.convert(paths, destination)`，传多个文件路径及私有临时目录下尚未创建的 JSON 文件路径。用 `web_stats.analyze([destination], year, offset)` 统计后立即清理临时目录，把来源改为「所给 DSH 会话日志」。临时文件含用户消息，禁止作为交付件或调试输出
- 每个 ZIP 只读根目录单一标准日志。只统计本人新增的用户消息。纯附件消息计入消息数，附件名和内容均不进入年报。排除系统注入、模型消息、插件、子智能体及带继承边界的分叉前缀。时间按消息的毫秒时间戳转换为选定时区，按同会话同消息 ID 去重，不从文字长度换算 Token
- 仅支持 v0 至 v4 中符合已核验事件结构的日志。单个日志最大 512 MiB，单行最大 32 MiB。缺失时间或无法定位分叉继承边界时，提示重新导出相关会话，或改用年度片段
- 实现核对 [ZIP 内部结构](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/session-query/session-log-export/src/archive.ts)、[可见消息筛选](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/session-query/session-log-export/src/markdown.ts)、[会话类型与继承标记](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/core/session/src/types.ts)
