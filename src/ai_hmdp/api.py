import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from .call_api import ask_order
from .rag1 import answer
app = FastAPI(title="ai-hmdp")
class AskRequest(BaseModel):
    question: str


@app.post("/ask")
def ask(req: AskRequest):
    try:
        order = ask_order(req.question)
        return {"amount": order.amount, "remark": order.remark}
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
@app.post("/ai/ask")
def ai_ask(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")
    try:
        ans, hits = answer(req.question)
        cited = [b["id"] for b, _ in hits if b["id"] in ans]
        return {"answer": ans, "sources": cited}
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

@app.get("/")
def health():
    return {"status": "ok"}