import sys
import requests
import chromadb

q = sys.argv[1]
r = requests.post("http://localhost:11434/api/embed",
                  json={"model": "bge-m3", "input": q}, timeout=120)
qv = r.json()["embeddings"][0]

col = chromadb.PersistentClient(path="./chroma_db").get_collection("kb_errors")
res = col.query(query_embeddings=[qv], n_results=3)

for doc, dist in zip(res["documents"][0], res["distances"][0]):
    print(f"相似度 {1 - dist:.3f} | {doc[:40]}...")