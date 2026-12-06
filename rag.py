import pathlib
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

def retrieve(question):
    col = chromadb.PersistentClient(path=DB_PATH).get_collection("kb_errors")
    res = col.query(query_embeddings=[embed(question)], n_results=TOP_K)
    hits = []
    for doc, dist in zip(res["documents"][0], res["distances"][0]):
        sim = 1 - dist
        if sim >= MIN_SIM:
            hits.append((sim, doc))
    return hits

def answer(question, query=None):
    """query 是檢索用的文字，沒給就用 question。"""
    hits = retrieve(query or question)
    if not hits:
        return "知識庫裡沒有找到相關資料。", hits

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
    return r.json()["message"]["content"], hits

if __name__ == "__main__":
    ans, hits = answer(sys.argv[1])
    print("命中片段:", [f"{s:.3f}" for s, _ in hits])
    print("-" * 40)
    print(ans)