"""Direct Gemini REST API client — no SDK dependency, no grpc needed."""
import json
import time
import httpx

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_RETRIES = 3
RETRY_DELAYS = [2, 5, 10]


FALLBACK_MODELS = ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-pro"]


class GeminiClient:
    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        self.api_key = api_key
        self.model = model
        self.url = f"{GEMINI_API_URL}/{model}:generateContent?key={api_key}"
        self.models_to_try = [model] + [m for m in FALLBACK_MODELS if m != model]

    def _call_with_retry(self, payload: dict) -> dict:
        """Call Gemini API with retry on 429/5xx, trying fallback models."""
        last_err = None
        for model in self.models_to_try:
            url = f"{GEMINI_API_URL}/{model}:generateContent?key={self.api_key}"
            for attempt in range(MAX_RETRIES):
                try:
                    resp = httpx.post(url, json=payload, timeout=90.0)
                    if resp.status_code == 429:
                        if attempt < MAX_RETRIES - 1:
                            delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                            print(f"[VACHOUT] Gemini {model} 429, retry {attempt+1} in {delay}s")
                            time.sleep(delay)
                            continue
                        else:
                            print(f"[VACHOUT] Gemini {model} exhausted, trying next model")
                            break  # try next model
                    if resp.status_code >= 500:
                        delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                        print(f"[VACHOUT] Gemini {model} {resp.status_code}, retry in {delay}s")
                        time.sleep(delay)
                        continue
                    if resp.status_code == 404:
                        print(f"[VACHOUT] Model {model} not found, skipping")
                        break  # try next model
                    resp.raise_for_status()
                    print(f"[VACHOUT] Gemini {model} success")
                    return resp.json()
                except httpx.HTTPStatusError as e:
                    last_err = e
                    if e.response.status_code == 429:
                        break  # try next model
                    if e.response.status_code >= 500 and attempt < MAX_RETRIES - 1:
                        time.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])
                        continue
                    raise
                except Exception as e:
                    last_err = e
                    if attempt < MAX_RETRIES - 1:
                        time.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])
                        continue
                    break
        raise last_err or Exception("Gemini API failed after all models and retries")

    def _extract_text(self, data: dict) -> str:
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError(f"No candidates in Gemini response: {data}")
        parts = candidates[0].get("content", {}).get("parts", [])
        return parts[0].get("text", "") if parts else ""

    def generate(self, prompt: str, temperature: float = 0.7, max_tokens: int = 4096) -> str:
        """Call Gemini REST API and return text response."""
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
            },
        }
        data = self._call_with_retry(payload)
        return self._extract_text(data)

    def chat(self, messages: list, temperature: float = 0.7, max_tokens: int = 4096) -> str:
        """Multi-turn chat with Gemini. messages = [{"role": "user"|"model", "text": "..."}]"""
        contents = []
        for msg in messages:
            contents.append({
                "role": msg["role"],
                "parts": [{"text": msg["text"]}],
            })
        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        data = self._call_with_retry(payload)
        return self._extract_text(data)
