import os
import json
import requests
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError
load_dotenv()



def ask(question: str) -> str:

    try:
        resp = requests.post("https://api.deepseek.com/chat/completions",
            headers={"Authorization": f"Bearer {os.getenv('DEEPSEEK_API_KEY')}"},
            json={"model": "deepseek-flash",
            "messages": [{"role": "user", "content": question}]},
            timeout=30,)  # 只包这一行：网络异常在这里
    except requests.Timeout:
        raise RuntimeError("请求超时") from None  # ← 见下面「一个决定」

    if resp.status_code == 401:
        raise RuntimeError("key 无效")
    if resp.status_code == 429:
        raise RuntimeError("被限流，稍后试试")
    if resp.status_code != 200:
        raise RuntimeError(f"请求失败 {resp.status_code}: {resp.text[:200]}")
    return resp.json()["choices"][0]["message"]["content"]

def ask_json(question: str) -> dict:
    prompt = (
        "从用户的话里抽取订单信息，只返回 JSON，不要解释。"
        "字段：amount（数字）、remark（字符串）。"
        "如果没有订单信息，返回空对象 {}"
        f"用户说：{question}"
    )
    try:
        resp = requests.post("https://api.deepseek.com/chat/completions",
            headers={"Authorization": f"Bearer {os.getenv('DEEPSEEK_API_KEY')}"},
            json={"model": "deepseek-flash",
            "messages": [{"role": "user", "content": prompt}],
            "response_format" :{"type": "json_object"},},
            timeout=30,)
    except requests.Timeout:
        raise RuntimeError("请求超时") from None
    if resp.status_code == 401:
        raise RuntimeError("key 无效")
    if resp.status_code == 429:
        raise RuntimeError("被限流，稍后试试")
    if resp.status_code != 200:
        raise RuntimeError(f"请求失败 {resp.status_code}: {resp.text[:200]}")
    text = resp.json()["choices"][0]["message"]["content"]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        print("模型返回的不是合法 JSON:", text[:200])
        raise RuntimeError("模型返回格式错误") from None


class OrderInfo(BaseModel):
    amount: float
    remark: str = ""

def ask_order(question: str) -> OrderInfo:
    data = ask_json(question)
    try:
        return OrderInfo(**data)
    except ValidationError as e:
        # 这里才是 e 存在的地方
        for err in e.errors():
            print(err["loc"][-1], err["type"], err["msg"])
        raise RuntimeError("模型返回的字段不合法") from None

