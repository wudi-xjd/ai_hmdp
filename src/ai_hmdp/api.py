import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from .call_api import ask_order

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


@app.get("/")
def health():
    return {"status": "ok"}