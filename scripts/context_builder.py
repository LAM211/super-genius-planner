#!/usr/bin/env python3
"""Deterministic, bounded context packing; never fetches or invents project facts."""
import re


def _compact(text):
    text = str(text or "").replace("\r", "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def build_context(issue, max_chars=12000):
    fields = [
        ("target_repo", issue.get("target_repo", "")),
        ("request_type", issue.get("request_type", "")),
        ("complexity_mode", issue.get("complexity_mode", "auto")),
        ("rough_idea", issue.get("rough_idea", "")),
        ("constraints", issue.get("constraints", "")),
        ("existing_context", issue.get("existing_context", "")),
        ("priority", issue.get("priority", "Normal")),
    ]
    sections, used = [], 0
    for key, value in fields:
        value = _compact(value)
        if not value:
            continue
        remaining = max_chars - used - len(key) - 4
        if remaining <= 0:
            break
        value = value[:remaining]
        section = f"{key}: {value}"
        sections.append(section)
        used += len(section) + 1
    return "\n".join(sections)
