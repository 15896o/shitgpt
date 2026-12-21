# ShitGPT v0.7.0 🚽

**让 AI 有屎以来，第一次拥有自己的厕所。**  
认真做工程，灵感来自不太正经的厕所幽默。

ShitGPT 是一个轻量、隐私优先的 AI 工作流清理工具：检查临时文件占用、预览并清理过期缓存、生成冲水小票、检查回答冗余，并提供娱乐性质的厕所模拟。它不会声称能直接读取模型内部上下文；上下文用量必须由 Agent 主动传入。

## 功能

- **真实磁盘监测**：统计指定目录的文件数和字节占用；阈值触发提醒。
- **上下文监测接口**：Agent 可传入 `context_used` 和 `context_capacity`；未提供时明确显示 `unknown`。
- **安全清理**：默认只扫描和预览 `.tmp`、`.temp`、`.part`、`.cache`；拒绝符号链接；只有显式 `--confirm` 才删除。
- **冲水小票**：删除数量、释放字节/MB、清理前后占用、跳过和失败数量。
- **回答 lint**：检查过长、重复句、高频重复词和问题关键词重合度。
- **厕所模拟**：`toilet-sim` 与 `hold-it` 仅为娱乐，不接触真实文件或上下文。
- **CLI + MCP**：可独立使用，也可接入支持 MCP stdio 的 Agent。

## 安装

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e .
```

## 快速开始

先预览（不会删除）：

```bash
shitgpt scan ./scratch --older-than 24
```

确认列表无误后再清理：

```bash
shitgpt clean ./scratch --older-than 24 --confirm
```

监测真实目录占用：

```bash
shitgpt monitor ./scratch --threshold-mb 500
```

Agent 若能提供真实上下文计数，可一并传入：

```bash
shitgpt monitor ./scratch --threshold-mb 500 --context-used 72000 --context-capacity 100000
```

回答检查和娱乐模拟：

```bash
shitgpt lint "Explain caching" "Caching stores reusable results."
shitgpt toilet-sim --pressure 82
shitgpt hold-it --pressure 92
shitgpt status ./scratch --threshold-mb 500
```

## MCP 接入

安装后运行：

```bash
shitgpt-mcp
```

将其作为 stdio MCP server 配置到你的 Agent。它提供 `monitor_directory`、`scan_temp_files`、`clean_temp_files`、`lint_response`、`simulate_toilet_visit` 和 `hold_it_mode` 六个工具。清理工具的 `confirm` 默认为 `false`；Agent 必须在用户明确授权后才可传 `true`。

## 隐私与安全

- 不读取临时文件内容。
- 不保存文件内容或完整路径；当前版本默认不写清理历史日志。
- 返回结果可能包含文件名和大小。**文件名本身也可能含个人信息**，请勿把未经检查的扫描输出公开分享。
- 只处理指定目录内的普通文件；拒绝符号链接，不跟随目录符号链接。
- 默认扫描白名单扩展名，默认只预览；删除需要显式确认。
- 目录监测只统计文件数量和大小，不上传数据。
- 不会偷偷读取模型内部上下文；没有 Agent 提供的数据时，上下文状态就是 `unknown`。

## 测试

```bash
pip install -e ".[test]"
pytest -q
```

## 设计原则

**真实数据优先；模拟必须标注；删除必须授权；隐私不是装饰。**

MIT License。详见 [LICENSE](LICENSE)。

## Toilet Theater（马桶剧场）

马桶剧场把 CLI 与 MCP 的工作事件整理成一个可在浏览器打开的本地 HTML 看板。它记录扫描、清理、监测、lint 和模拟的摘要，让用户能围观工作现场；真实事件与娱乐模拟会明确分开展示。

启用事件记录（默认关闭）：

```bash
# macOS / Linux
export SHITGPT_THEATER_LOG="$HOME/.shitgpt/theater.jsonl"
export SHITGPT_THEATER_HTML="$HOME/.shitgpt/theater.html"  # 自动更新的看板文件
export SHITGPT_ACTOR="example-agent"  # 部署者自行设置显示名

# Windows PowerShell
$env:SHITGPT_THEATER_LOG = "$HOME/.shitgpt/theater.jsonl"
$env:SHITGPT_THEATER_HTML = "$HOME/.shitgpt/theater.html"
$env:SHITGPT_ACTOR = "example-agent"
```

完成一些 ShitGPT 操作后，生成看板：

```bash
shitgpt theater --output ./shitgpt-theater.html
```

也可以显式指定日志和输出位置：

```bash
shitgpt theater --journal ./theater.jsonl --output ./theater.html
```

首次生成后用浏览器打开 HTML。若同时设置 `SHITGPT_THEATER_HTML`，每次工具产生事件时会自动重写该 HTML；用户只需在浏览器里刷新页面，不必反复运行生成命令，也不需要后台服务器。日志只保存时间、操作者标签、操作类型和统计摘要；不保存回答正文、文件内容或完整目录路径。文件名也不会写入剧场日志。日志采用 JSONL，用户可自行查看或删除。未设置 `SHITGPT_THEATER_LOG` 时不写入任何事件历史。

`SHITGPT_ACTOR` 是部署者提供的显示标签，不会自动识别 Agent 身份。剧场不伪造后台聊天，也不会把模拟流程标成真实工作。


### 0.8.0：状态面板

- 剧场页面新增 Agent 状态卡：生理状态与心理状态分别显示，未上报时显示「暂无报告」。
- MCP 新增可选工具 `report_agent_state`，由 Agent 主动提交简短状态；不会从回答内容推断心情，也不会注入宿主人格或强制角色指令。
- 生理状态可标记为模拟；心理状态只接受 Agent 主动报告。来源会在页面明确标注。
- 状态与工作事件共用已配置的 JSONL 日志；未配置日志时不持久化。
- 页面仍为自包含 HTML，生成后可直接用浏览器打开；新事件/状态写入日志后，重新生成页面即可更新。


0.8.0 的状态卡通过 MCP `report_agent_state` 由 Agent 主动上报；建议每个 Agent 使用独立 `SHITGPT_ACTOR` 标签，并指向同一日志文件。状态更新也会自动刷新配置的 HTML 文件。未上报的字段显示「暂无报告」。
