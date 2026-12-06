import math
import requests

def embed(text: str) -> list[float]:
    r = requests.post(
        "http://localhost:11434/api/embed",
        json={"model": "bge-m3", "input": text},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0]

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb)

v = embed("資料庫連線逾時")
print("向量長度:", len(v))
print("前 5 個數字:", v[:5])

pairs = [
    ("資料庫連線逾時", "database connection timeout"),
    ("資料庫連線逾時", "DB 連不上，等太久"),
    ("資料庫連線逾時", "今天午餐吃什麼"),
]
for a, b in pairs:
    print(f"{cosine(embed(a), embed(b)):.3f}  {a} <-> {b}")