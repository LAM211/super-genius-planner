#!/usr/bin/env python3
"""Call LLM provider pool with fallback across Gemini / Groq / NVIDIA."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def load_providers(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _post_json(url: str, payload: dict, headers: dict, timeout: int) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", errors="replace")
    return json.loads(body)


def call_provider(name: str, cfg: dict, stage: dict, system_prompt: str, user_prompt: str) -> str:
    api_key = os.getenv(cfg.get("api_key_env", ""), "").strip()
    model = os.getenv(cfg.get("model_env", ""), "").strip() or cfg.get("default_model")
    timeout = int(stage.get("timeout_seconds", 60))
    temperature = float(stage.get("temperature", 0.2))
    max_tokens = int(stage.get("max_output_tokens", 2048))
    ptype = cfg.get("type", "openai_compatible")

    if not api_key:
        raise RuntimeError(f"{name}: missing API key env {cfg.get('api_key_env')}")

    if ptype == "gemini":
        url = f"{cfg['base_url'].rstrip('/')}/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}],
                }
            ],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        data = _post_json(url, payload, {"Content-Type": "application/json"}, timeout)
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as e:
            raise RuntimeError(f"{name}: unexpected response shape: {e}")

    # openai_compatible (Groq / NVIDIA)
    url = cfg["base_url"]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    data = _post_json(url, payload, headers, timeout)
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(f"{name}: unexpected response shape: {e}")


def _read_error_body(err: urllib.error.HTTPError) -> str:
    try:
        raw = err.read()
        if isinstance(raw, bytes):
            text = raw.decode("utf-8", errors="replace")
        else:
            text = str(raw)
        text = text.replace("\n", " ").replace("\r", " ").strip()
        return text[:500]
    except Exception as exc:  # pragma: no cover - defensive
        return f"<unreadable body: {exc}>"


def call_llm(stage_name: str, system_prompt: str, user_prompt: str, preferred: str = "auto", config_path: str = "config/providers.json") -> str:
    config = load_providers(config_path)
    stages = config.get("stages", {})
    stage = stages.get(stage_name, {})
    providers = config.get("providers", {})

    if preferred and preferred != "auto" and preferred in providers:
        order = [preferred]
    elif stage.get("preferred_order"):
        order = list(stage["preferred_order"])
    else:
        order = list(config.get("default_order", list(providers.keys())))

    retry_status = set(config.get("retry_on_status", [429, 500, 502, 503, 504]))
    max_retries = int(config.get("max_retries_per_provider", 1))

    errors: list[str] = []
    last_error = None

    for name in order:
        cfg = providers.get(name)
        if not cfg:
            errors.append(f"{name}: provider config missing")
            continue
        for attempt in range(max_retries + 1):
            try:
                return call_provider(name, cfg, stage, system_prompt, user_prompt)
            except urllib.error.HTTPError as e:
                body = _read_error_body(e)
                detail = f"{name}: HTTP {e.code} {e.reason} | {body}"
                errors.append(detail)
                last_error = e
                print(f"[llm] {detail}", file=sys.stderr)
                if e.code in retry_status and attempt < max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
            except Exception as e:
                detail = f"{name}: {type(e).__name__}: {e}"
                errors.append(detail)
                last_error = e
                print(f"[llm] {detail}", file=sys.stderr)
                if attempt < max_retries:
                    time.sleep(1.0)
                    continue
                break

    summary = " || ".join(errors) if errors else str(last_error)
    raise RuntimeError(f"All LLM providers failed for stage={stage_name}: {summary}")


def main():
    if len(sys.argv) < 4:
        print("Usage: call_llm_pool.py <stage> <system_prompt_file> <user_prompt_file> [preferred]", file=sys.stderr)
        return 2
    stage = sys.argv[1]
    system_prompt = Path(sys.argv[2]).read_text(encoding="utf-8")
    user_prompt = Path(sys.argv[3]).read_text(encoding="utf-8")
    preferred = sys.argv[4] if len(sys.argv) > 4 else "auto"
    result = call_llm(stage, system_prompt, user_prompt, preferred)
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
