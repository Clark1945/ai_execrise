import json
import pathlib
import re
import sys
import requests
import chromadb

OLLAMA = "http://localhost:11434"
CHAT_MODEL = "qwen3:4b-instruct"
MIN_SIM = 0.50  # 由 evaluate.py 的 dev 組選出；知識庫或 embedding 模型變更後要重測
TOP_K = 3
DB_PATH = str(pathlib.Path(__file__).parent / "chroma_db")

def embed(text):
    r = requests.post(f"{OLLAMA}/api/embed",
                      json={"model": "bge-m3", "input": text}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"][0]

# Linux 的 errno 文字。寫死是因為分析機器 (例如 Windows) 的編號意義可能不同
ERRNO = {
    1: "Operation not permitted", 2: "No such file or directory", 5: "Input/output error",
    12: "Cannot allocate memory", 13: "Permission denied", 24: "Too many open files",
    28: "No space left on device", 30: "Read-only file system", 110: "Connection timed out",
    111: "Connection refused", 122: "Disk quota exceeded",
}


def expand_errno(text):
    """errno=28 -> errno=28 (No space left on device)"""
    def add(m):
        meaning = ERRNO.get(int(m.group(1)))
        return f"{m.group(0)} ({meaning})" if meaning else m.group(0)
    return re.sub(r"\berrno\s*[=:]?\s*(\d+)", add, text)


def is_relevant(error, doc):
    """向量相似度分不出「用詞像」和「同一個問題」，再請模型確認一次。"""
    r = requests.post(f"{OLLAMA}/api/chat", json={
        "model": CHAT_MODEL,
        "messages": [
            {"role": "system",
             "content": "你在幫工程師篩選知識庫。【知識條目】列出一類故障的症狀、原因與處理方式。"
                        "如果【錯誤訊息】可能屬於這一類故障，回答 true；如果是另一類故障，回答 false。"
                        "訊息不必和條目的範例文字相同。"},
            {"role": "user", "content": f"【錯誤訊息】\n{error}\n\n【知識條目】\n{doc}"},
        ],
        "format": {"type": "object", "properties": {"relevant": {"type": "boolean"}},
                   "required": ["relevant"]},
        "stream": False,
        "keep_alive": "30m",
        "options": {"temperature": 0, "num_ctx": 4096},
    }, timeout=300)
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])["relevant"]


def split_hits(query):
    """回傳 (模型確認相關的條目, 相似度過門檻但沒通過確認的條目)。"""
    query = expand_errno(query)
    confirmed, unconfirmed = [], []
    for sim, doc in retrieve(query):
        (confirmed if is_relevant(query, doc) else unconfirmed).append((sim, doc))
    return confirmed, unconfirmed


def relevant_hits(query):
    return split_hits(query)[0]


def retrieve(question):
    col = chromadb.PersistentClient(path=DB_PATH).get_collection("kb_errors")
    res = col.query(query_embeddings=[embed(expand_errno(question))], n_results=TOP_K)
    hits = []
    for doc, dist in zip(res["documents"][0], res["distances"][0]):
        sim = 1 - dist
        if sim >= MIN_SIM:
            hits.append((sim, doc))
    return hits

def answer(question, query=None):
    """query 是檢索用的文字，沒給就用 question。回傳 (回答, 採用的條目, 未確認的條目)。

    未確認的條目不會交給模型生成回答。
    """
    hits, unconfirmed = split_hits(query or question)
    if not hits:
        return "知識庫裡沒有找到相關資料。", hits, unconfirmed

    context = "\n\n---\n\n".join(doc for _, doc in hits)
    messages = [
        {"role": "system",
         "content": "你是 Log 診斷助手。只能根據【參考資料】回答，使用繁體中文，簡潔條列。"
                    "如果參考資料無法回答問題，就回答「參考資料中沒有相關資訊」，不要自行編造。"},
        {"role": "user",
         "content": f"【參考資料】\n{context}\n\n【問題】\n{question}"},
    ]
    r = requests.post(f"{OLLAMA}/api/chat", json={
        "model": CHAT_MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": "30m",
        "options": {"temperature": 0.2, "num_ctx": 4096},
    }, timeout=300)
    r.raise_for_status()
    return r.json()["message"]["content"], hits, unconfirmed

if __name__ == "__main__":
    ans, hits, unconfirmed = answer(sys.argv[1])
    print("命中片段:", [f"{s:.3f}" for s, _ in hits])
    print("-" * 40)
    print(ans)
    for sim, doc in unconfirmed:
        print(f"可能相關（未確認）: {doc.splitlines()[0].strip()} {sim:.3f}")