# Compliance

<!-- Newest review first. Keep earlier reviews below as history. -->

## Review — 2026-12-29

**What was reviewed:** levvai-backend, branch `clt-tenant` (commit de3ce0a: tenant packs, the CLT pack and seed, apps tenancy/people/notifications/workforce/shifts), before deploying to Cloud Run `levvai-backend` (project levvai, us-east1).
**Verdict:** Ready to publish (no blockers). Fix the items below before CLT's real workers use onboarding.
**Not legal advice:** this review lowers risk but can't rule out claims. Items marked *Lawyer* need a professional opinion.

### Blockers
None.

### Fix soon
| # | Area | Finding | Where | Fix | Status |
|---|---|---|---|---|---|
| F1 | Privacy / storage | Uploaded proofs (police checks, certificates) go to the container's local disk. On Cloud Run that disk is per-instance and wiped on restart, and the files sit outside any access control or retention rule. | `levvai/settings.py:141` (MEDIA_ROOT), `apps/workforce/models.py:168` | Before onboarding real workers: store proofs in a private bucket (django-storages + GCS, no public URLs), with a retention period agreed with the customer. | Open |
| F2 | App security | Proof uploads have no file size or type check. | `apps/workforce/views.py:506`, `:603`; `apps/workforce/onboarding.py:262` | Accept only PDF/JPEG/PNG up to a set size (e.g. 10 MB); reject others with a plain message. | Open |
| F3 | Privacy | The new features hold sensitive worker data: date of birth, mobile, police check results and dates. CLT is the controller and Levv the processor under PIPEDA. | `apps/workforce/` | Have a data processing agreement with CLT and a privacy notice workers see when they join (the worker portal join page is the natural place) before real use. *Lawyer* for the agreement. | Open |
| F4 | Secrets | The CLT pack has a fixed sample password that is now public in the repo. Running `provision_tenant_pack clt` with seed data on production would create accounts anyone could sign in to. | `tenants/clt/tenant.toml:48` | On production run only `provision_tenant_pack clt --no-seed`, or always pass `--password` with a generated one. | Open |
| F5 | App security | Session and CSRF cookies are not marked Secure (pre-existing, not from this branch). | `levvai/settings.py` (no `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE`) | Set both to `not DEBUG`. | Open |

### Notes
- The scanner's "assigned secret" hits are test passwords in test files (pre-existing); none are real credentials. `cloudrun.env` (real secrets) is not tracked.
- `gunicorn.conf.py` binds 0.0.0.0, which Cloud Run needs.
- The invite join endpoint checks the date of birth and locks after the policy's number of failed tries; the login `next` path is limited to same-site paths (`apps/accounts/profile.py:62`), so no open redirect.
- "Community Living Toronto" and its colours are used as the customer's own tenant skin. Keep their written OK to use their name and branding on clt.levvai.com.
- The seed data is made up (no real CLT staff or workers, no government ID numbers).
- If this project is outside your day job, check your employment agreement's IP and outside-work clauses (not reviewed here).

### Checked
- Scanner run: 26 "assigned secret" hits, all test fixtures; no secret-bearing files committed; no secrets in history; no media files; one 0.0.0.0 bind (needed).
- Vulnerability audit: pip-audit not installed; the branch adds no Python dependencies.
- Checklist sections reviewed: A, B, F, H, I. Skipped as not applicable: C (no media), D (customer's own brand), E (no third-party APIs added), G, J (no new public terms), K (no AI added).

### Skipped by the user
- None.
