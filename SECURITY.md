# Security Policy

## Supported Versions

Only the latest release version is actively supported with security updates.

| Version | Supported |
| --- | --- |
| 2.x | Yes |
| < 2.0 | No |

## Reporting a Vulnerability

If you discover a security vulnerability in this project, please **do not open a public issue**. 

Instead, report it by emailing the maintainer directly at ajayreddywadi@gmail.com. We will acknowledge receipt of your report within 48 hours and coordinate a fix release within 14 days.

## Security fixes (reviewed 2026-12-23)

Categories are from the OWASP Top 10:2025. "Test" means a test in `tests/test_security.py`.

| Issue | Severity | OWASP | Fix | How verified |
| --- | --- | --- | --- | --- |
| Public fallback `SECRET_KEY` allowed forged sessions | Critical | A04 Cryptographic Failures | Env var or random key; production and Compose require it | Forged cookie reproduced before the fix; test |
| Session cookie not marked `Secure` | Medium | A02 Security Misconfiguration | `Secure` when `APP_ENV=production` (`HttpOnly`, `SameSite=Lax` already set) | Test of app config |
| CORS accepted any origin with cookies | High | A02 Security Misconfiguration | Origin allowlist (`CORS_ORIGINS`) | Reproduced before; test |
| No CSRF protection | Medium | A01 Broken Access Control | Session token required in `X-CSRF-Token` | Tests reject missing and wrong tokens; browser flows |
| Unlimited login attempts | Medium | A07 Authentication Failures | 5 per IP and email, 20 per IP, per 15 minutes | Test |
| No upload size or content check | Medium | A06 Insecure Design | 5 MB cap, content check, DOCX unpacked-size cap | Tests; DOCX upload in browser |
| Script injection through job date | High | A05 Injection | Escape the value | Script ran in browser before, not after; test |
| Script injection through recent searches (own browser) | Low | A05 Injection | Removed inline handler | Test of page source |
| Job links relied only on the server URL check | Low | A05 Injection | Browser allows only `http(s)` | Test |
| Formula injection in CSV/Excel exports | Medium | A05 Injection | Prefix risky cells with a quote | Tests; browser CSV download |

## Tool results

- **bandit 1.9.4** (excluding tests): one medium finding, B104, binding to `0.0.0.0`. Kept so Docker can reach the server.
- **pip-audit:** `pillow 13.0.0`, CVE-2026-137940, no fixed version listed. The local environment's `pip 24.0` also had advisories.
- **OWASP ZAP 2.17.1** quick scan of `http://127.0.0.1:5000`, unauthenticated: no High alerts. Medium: no CSP, no anti-clickjacking header, no Subresource Integrity. Low: server version header, no `X-Content-Type-Options`. It made **no requests to any `/api` endpoint**, so it covers only the page served at `/`.

## Remaining risks

- The ZAP headers above are not fixed.
- Logout does not revoke a copied session cookie, because sessions are stored client-side.
- The login limit is per process and resets on restart. Behind a proxy, users may share one IP.
- Registration reveals whether an email already has an account.
- Passwords need only 6 characters.
- Emails and resume filenames are written to logs.
- `/api/jobs` and resume endpoints have no general rate limit.
- A crafted PDF within 5 MB could still be slow to parse.
- The app runs on Flask's development server with no HTTPS of its own.

## Not verified

- The Docker images and Compose setup were not run.
- `Secure` cookies were not tested over real HTTPS.
- Exports were not opened in Excel or another spreadsheet app.
