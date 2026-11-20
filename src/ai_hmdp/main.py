import os
from fastapi import FastAPI
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

from .rag import build_chunks, retrieve, build_prompt

load_dotenv()

app = FastAPI(title="ai-hmdp")

client = OpenAI(
    base_url="https://api.deepseek.com",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
)


# ---------- /chat：裸模型对话，不走检索 ----------

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    status: str


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        resp = client.chat.completions.create(
            model="deepseek-v4-flash",
            messages=[{"role": "user", "content": req.message}],
        )
        reply = resp.choices[0].message.content

        if not reply:
            return ChatResponse(reply="模型未返回有效内容", status="error")

        return ChatResponse(reply=reply, status="ok")
    except Exception as e:
        print(f"[chat] 调用模型失败: {e}")
        return ChatResponse(reply="服务暂时不可用，请稍后再试", status="error")


# ---------- /ask：RAG 检索增强回答 ----------

_chunks = None


def _get_chunks():
    global _chunks
    if _chunks is None:
        _chunks = build_chunks()
    return _chunks


class AskRequest(BaseModel):
    question: str


class SourceItem(BaseModel):
    id: str
    title: str
    score: float


class AskResponse(BaseModel):
    reply: str
    status: str
    sources: list[SourceItem]


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    try:
        question = req.question.strip()
        if not question:
            return AskResponse(reply="问题不能为空", status="error", sources=[])

        chunks = _get_chunks()
        hits = retrieve(question, chunks)
        messages = build_prompt(question, hits)

        resp = client.chat.completions.create(
            model="deepseek-v4-flash",
            messages=messages,
        )
        reply = resp.choices[0].message.content

        if not reply:
            return AskResponse(reply="模型未返回有效内容", status="error", sources=[])

        sources = [
            SourceItem(id=c["id"], title=c["title"], score=round(score, 3))
            for score, c in hits
        ]
        return AskResponse(reply=reply, status="ok", sources=sources)
    except Exception as e:
        print(f"[ask] 检索/调用失败: {e}")
        return AskResponse(reply="服务暂时不可用，请稍后再试", status="error", sources=[])
