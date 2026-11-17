# ai-hmdp

Python + FastAPI 的 AI 应用练习工程。从裸模型对话起步，逐步手写 RAG（检索增强生成），不依赖 LangChain 等框架。

## 技术栈

- Python 3.13 + [uv](https://docs.astral.sh/uv/) 环境管理
- FastAPI + Uvicorn（HTTP 接口 + 自动文档 `/docs`）
- openai SDK（OpenAI 兼容接口）
- 对话模型：DeepSeek（OpenAI 兼容 `/chat/completions`）
- 向量模型：硅基流动 SiliconFlow，`BAAI/bge-m3`（1024 维）

## 目录结构

```
ai-hmdp/
├── data/
│   └── corpus.json        # 私有语料（店铺 FAQ，10 条）
├── src/ai_hmdp/
│   ├── main.py            # FastAPI 路由：/chat 裸对话、/ask RAG
│   └── rag.py            # 语料加载、切块、embedding、余弦检索、拼 prompt
├── .env                   # 密钥（已 gitignore，不提交）
└── pyproject.toml         # 依赖与工程配置
```

## 环境准备

1. 安装依赖：

   ```bash
   uv sync
   ```

2. 在项目根目录新建 `.env`，填入两个密钥（不要提交到 Git）：

   ```env
   DEEPSEEK_API_KEY=sk-你的deepseek-key
   SILICONFLOW_API_KEY=sk-你的硅基流动-key
   ```

## 启动

```bash
uv run uvicorn ai_hmdp.main:app --reload
```

- 接口文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/

## 接口

### `GET /`

健康检查，返回 `{"status": "ok"}`。

### `POST /chat`

裸模型对话，不走检索。

请求：

```json
{ "message": "你好" }
```

响应：

```json
{ "reply": "模型回复内容", "status": "ok" }
```

### `POST /ask`

RAG 检索增强回答：先从语料里检索最相关的片段，再让模型依据资料回答并标注出处。

请求：

```json
{ "question": "江南路店几点关门" }
```

响应：

```json
{
  "reply": "江南路店每天 22:00 关门，21:30 停止接单。[s1]",
  "status": "ok",
  "sources": [
    { "id": "s1", "title": "江南路店营业时间", "score": 0.776 }
  ]
}
```

`sources` 为空表示资料里没有相关内容，模型应拒答。

## RAG 流程

```
语料 corpus.json
  → 切块 chunk
  → 批量 embedding 向量化（缓存）
  → 问题单独向量化
  → 手写余弦相似度排序，取 TopK，低于阈值过滤
  → 命中片段编号 + 原文拼进 prompt
  → DeepSeek 依据资料回答，标注引用编号
```

相似度用手写余弦（点积 / 模长乘积），当前 TopK=3、阈值 0.3（待评测集调优）。

## 当前进度

- [x] W1：裸对话接口、结构化输出（固定字段）、异常兜底（不崩 500）
- [x] W2：手写 RAG v1——切块、embedding、向量检索、带引用回答、拒答雏形
- [ ] W3：混合检索 / rerank、20 条评测集、命中率 / 引用准确率 / 拒答率统计
