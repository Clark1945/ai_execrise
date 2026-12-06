import pathlib
import requests
import chromadb
import re


OLLAMA = "http://localhost:11434"

def embed_many(texts):
    r = requests.post(f"{OLLAMA}/api/embed",
                      json={"model": "bge-m3", "input": texts}, timeout=300)
    r.raise_for_status()
    return r.json()["embeddings"]

client = chromadb.PersistentClient(path="./chroma_db")
try:
    client.delete_collection("kb_errors")
except Exception:
    pass
col = client.create_collection("kb_errors", metadata={"hnsw:space": "cosine"})

ids, docs, metas = [], [], []
for f in pathlib.Path("kb").glob("*.md"):
    text = f.read_text(encoding="utf-8")
    parts = re.split(r"(?m)^\\?##\s+", text)
    for i, chunk in enumerate(p.strip() for p in parts):
        if chunk:
            ids.append(f"{f.stem}-{i}")
            docs.append(chunk)
            metas.append({"source": f.name})

print("切出 chunk 數:", len(docs))

col.add(ids=ids, documents=docs, embeddings=embed_many(docs), metadatas=metas)
print(f"已建立 {len(docs)} 個 chunk")