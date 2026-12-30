# Rules for building CLT in Levv

Read this file before any work on Community Living Toronto (CLT). It is short on purpose.

## What this is
CLT is Levv's first customer. The demo is on 14 Jan 2027. CLT is **a tenant of Levv**, not a new product: the same Levv with some parts switched on, CLT's words, CLT's rules and CLT's data.

## Where things are
- `docs/clt/rows/` the requirement rows, one file per area. Every row has an ID, for example SHF-10.
- `docs/clt/steps.md` each process step by step: who acts, what Levv does behind, the data.
- `docs/clt/screens/` a picture of every screen, numbered. The number is the one the rows use ("Screen 04").
- `docs/clt/tenant-setup.md` the values to set in CLT's tenant.
- `prompts/` the work, cut into ordered pieces.

## The rules
1. **Build parts of the product, not CLT code.** Anything new sits behind the switch for its part (CMP-16, CMP-17) and works for any company. No `if tenant is CLT` anywhere. What is special to CLT is a setting, a workflow or data in its tenant.
2. **Use the records that exist.** An agency is a supplier. A float worker is a worker with a type. An agency invoice is an invoice. Extend the record; never make a second one beside it.
3. **Code says the product's words, the screen says CLT's.** In code: supplier, hiring manager, shift. On CLT's screens: Agency partner, Program supervisor, Scheduling. The words come from the tenant's settings (CUS-13).
4. **The row is the requirement.** Do not add features no row asks for. If a row is unclear, or disagrees with the code or with another row, stop and ask. Name the row IDs in your plan, your commits and your summary.
5. **"On 14 Jan" is a promise.** Works: it really runs, on sample data. Staged: it is shown, the part that is not real is marked in the code with `STAGED:` and the row ID, and you list it in your summary. Set up by us: a value in the tenant, no code. Never fake a row marked Works.
6. **The workflow is what runs.** CLT's three processes are three workflows in the builder (WFL-37, WFL-40, WFL-41). The steps happen because the published workflow says so, and a changed value there changes what happens. Do not hard-code the order of a process.
7. **Every screen is a desktop web page.** There is no phone app.
8. **Send back, never Reject.** There is no Rejected status.
9. **Who sees what is decided on the server,** not by hiding things on the screen. A program supervisor never sees hours in a pay period, overtime, rates, cost, or who said no. An agency sees only its own people and shifts sent to it, never a cost centre, a requester's note, or a reason that came from another agency. A worker sees only her own records.
10. **Tell people with a notification,** in Levv and by email. CLT has no Inbox in its menu.
11. **Record everything.** Every change is on the record's activity with who and when (SOC-02). Every record has its own Levv number (SOC-11).
12. **Nova explains and suggests. It never acts.** Fixed rules decide who can take a shift; Nova gives the reason.
13. **Data.** Sample data only: no real CLT people, sites or agencies. Levv stores no government ID numbers. Levv does not do taxes.
14. **Screens.** The pictures are the target for what is on each page and its words. Build them with the product's own components and styles. The dark strip under a picture, "For the builder", is a note and not part of the screen. Where a strip and a row file disagree, the row file wins. The sample names in the pictures may differ from the loaded data.

## How to work on each prompt
1. Read the rows, the steps and the screens the prompt names.
2. Look at what the product has today (each row says so under "In the product today").
3. Before writing code, give a plan of ten lines or fewer: what you will reuse, what is new, what data you add. Wait for a yes.
4. Build. Write a test, or a click-path a person can follow, for every line under "Done when".
5. End with a summary: rows done, rows not done and why, anything Staged, anything you had to guess.

## When time is short
Rows marked **Protect** must really work. Rows marked **Can show** may be shown from loaded data. Say which you did.
