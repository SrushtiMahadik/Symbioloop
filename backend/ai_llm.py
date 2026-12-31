import json
import os
import urllib.request

from dotenv import load_dotenv

load_dotenv()  # reads backend/.env

BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
API_KEY = os.getenv("LLM_API_KEY", "ollama")  # Ollama ignores the key


def ask(question):
    body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are SymbioAI, a helper for rubber waste reuse. Be brief."},
            {"role": "user", "content": question},
        ],
    }
    request = urllib.request.Request(
        BASE_URL + "/chat/completions",
        data=json.dumps(body).encode(),  # Python dictionary -> JSON bytes
        headers={
            "Authorization": "Bearer " + API_KEY,
            "Content-Type": "application/json",
            "User-Agent": "SymbioLoop/1.0",
        },
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        data = json.load(response)
    return data["choices"][0]["message"]["content"]


if __name__ == "__main__":  # runs only when you run this file directly
    print(ask("How can NBR rubber scrap be reused?"))