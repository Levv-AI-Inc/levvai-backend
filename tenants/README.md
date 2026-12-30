# Tenant packs

Levv is one product. Each company (tenant) is a *skin* of it: the same code
with its own parts switched on, its own words, roles, rules and data. A skin is
values only, kept in this folder. Product code never asks which tenant it is in.

```
tenants/
  _default/tenant.toml   the general configuration a new company starts from
  clt/                   Community Living Toronto
    tenant.toml          its skin: domains, words, parts, roles and menus, teams,
                         worker types, requirements, rules
    seed/*.toml          its sample data (made up), loaded for demos and tests
    docs/                the requirement rows, steps and rules it was built from
```

The front end has the matching split: general machinery in
`levvai-website/src/tenancy/`, each tenant's look in `src/tenants/<skin>/`.

## Where things live in the product

| Folder | What it is | Tables |
|---|---|---|
| `apps/tenancy` | Tenant configuration: profile and skin, modules, words, access roles and menus, rules, record numbers. Loads packs. | `TenantProfile`, `TenantModule`, `Term`, `AccessRole`, `PolicySetting`, `NumberSequence` |
| `apps/people` | A user's sites, teams and their hours | `MembershipSite`, `Team`, `TeamMember` |
| `apps/notifications` | The bell, and email | `Notification` |
| `apps/workforce` | One worker record for own staff and supplier workers; proofs, onboarding tasks, schedule, time off, concerns | `WorkerType`, `Worker`, `WorkerSupplierLink`, `WorkerProof`, `OnboardingTask`, `SiteKnowledge`, `ScheduleBlock`, `TimeOff`, `PerformanceConcern` |
| `apps/shifts` | Shift cover: requests, offers to own staff, requests to suppliers | `SiteProfile`, `Shift`, `ShiftOffer`, `SupplierRequest` |

Existing records are extended, never copied (rule 2):

| Record | Extended with |
|---|---|
| `masterdata.Supplier` | licence, insurance, after-hours phone, payment terms, invoice frequency, who creates the invoice |
| `masterdata.SupplierCoverage` | `rank`: the supplier's place at a site (1 = usual) |
| `masterdata.SupplierAgreement`, `SupplierAgreementLine` | new, beside the supplier: the contract and its role/where/rate lines |
| `policies.WorkflowRequirement` | kind, qualification, needed to clear, expires, onboarding task for worker types |
| `audit.AuditEvent` | a readable summary, who or "Levv", old and new values (the Activity list) |
| `accounts.WorkerEngagement`, `WorkerInvite` | a shift-cover engagement and invite pointing at the tenant's worker record |
| `accounts.Membership` | unchanged; its role is named and permissioned per tenant by `tenancy.AccessRole` |

## Commands

```sh
source scripts/local-env.sh
.venv/bin/python manage.py provision_tenant_pack clt            # create tenant, domains, config, sample data
.venv/bin/python manage.py provision_tenant_pack clt --reset    # back to the start of the story
.venv/bin/python manage.py provision_tenant_pack clt --anchor 2027-01-14T11:52   # replay the demo moment
.venv/bin/python manage.py apply_tenant_pack clt                # re-apply config; keeps rules an admin changed
.venv/bin/python manage.py run_shift_clock                      # timeouts and reminders, for cron (pages also run it)
```

## Adding a tenant

1. Copy `_default/` to `tenants/<key>/` and change its values.
2. If it needs its own look, add `src/tenants/<key>/skin.ts` in the website and register it in `src/tenants/index.ts`.
3. `manage.py provision_tenant_pack <key>`.

A new kind of value (a new word, part, menu item or rule) is product work: add it
to `apps/tenancy/catalog.py` or `POLICY_DEFAULTS` first, so every tenant can use it.
