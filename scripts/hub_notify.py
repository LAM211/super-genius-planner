#!/usr/bin/env python3
"""Best-effort, secret-safe notifications for Super Genius Planner."""
import argparse
import json
import os
import re
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "config" / "policy.json"
TOPIC_PATTERN = re.compile(r"^[A-Za-z0-9_-]{32,64}$")


def load_policy(path: Path = DEFAULT_POLICY_PATH) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def build_notification(event: str, workflow: str, run_url: str, policy: dict):
    events = policy.get("notifications", {}).get("events", {})
    cfg = events.get(event, {})
    title = cfg.get("title", f"[Planner] {event}")
    if len(title) > 80:
        title = title[:77] + "..."
    message = f"Workflow: {workflow}\nRun: {run_url}" if run_url else f"Workflow: {workflow}"
    return title, message, cfg.get("priority", "default"), cfg.get("tags", [])


def _post_text(url: str, text: str, headers=None):
    hdrs = {"Content-Type": "text/plain; charset=utf-8"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=text.encode("utf-8"), headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=15):
        pass


def _post_json(url: str, payload: dict, headers=None):
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=15):
        pass


def _ntfy_url(server: str, topic: str):
    if not TOPIC_PATTERN.fullmatch(topic):
        raise ValueError("NTFY_TOPIC must be a random 32-64 character URL-safe value")
    parsed = urlsplit(server)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("NTFY_SERVER must be a clean HTTPS base URL")
    return f"{server.rstrip('/')}/{topic}"


def notify(event: str, workflow: str, run_url: str, environ=None) -> int:
    env = environ if environ is not None else os.environ
    policy = load_policy()
    title, message, priority, tags = build_notification(event, workflow, run_url, policy)

    topic = env.get("NTFY_TOPIC", "").strip()
    if topic:
        server = env.get("NTFY_SERVER", "").strip() or policy.get("notifications", {}).get("default_server", "https://ntfy.sh")
        try:
            url = _ntfy_url(server, topic)
            headers = {"Priority": priority, "Title": title}
            if tags:
                headers["Tags"] = ",".join(tags)
            token = env.get("NTFY_TOKEN", "").strip()
            if token:
                if "\r" in token or "\n" in token:
                    raise ValueError("invalid NTFY_TOKEN")
                headers["Authorization"] = f"Bearer {token}"
            _post_text(url, message, headers=headers)
            print(f"[Notify] ntfy sent event={event}")
        except Exception as error:
            # Notification delivery must never change the Planner's task result.
            print(f"[Notify] ntfy failed event={event} error={type(error).__name__}")
    else:
        print(f"[Notify] ntfy not configured; skipped event={event}")

    webhook = env.get("DISCORD_WEBHOOK_URL", "").strip()
    if webhook:
        try:
            _post_json(webhook, {"content": f"**{title}**\n{message}"})
            print(f"[Notify] Discord sent event={event}")
        except Exception as error:
            print(f"[Notify] Discord failed event={event} error={type(error).__name__}")

    token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = env.get("TELEGRAM_CHAT_ID", "").strip()
    if token and chat_id:
        try:
            _post_json(f"https://api.telegram.org/bot{token}/sendMessage", {"chat_id": chat_id, "text": f"{title}\n{message}"})
            print(f"[Notify] Telegram sent event={event}")
        except Exception as error:
            print(f"[Notify] Telegram failed event={event} error={type(error).__name__}")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", required=True)
    parser.add_argument("--workflow", default=os.getenv("GITHUB_WORKFLOW", "Super Genius Planner"))
    parser.add_argument("--run-url", default="")
    args = parser.parse_args()
    return notify(args.event, args.workflow, args.run_url)


if __name__ == "__main__":
    raise SystemExit(main())
