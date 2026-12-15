import math
import os, json
from pathlib import Path
import requests
from dotenv import load_dotenv

try:
    from src.ai_hmdp.call_api import ask
except ModuleNotFoundError:
    from call_api import ask

BASE = Path(__file__).resolve().parents[2]          # D:\ai-hmdp
load_dotenv(BASE / ".env")
KB_PATH = BASE / "data" / "kb.jsonl"


def load_kb(path=KB_PATH):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def embed(texts):
    key = os.getenv("SILICONFLOW_API_KEY")
    if not key:
        raise RuntimeError("SILICONFLOW_API_KEY 没读到，检查 .env")
    url = "https://api.siliconflow.cn/v1/embeddings"
    headers = {"Authorization": "Bearer " + key}
    resp = requests.post(
        url, headers=headers,
        json={"model": "BAAI/bge-m3", "input": texts},
        timeout=60,
    )
    print("status:", resp.status_code)
    if resp.status_code != 200:
        print(resp.text[:500])
        raise RuntimeError("embedding 请求失败")
    return [item["embedding"] for item in resp.json()["data"]]
def cos(a,b):
    up = 0
    for i, j in zip(a,b):
        up += i * j
    c, d = 0, 0
    for i in a:
        c += i*i
    for i in b:
        d += i*i
    return up/(math.sqrt(c) * math.sqrt(d)) if (math.sqrt(c) * math.sqrt(d)) else 0

def retrieve(question, k=3):
    blocks = load_kb()
    vecs = embed([b["title"] + " " + b["text"] for b in blocks])  # 10 条
    qv = embed([question])[0]                                     # 单个问题 → 取 [0]
    scores = [cos(qv, v) for v in vecs]                           # 10 个相似度
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    return [(blocks[i], scores[i]) for i in order]
def build_prompt(question, hits):
    ctx = "\n\n".join(
        f"[{b['id']}] {b['title']}\n{b['text']}" for b, s in hits
    )
    return f"""你是苍穹外卖项目问答助手。只根据下面的资料回答问题：
1. 资料里没有答案，就直接说"资料里没有相关内容"，不要编
2. 回答末尾只标注你真正用到的资料编号；如果资料里没有答案，只回"资料里没有相关内容"，不要标编号
资料：
{ctx}
问题：{question}"""

# 修改  eval.jsonl
_CACHE = None
def get_index():
    global _CACHE
    if _CACHE is None:
        blocks = load_kb()
        vecs = embed([b["title"] + " " + b["text"] for b in blocks])
        _CACHE = (blocks, vecs)
    return _CACHE
def retrieve(question, k=3):
    blocks, vecs = get_index()
    qv = embed([question])[0]
    scores = [cos(qv, v) for v in vecs]
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    return [(blocks[i], scores[i]) for i in order]


def answer(question: str) -> tuple[str, list]:
    hits = retrieve(question)
    prompt = build_prompt(question, hits)
    return ask(prompt), hits
if __name__ == "__main__":
    for q in ["菜品图片是怎么上传到 OSS 的", "订单超时未支付会自动取消吗"]:
        ans, hits = answer(q)
        print("Q:", q)
        print(ans)
        print("---")