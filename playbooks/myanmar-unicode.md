# Playbook — Myanmar Unicode & Localization

## Focus Areas
- All Myanmar text must be Unicode (not Zawgyi).
- Embed a Unicode Myanmar font (e.g., Noto Sans Myanmar or Padauk) in the app to avoid device font issues.
- Avoid mixing Zawgyi and Unicode strings in content, UI, or JSON.
- Test on devices with different default fonts/locales.
- Keep translations consistent in tone and terminology.
- Preserve original source text where required by content policy.

## Deterministic Checks
- Scan content/JSON/Markdown for Zawgyi-only code points or known Zawgyi patterns.
- Ensure required Myanmar Unicode font is declared/bundled where applicable.
- Report any mixed-script strings for human review.
