# Community Living Toronto (clt.levvai.com)

CLT's skin of Levv for the demo of 14 Jan 2027. Source: `CLT Sprint 1
Requirements.xlsx`, tab "S01 CLT demo 14 Jan" (26 Dec), and the build pack in
`docs/`. Read `docs/RULES.md` before any work on CLT.

## Run it locally

```sh
cd levvai-backend && source scripts/local-env.sh
docker compose --env-file scripts/local-compose.env -f docker-compose.local.yml up -d --wait
.venv/bin/python manage.py migrate_schemas --shared
.venv/bin/python manage.py provision_tenant_pack clt --reset
.venv/bin/python manage.py runserver 127.0.0.1:8000

cd ../levvai-website-main && npm run dev -- -H 127.0.0.1 -p 3100
open http://clt.localhost:3100/auth/login
```

`clt.localhost` is the local domain (browsers send *.localhost to your machine);
`clt.levvai.com` is the production one. Both are in `tenant.toml`.

## Sample accounts

Every password is `Levv-CLT-2027!` (`tenant.toml [seed]`).

| Who | Sign in as | What to try |
|---|---|---|
| Program supervisor | amara.okafor@clt.levvai.test | Request a shift at Kipling House; sees only Kipling House and Lawrence Court |
| Program supervisor | ruth.adeyemi@clt.levvai.test | Birchmount House only |
| Scheduling team | tom.becker@clt.levvai.test | Scheduling page; open SH-…-00412, Ask Dana, Offer to all, Send to an agency |
| Scheduling lead | jessica.alvarez@clt.levvai.test | Final yes for Hana Yoshida (Workers) |
| Accounting | helen.park@clt.levvai.test | Sees rates and cost |
| Administrator | admin@clt.levvai.test | Settings: People and access, Modules (read only), Compliance policies |
| Levv's team | support@levvai.test | Settings, Modules: switch a part on or off |
| Agency contact | rita.gomez@northline.levvai.test | Open shifts, Offer a person, My people, Add and invite |
| Agency contact | owen.fraser@lakeshore.levvai.test | Add Paul Dumont, 1990-04-12, 416-555-0199: blocked |
| Float worker | dana.reyes@staff.clt.levvai.test | Worker portal: answer an offer |
| Float worker | sam.tran@staff.clt.levvai.test | Has an offer waiting at Lawrence Court |
| Staff | ben.carter@staff.clt.levvai.test | Answer an offer to all |
| Agency worker | grace.lee@mail.levvai.test | Home, My shifts, My proofs, My details |
| New agency worker | jacob.ross@mail.levvai.test | My onboarding: 2 of 4 tasks done |
| Invited worker | (link printed by provision) | Join: date of birth 1998-10-21 |

The data is made up and localized to Toronto: Ontario sites, 416-555-01xx
numbers, CA$, America/Toronto. It is the sample day of the screens: 18 shifts
filled today, three filled overnight by agencies, and five that need someone
(SH-…-00412 to 00416). Times are relative to when the seed ran.

## What is in and what is not

Built (S01, without group 4): Key users, Request process, Onboarding, Workers
and agency partners, the worker portal, and the rules the three workflows hold.
The rules the workflows hold (POL-22: 14 days, 30 and 60 minutes, 15-minute
reminder, the night path, the final yes) are tenant rules in Settings,
Compliance policies, and really drive what happens.

Not in this release:
- Group 4, Invoicing (`docs/rows/4-invoicing.md`). The *Supplier invoices*
  module is on, as CLT's set-up says, but has no menu item yet.
- The workflow builder wiring (WFL-37, WFL-40, WFL-41, WFL-01..44). The same
  steps run as fixed product logic driven by the rules above.
- Nova's staged answers (HOME-01, SHF-11, NOVA-18). Nova's suggestion on a
  shift (NOVA-17) is there, written by rule from the records.

Staged, as the rows say, and marked `STAGED:` in code: sending a filled shift to
the time system (INT-23), sending a cleared worker to the HR system (INT-25),
text messages (INT-24), own-staff hours from the time system (WKR-25, WKR-31:
loaded by the seed, then kept by Levv).
