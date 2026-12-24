#!/usr/bin/env python3
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS_PATH = ROOT / "config" / "providers.json"


def load_providers():
    return json.loads(PROVIDERS_PATH.read_text(encoding="utf-8"))


def _post_json(url: str, payload: dict, headers: dict, timeout: int):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_provider(name: str, cfg: dict, stage: dict, system_prompt: str, user_prompt: str) -> str:
    api_key = os.getenv(cfg.get("api_key_env", ""), "").strip()
    if not api_key:
        raise RuntimeError(f"{name}: missing API key env {cfg.get('api_key_env')}")

    model = os.getenv(cfg.get("model_env", ""), "").strip() or cfg.get("default_model")
    timeout = int(stage.get("timeout_seconds", 60))
    temperature = stage.get("temperature", 0.1)
    max_tokens = stage.get("max_output_tokens", 2000)

    ptype = cfg.get("type", "openai_compatible")
    if ptype == "gemini":
        url = f"{cfg['base_url'].rstrip('/')}/{model}:generateContent?key={api_key}"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        data = _post_json(url, payload, {"Content-Type": "application/json"}, timeout)
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError(f"{name}: empty candidates")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts).strip()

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
    data = _post_json(
        url,
        payload,
        {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        timeout,
    )
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(f"{name}: empty choices")
    return choices[0]["message"]["content"].strip()


def call_llm(stage_name: str, system_prompt: str, user_prompt: str, preferred: str = "auto") -> str:
    config = load_providers()
    stage = config.get("stages", {}).get(stage_name, {})
    stage["timeout_seconds"] = config.get("timeout_seconds", 60)

    default_order = config.get("default_order", ["gemini", "groq", "nvidia"])
    preferred_order = stage.get("preferred_order", default_order)

    if preferred and preferred != "auto":
        if preferred in preferred_order:
            order = [preferred] + [p for p in preferred_order if p != preferred]
        else:
            order = [preferred] + [p for p in default_order if p != preferred]
    else:
        order = list(preferred_order)

    retry_status = set(config.get("retry_on_status", [429, 500, 502, 503, 504]))
    max_retries = int(config.get("max_retries_per_provider", 1))

    last_error = None
    for name in order:
        cfg = config.get("providers", {}).get(name)
        if not cfg:
            continue
        for attempt in range(max_retries + 1):
            try:
                return call_provider(name, cfg, stage, system_prompt, user_prompt)
            except urllib.error.HTTPError as e:
                last_error = e
                if e.code in retry_status and attempt < max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    time.sleep(1.0)
                    continue
                break

    raise RuntimeError(f"All LLM providers failed for stage={stage_name}: {last_error}")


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
