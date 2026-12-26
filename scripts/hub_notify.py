#!/usr/bin/env python3
import argparse
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "config" / "policy.json"
TOPIC_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def load_policy(path: Path = DEFAULT_POLICY_PATH) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def build_notification(event: str, workflow: str, run_url: str, policy: dict):
    events = policy.get("notifications", {}).get("events", {})
    cfg = events.get(event, {})
    title = cfg.get("title", f"[Planner] {event}")
    if workflow:
        title = f"{title}"
        if len(title) > 80:
            title = title[:77] + "..."
    message = f"Workflow: {workflow}\nRun: {run_url}" if run_url else f"Workflow: {workflow}"
    priority = cfg.get("priority", "default")
    tags = cfg.get("tags", [])
    return title, message, priority, tags


def _post_text(url: str, text: str, headers=None):
    hdrs = {"Content-Type": "text/plain"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=text.encode("utf-8"), headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=8):
        pass


def _post_json(url: str, payload: dict, headers=None):
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=hdrs,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30):
        pass


def notify(event: str, workflow: str, run_url: str, environ=None) -> int:
    env = environ if environ is not None else os.environ
    policy = load_policy()
    title, message, priority, tags = build_notification(event, workflow, run_url, policy)

    sent = False

    topic = env.get("NTFY_TOPIC", "").strip()
    if topic:
        server = env.get("NTFY_SERVER", "").strip() or policy.get("notifications", {}).get("default_server", "https://ntfy.sh")
        try:
            parsed = urllib.parse.urlsplit(server)
            valid_server = (
                parsed.scheme == "https" and bool(parsed.hostname)
                and not parsed.username and not parsed.password
                and not parsed.query and not parsed.fragment
            )
        except Exception:
            valid_server = False
        if not TOPIC_RE.fullmatch(topic):
            print("[Notify] ntfy topic must be 1-128 URL-safe characters (letters, digits, underscores, hyphens); skipped")
        elif not valid_server:
            print("[Notify] ntfy server must be a valid HTTPS URL; skipped")
        else:
            headers = {"Priority": str(priority), "Title": str(title)}
            if tags:
                headers["Tags"] = ",".join(str(tag) for tag in tags)
            try:
                _post_text(f"{server.rstrip('/')}/{topic}", message, headers=headers)
                sent = True
            except Exception:
                # Notification delivery must never break Planner execution.
                print("[Notify] ntfy delivery failed; Planner continues")

    webhook = env.get("DISCORD_WEBHOOK_URL", "").strip()
    if webhook:
        _post_json(webhook, {"content": f"**{title}**\n{message}"})
        sent = True

    token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = env.get("TELEGRAM_CHAT_ID", "").strip()
    if token and chat_id:
        _post_json(
            f"https://api.telegram.org/bot{token}/sendMessage",
            {"chat_id": chat_id, "text": f"{title}\n{message}"},
        )
        sent = True

    if sent:
        print(f"[Notify] Sent event={event}")
    else:
        print(f"[Notify] No channel configured; skipped event={event}")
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
