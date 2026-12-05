import json
import os
from pathlib import Path
from openai import OpenAI
import math

# 项目根目录（rag.py -> ai_hmdp -> src -> ai-hmdp）
BASE_DIR = Path(__file__).resolve().parents[2]
CORPUS_PATH = BASE_DIR / "data" / "corpus.json"

# 硅基流动向量模型（在架模型以模型广场 /v1/models 为准）
EMBED_MODEL = "BAAI/bge-m3"
TOP_K = 3
SIM_THRESHOLD = 0.3

_embed_client = None


def _get_embed_client():
    """惰性创建 embedding 专用 client，key 为空时不在启动阶段报错。"""
    global _embed_client
    if _embed_client is None:
        _embed_client = OpenAI(
            base_url="https://api.siliconflow.cn/v1",
            api_key=os.getenv("SILICONFLOW_API_KEY"),
        )
    return _embed_client


def load_corpus():
    with open(CORPUS_PATH, encoding="utf-8") as f:
        return json.load(f)


def chunk(text, max_len=200):
    """长文本按字符长度切块；W2 语料都短，直接返回整段。"""
    text = text.strip()
    if len(text) <= max_len:
        return [text]
    return [text[i:i + max_len] for i in range(0, len(text), max_len)]


def embed(texts):
    """文本列表 -> 向量列表，走硅基流动 embeddings 接口。"""
    client = _get_embed_client()
    resp = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in resp.data]


def cosine(a, b):
    """手写余弦相似度：点积 / (模长 × 模长)。"""
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def build_chunks():
    """加载语料、切块并批量向量化，返回带 embedding 的片段列表。"""
    chunks = []
    for item in load_corpus():
        for seg in chunk(item["text"]):
            chunks.append({"id": item["id"], "title": item["title"], "text": seg})

    vectors = embed([c["text"] for c in chunks])
    for c, v in zip(chunks, vectors):
        c["embedding"] = v
    return chunks


def retrieve(query, chunks, top_k=TOP_K):
    """检索 TopK 片段；最高分低于阈值则视为无相关资料，不凑数。返回 [(score, chunk), ...]。"""
    qv = embed([query])[0]
    scored = [(cosine(qv, c["embedding"]), c) for c in chunks]
    scored.sort(key=lambda x: x[0], reverse=True)

    # 最高分闸门：最相关片段都不达阈值，直接判无资料，不让低分段凑进 TopK
    if not scored or scored[0][0] < SIM_THRESHOLD:
        return []

    return [(score, c) for score, c in scored[:top_k] if score >= SIM_THRESHOLD]


def build_prompt(query, hits):
    """把命中片段拼进 prompt，要求模型只依据资料回答并标注引用。"""
    if not hits:
        context = "（资料中未找到相关内容）"
    else:
        context = "\n".join(f"[{c['id']}] {c['title']}：{c['text']}" for _, c in hits)

    system = "你是门店外卖助手。只根据下面提供的资料回答；资料里没有就明确说不知道，不要编造。回答末尾标注引用编号。"
    user = f"资料：\n{context}\n\n问题：{query}"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
# def cos(a,b):
#     up = 0
#     for n, m in zip(a, b):
#         up += n * m
#     aa = 0
#     bb = 0
#     for n in a:
#         aa += n*n
#     for m in b:
#         bb += m*m
#     la = math.sqrt(aa)
#     lb = math.sqrt(bb)
#
#     return up/(la*lb) if la*lb else 0


def cos(a,b):
    if len(a) != len(b):
        return 0
    up = 0
    for n,m in zip(a,b):
        up += n*m
    a1,a2 = 0,0
    for n in a:
        a1 += n*n
    for n in b:
        a2 += n*n
    return up/(math.sqrt(a1) * math.sqrt(a2)) if (math.sqrt(a1) * math.sqrt(a2)) else 0

if __name__ == "__main__":
    print(cos([1, 2], [2, 4]))  # 1.0
    print(cos([1, 0], [0, 1]))  # 0.0，垂直
    print(cos([0, 0], [1, 1]))  # 0.0，不崩
    print(cos([1, 2], [0, 0]))  # 0.0，不该崩 ← 你这版会崩