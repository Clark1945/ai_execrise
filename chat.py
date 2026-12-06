import requests

resp = requests.post(
    "http://localhost:11434/api/chat",
    json={
        "model": "qwen3:4b-instruct",
        "messages": [{"role": "user", "content": "你好，请用一句话介绍你自己"}],
        "stream": False,
        "think": False,
    },
    timeout=120,
)
resp.raise_for_status()
print(resp.json()["message"]["content"])