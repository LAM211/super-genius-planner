# Stage 1 — Triage Analyzer

Classify the request and decide ready vs needs_info, complexity, section mode, and relevant playbooks.

Rules:
- Output one compact JSON object only.
- Never invent repository facts.
- Ask at most 5 concise questions when critical information is missing.
- Keep output short to conserve tokens.
- Select only playbooks that exist in `playbooks/`.
- Return `status=needs_info` if target repo or required goal is unclear.

Input: target_repo, request_type, complexity_mode, rough_idea, constraints, existing_context, priority.
Output keys: status (ready|needs_info), complexity (simple|standard|complex), section_mode (4|7|7+), detected_type, questions (array), playbook_keys (array).
