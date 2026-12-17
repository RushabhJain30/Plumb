"""Tiny client for a local LLM served by Ollama (free, runs on your own computer)."""
import json
import os
import urllib.request

DEFAULT_MODEL = os.environ.get("PLUMB_MODEL", "llama3.2")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")


class OllamaClient:
    name = "ollama"

    def __init__(self, model=DEFAULT_MODEL, url=OLLAMA_URL, timeout=120):
        self.model, self.url, self.timeout = model, url, timeout

    def complete(self, prompt, as_json=False):
        payload = {"model": self.model, "prompt": prompt, "stream": False,
                   "options": {"temperature": 0}}          # temperature 0 = as repeatable as possible
        if as_json:
            payload["format"] = "json"
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.load(resp)["response"]