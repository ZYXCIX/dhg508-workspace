# 长城史料问答 Web 应用

应用由 **Python 服务器** `code/server.py`（标准库 `http.server` + `sqlite3`，数据库只读打开）和 **一个网页** `web/index.html`（纯 HTML/CSS/JS，无外部依赖）组成。数据库为 `artifacts/great_wall.db`（SQLite，schema v2，已随项目提交到 Git）。

功能：

- **问档案**：服务器先从 SQLite 检索相关史实（人名/地名/时期/标签/关键词/名字规范化别名；可选 `zhconv` 做繁简匹配，缺失时自动降级），把命中条目和 `questions.md` 作为上下文，再调用真实 DeepSeek API 生成回答；页面显示实际检索动作与命中数、回答、引用核对、用量，以及可展开核对原文/出处/底本行号的档案卡片。
- **浏览数据库**：按关键词或时期检索全部 95 条事实；点击「原文与规范化」查看引文、出处、底本行号、备注，以及人名/地名的规范名与原文用字对照。
- **HTTP API**：
  - `GET /api/meta` — 计数、时期分布、DeepSeek 是否已配置
  - `GET /api/search?q=&period=&limit=` — 只读检索
  - `GET /api/facts/<id>` — 单条事实全文 + 名字规范化
  - `POST /api/ask` — `{"question": "..."}`；检索 SQLite → 真实 DeepSeek Chat Completions 调用

## 启动

在项目根目录：

```powershell
# 1) 若数据库尚未生成
python -X utf8 code/build_db.py

# 2) 配置 DeepSeek API key（二选一；不要提交到 Git）
$env:DEEPSEEK_API_KEY = "sk-..."
# 或在项目根目录新建 .env（已被 .gitignore 忽略）：
# DEEPSEEK_API_KEY=sk-...

# 3) 启动服务器（默认只监听本机 127.0.0.1:8000）
python -X utf8 code/server.py
```

浏览器打开 <http://127.0.0.1:8000>。可选环境变量：`DEEPSEEK_MODEL`（默认 `deepseek-flash`）、`DEEPSEEK_THINKING`（默认 `disabled`，可设 `enabled`）、`DEEPSEEK_REASONING_EFFORT`（`low`/`high`/`max`）、`DEEPSEEK_BASE_URL`（默认 `https://api.deepseek.com`）。

未配置 `DEEPSEEK_API_KEY` 时，**浏览数据库仍可用**；`/api/ask` 会返回 `503 missing_api_key` 并在页面提示配置方法，**不会用假响应/夹具冒充真实调用**。

## 真实 DeepSeek 调用

按官方文档（2026-12-26 查阅）实现：

- 官方入口：<https://api-docs.deepseek.com/>；Chat Completions 参考：<https://api-docs.deepseek.com/api/create-chat-completion/>；思考模式：<https://api-docs.deepseek.com/guides/thinking_mode/>；错误码：<https://api-docs.deepseek.com/quick_start/error_codes/>
- 请求：`POST https://api.deepseek.com/chat/completions`，`Authorization: Bearer $DEEPSEEK_API_KEY`，`Content-Type: application/json`
- 请求体：`model: "deepseek-flash"`、`messages`（`system` 为档案员规则，`user` 为用户问题 + 数据库检索结果 + 未决问题）、`thinking: {"type": "disabled"}`、`temperature: 0.2`、`max_tokens: 2048`、`stream: false`
- API key 仅在服务器端读取环境变量 / `.env`，不会写入网页或仓库；上游错误按状态码给出中文提示，不泄露 key。
- 检索上下文只来自本地 SQLite；模型回答仍可能出现偏差，页面通过档案卡片与未知引用提示提醒核对原文。未配置 key 时的真实验证与检索局限见 [`questions.md`](questions.md) 第 15 条。
