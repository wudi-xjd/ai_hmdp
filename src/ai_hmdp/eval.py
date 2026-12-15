import json
from rag1 import BASE, answer, retrieve


def load_eval(path=None):
    path = path or (BASE / "data" / "eval.jsonl")
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


if __name__ == "__main__":
    hit3 = top1 = reject_ok = 0
    rows = load_eval()
    n_in = sum(1 for r in rows if r["expect"] != "reject")
    n_rej = len(rows) - n_in
    for r in rows:
        hits = retrieve(r["query"])
        ids = [b["id"] for b, _ in hits]
        if r["expect"] == "reject":
            ans, _ = answer(r["query"])
            ok = "资料里没有相关内容" in ans
            reject_ok += int(ok)
            print(r["id"], "reject", "OK" if ok else "FAIL", "top:", ids[0])
        else:
            ok = r["expect"] in ids
            hit3 += int(ok)
            top1 += int(ids[0] == r["expect"])
            print(r["id"], "top:", ids[0], "hit@3:", ok, "expect:", r["expect"])
    print(f"hit@3 {hit3}/{n_in}   top1 {top1}/{n_in}   reject {reject_ok}/{n_rej}")
