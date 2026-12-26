# Security Policy

## Scope

**Products** is a curated Markdown directory (`README.md`) and a static GitHub Pages catalog generated from it (`scripts/build_site.py`). There is no backend server, user database, or payment processing.

## Reporting a Vulnerability

If you discover a security issue—such as:

- A malicious, hijacked, or phishing link in `README.md`
- An XSS or CSP bypass in the generated static site (`scripts/build_site.py` / `site/index.html`)
- A workflow or script vulnerability in `.github/workflows/` or `scripts/`

Please report it **privately** using GitHub Security Advisories:

- https://github.com/aamirmanisa/Products/security/advisories/new

For non-sensitive broken or redirected product links, please use the **Broken Link** issue template instead.

## Response

Maintainers aim to acknowledge valid security reports within **72 hours** and remediate confirmed issues promptly.
