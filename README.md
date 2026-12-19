# ai-hmdp

苍穹外卖项目知识库的 AI 应用层：**手写 RAG 问答** + **订单文本结构化解析**，FastAPI 暴露 HTTP 接口，可被 Java 后端调用。

## 功能

- **RAG 问答** `POST /ai/ask`：用 10 块苍穹外卖源码知识语料，bge-m3 向量 + 手写余弦检索 Top3 + 带引用回答 + 语料外拒答
- **订单解析** `POST /ask`：从一句自然语言里抽取 `amount` / `remark`，JSON mode + pydantic 校验
- **离线评测** `eval.py`：18 题（13 命中题 + 5 拒答题），输出 hit@3 / top1 / reject 三个指标

## 技术栈

- Python 3.13 + uv
- FastAPI + Uvicorn
- DeepSeek `deepseek-flash`（OpenAI 兼容 `/chat/completions`，支持 JSON mode）
- 硅基流动 SiliconFlow `BAAI/bge-m3`（1024 维 embedding）
- pydantic（模型输出校验）
- RAG 链路**纯手写**：余弦相似度、检索、拼 prompt 均不依赖 LangChain 等框架

## 目录结构

```
ai-hmdp/
├── data/
│   ├── kb.jsonl            # 语料：10 块，每行 {id, title, text}
│   └── eval.jsonl          # 评测集：18 题，每行 {id, query, expect}
├── src/ai_hmdp/
│   ├── call_api.py         # ask / ask_json / ask_order（DeepSeek 调用 + 校验）
│   ├── rag1.py             # load_kb / embed / cos / get_index / retrieve / build_prompt / answer
│   ├── api.py              # FastAPI：GET /、POST /ask、POST /ai/ask
│   └── eval.py             # 离线评测脚本
├── .env                    # 密钥（.gitignore 已忽略，不提交）
└── pyproject.toml
```

> `main.py` / `rag.py` / `data/corpus.json` / `data/eval_set.json` 是 W1–W2 的旧版本，保留作对照，当前链路以 `rag1.py` + `kb.jsonl` 为准。

## 环境准备

1. 安装依赖：

   ```bash
   uv sync
   ```

2. 在项目根目录建 `.env`（不要提交）：

   ```env
   DEEPSEEK_API_KEY=sk-你的deepseek-key
   SILICONFLOW_API_KEY=sk-你的硅基流动-key
   ```

## 启动

```powershell
cd D:\ai-hmdp
.\.venv\Scripts\python.exe -m uvicorn src.ai_hmdp.api:app --reload --port 8000
```

- 接口文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/

## 接口

### `GET /`

健康检查，返回 `{"status": "ok"}`。

### `POST /ask`

从用户的话里抽取订单信息。

请求：

```json
{ "question": "少辣，88.5 元" }
```

响应：

```json
{ "amount": 88.5, "remark": "少辣" }
```

上游失败或模型输出不合法时返回 502。

### `POST /ai/ask`

RAG 问答：检索 Top3 块 → 拼 prompt → 模型只根据资料回答并标引用编号。

请求：

```json
{ "question": "员工登录密码怎么校验" }
```

响应：

```json
{
  "answer": "……先按用户名查员工……必须先 MD5 再比对……[kb02]",
  "sources": ["kb02"]
}
```

- `sources` 只包含答案里**真正引用**的块 id
- 语料外问题：`answer` 为「资料里没有相关内容」，`sources` 为 `[]`
- 空问题：HTTP 400
- 模型 / embedding 调用失败：HTTP 502

## RAG 链路

```
data/kb.jsonl（10 块）
  → embed(title + " " + text) + embed(title)，进程内缓存一次
  → 问题 embed
  → 分数 = 0.5·cos(问题, 整体) + 0.5·cos(问题, 标题) → 排序取 Top3
  → build_prompt：资料原文 + 规则（只答资料 / 没有就说没有 / 引用编号）
  → DeepSeek（deepseek-flash）→ answer 带 [kbXX]
  → 按编号过滤出 sources
```

## 评测

```powershell
.\.venv\Scripts\python.exe src\ai_hmdp\eval.py
```

当前结果（18 题：13 命中题 + 5 拒答题）：

| 指标 | 结果 |
|---|---|
| hit@3 | 13/13 |
| top1 | 13/13 |
| reject | 5/5 |

说明：e13「怎么同时实时更新商家订单信息」原本 kb09 压过 kb10（0.640 vs 0.619），把标题单独算一次余弦、整体与标题各占 0.5 后 kb10 排第一。**这两个权重是在这 18 题上手调的，存在过拟合风险**，后续要用更大的评测集验证。

## 与 Java 后端的联动

`D:\develop\demooo8` 的 `GET /ai/rag?question=...` 调用本服务 `POST /ai/ask`，返回 `Result{code, data:{answer, sources}, msg}`，带 traceId 异常兜底。

## 已知限制

- 语料只有 10 块，覆盖面有限
- 单路向量检索，没有关键词混合 / rerank
- 检索结果没有阈值过滤，拒答靠 prompt 规则兜底
- 每次进程启动后首次检索会 embed 全部语料（之后走缓存）
- 评测集 18 题偏小，指标只代表当前语料
