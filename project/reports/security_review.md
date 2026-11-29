# Security review

**Review type:** local source/configuration inspection, automated dependency audit, and functional API/browser checks. This is not an independent penetration test or security certification.

| Finding | Severity | Status |
|---|---|---|
| No authentication or authorization layer | High for deployment | Open; deployment requires an identity/access architecture |
| No rate limiting, abuse monitoring, or WAF | High for public exposure | Open; place behind reviewed gateway controls |
| TLS termination and external secret management not part of local runtime | High for deployment | Open; configure and verify in target environment |
| No durable audit event pipeline or operational alerting | Medium/High | Open operational gate |
| Some API routes lack strict typed response schemas | Medium | Deferred engineering improvement |
| No known vulnerabilities reported by current dependency audits | Informational | Backend and root/research `pip-audit`, plus frontend `npm audit --audit-level=low`, clean at review time |
| CSV exports and user inputs | Low/Medium | CSV escaping, UTF-8 output, range/type validation and safe route resource selection improved and exercised; broader fuzz testing not performed |
| Dataset licensing and jurisdictional privacy duties | High/unknown | Must be reviewed with source terms and intended deployment jurisdictions; repository inspection cannot grant commercial rights |

## Controls reviewed

Reviewed environment/configuration handling, CORS configuration, API validation and error presentation, local file/resource selection, generated downloads, browser storage use, debug/deployment configuration, model/data response boundaries, and dependency audit outputs. No secret values were intentionally printed or placed in browser-facing reports. Production CORS configuration is required by the deployment configuration; actual production origins were unavailable for verification.

## Required external work

Independent penetration test, deployment threat model, identity and least-privilege review, TLS and secret-management verification, privacy/legal and dataset licensing review, jurisdiction-specific regulatory analysis, production logging/retention review, backup/restore test, incident response exercise, and ongoing dependency monitoring remain open. Do not treat the clean local dependency audit as a security approval.
