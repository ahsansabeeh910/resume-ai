# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :---: |
| 2.0.x | Yes |
| 1.x | No |

## Built-In Security & Privacy Controls

ResumeAI implements defense-in-depth protections for candidate PII and API endpoints:

- **Zero Secrets in Git:** All runtime API keys (`GEMINI_API_KEY`, `DATABASE_URL`) are loaded exclusively via `.env` files excluded by `.gitignore`. Only sanitized `.env.example` templates are committed.
- **PII Redaction Mode (`mask_pii`):** Candidates can mask Name, Email, and Phone numbers (`[CANDIDATE_NAME]`, `[REDACTED_EMAIL]`, `[REDACTED_PHONE]`) before sending resume context to external LLM APIs.
- **Per-Resume Cryptographic Ownership Tokens:** Every uploaded resume receives a 43-character opaque hex token (`X-Resume-Token`) required for reading, job matching, chatting, tracking, or deleting records.
- **Strict File Validation & Ephemeral Disk Storage:** Uploads enforce magic-byte headers (`%PDF-` or `PK\x03\x04`), size caps (`<= 10 MB`), and page caps (`<= 10 pages`), and immediately unlink temporary files in a `finally` block.
- **SSRF Protection on Job URL Import:** `validate_public_http_url()` restricts schemes to `http`/`https` and blocks `localhost`, loopback, RFC1918 private networks, and cloud metadata IPs (`169.254.169.254`).
- **Sliding-Window Rate Limiting & Explicit CORS:** Per-IP sliding-window limits guard upload, job-match, and AI chat endpoints, while `CORS_ORIGINS` rejects wildcard `*`.

## Reporting a Vulnerability

If you discover a security vulnerability, please **do not** open a public GitHub issue. Instead, report it privately via email to `ahsansabeeh910@gmail.com` with steps to reproduce. You will receive an acknowledgement within 48 hours.
