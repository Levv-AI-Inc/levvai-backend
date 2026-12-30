# Key Users: the requirement rows

Who signs in, what each one sees, and the two records behind every request: the user record and the site record.

From "S01 CLT rows" in `Levv master requirements v6 25 Dec.xlsx`. Do not change these rows here: ask Faraz, he keeps the master.

How to read a row. **Priority**: Must, Should, or Fixed (a move Levv makes by itself). **On 14 Jan**: Works (it really runs, on sample data), Staged (shown, but something behind it is not real yet; the row says what), Set up by us (a value in CLT's tenant, no code). **If time is short**: Protect (must really work) or Can show (may be shown from loaded data).

## 1. Sign-in, roles and what each person may see

### PPL-27 · Sign-in
*Must · Works · Protect*

**What it must do:** Single sign-on with the company's own login. For users without it: a password with rules, plus a code as a second step. A session ends after a set idle time.
- **Who sees it:** Everyone
- **In the product today:** Partly works: an SSO flag per user. Not tested.
- **How on 14 Jan:** Email and password only.
- **Left for after 14 Jan:** The company's own login (single sign-on) and the second step.

### PPL-08 · A role answers two questions
*Must · Works · Protect*

**What it must do:** For each kind of record (job postings, work orders, SOWs, workers, suppliers, timesheets, invoices, settings): which ones can they see (their own, their team's, their business units', or all), and what can they do (view, create or change, approve or accept, close). Example: a Hiring manager sees their own and their team's job postings, can create them, and sees no settings.
- **Who sees it:** Admin
- **Depends on:** SEE-01 to 04
- **In the product today:** Missing
- **How on 14 Jan:** Six fixed roles.
- **CLT's value:** Administrator, Scheduling team, Program supervisor, Accounting, Agency contact, Worker.
- **Left for after 14 Jan:** Roles an admin can change.

### PPL-30 · Starting permissions for each role
*Must · Set up by us*

**What it must do:** Levv ships with the permissions in the table at the end of this message. An admin can change any cell for any role except Administrator, which always does everything. There is always at least one active Administrator.
- **Who sees it:** Admin
- **Depends on:** PPL-07, PPL-08, SOC-01
- **In the product today:** Partly works: five fixed roles, each with a short fixed list
- **How on 14 Jan:** The six roles are loaded with their permissions.
- **Left for after 14 Jan:** The screen where an admin changes a permission.

### PPL-01 · Users list
*Must · Works · Can show*

**What it must do:** One list of everyone who can sign in to the company's Levv: name, email, access role, manager, business unit, status (Invited, Active, Inactive), last sign-in. Search, filter, export. An Access report button downloads a dated file of everyone, their role, what it covers, their manager and last sign-in. Stays Must.
- **Who sees it:** Admin
- **Depends on:** Statuses
- **Screen:** Settings, Users
- **In the product today:** Partly works: the list has role, status, business unit and cost centre. No manager, no last sign-in.
- **How on 14 Jan:** The list as it is today: name, email, role, status and site.
- **Left for after 14 Jan:** Manager, last sign-in and the Access report.

### PPL-03 · User record
*Must · Works · Protect*

**What it must do:** A record like any other, with a header, status and tabs. It holds name, email, access role, manager, business units, site, default cost centre, signing limit, teams and stand-in.
- **Who sees it:** Admin. Each person sees their own in My account.
- **Depends on:** ACT-1 to 9
- **Screen:** Settings, Users
- **In the product today:** Partly works: an edit panel with name, email, role, status, business unit, cost centre
- **How on 14 Jan:** Name, email, role, status, primary site and additional sites. Levv's team fills them in for CLT's sample users.
- **CLT's value:** From your Key Users tab: Sarah Thompson, USR-00124, Program supervisor, primary site Kipling House, additional site Lawrence Court.
- **Left for after 14 Jan:** Manager, signing limit, teams and stand-in.

### PPL-11 · Limit a person to part of the company
*Must · Works · Protect*

**What it must do:** On the user: which business units, sites, cost centres or legal entities their role covers. Example: Procurement for Canada only. For sites, a user has one primary site and can have more. What the person sees and can ask for follows these sites: a new request starts with the primary site filled in, and the list to pick from holds only the person's own sites.
- **Who sees it:** Admin
- **Depends on:** CMP-02 to 09
- **In the product today:** Partly works: one business unit and one cost centre per user
- **How on 14 Jan:** By site only.
- **CLT's value:** A program supervisor sees the sites on her user record. Example: primary site Kipling House, additional site Lawrence Court.

### PPL-29 · Same model outside the company
*Must · Works · Protect*

**What it must do:** Supplier contacts and workers are users too, each in their own Levv. A supplier contact's access is a short list of switches on the supplier record: job postings, work orders, SOWs, invoices, timesheets. A worker sees only their own records. Neither shows in the company's user list.
- **Who sees it:** Admin, Procurement
- **Depends on:** SPL-02, ONB-03
- **In the product today:** Missing
- **How on 14 Jan:** An agency contact and a worker each sign in and see only their own records.

### PPL-14 · Teams (the demo's Approval groups)
*Must · Set up by us*

**What it must do:** A "Teams" screen in the same area as Users. Teams such as IT, People Ops, Legal, Security, Finance sign-off. A team is used wherever a group acts: an approval step, an onboarding sign-off, a task, a notification. Each team says whether any one member can act or all must. When a team is asked to approve is set in the Workflow builder, not here.
- **Who sees it:** Admin
- **Depends on:** ONB-07, WFL-06
- **Screen:** Settings, Approval Groups
- **In the product today:** Partly works: "Approval Groups" has 7 groups with that rule. Onboarding requirements use them. No approval chain does.
- **How on 14 Jan:** One team is set up: the Scheduling team, with its members. Any one member can act.
- **CLT's value:** Scheduling team: 4 schedulers.
- **Left for after 14 Jan:** The screen is named "Approval Groups" today. Renaming it Teams.

### SOC-01 · Access by role, enforced on the server
*Must · Works · Protect*

**What it must do:** A person sees and does only what their role allows. Hiding a button is not enough; the server must refuse too. Example: a hiring manager who pastes the web address of another team's work order gets "no access".
- **Who sees it:** Everyone
- **Depends on:** PPL-08, PPL-30
- **In the product today:** Roles exist; not tested with a non-admin login

### SOC-02 · Every change is recorded
*Must · Works · Can show*

**What it must do:** Each create, edit, approval, status change and deletion records who, when, the old value and the new value. Nobody can edit or delete that record.
- **Who sees it:** Shown on each record's History tab to those allowed
- **Depends on:** Shared History tab
- **In the product today:** No History tab on the records seen
- **How on 14 Jan:** An Activity list on shifts, workers and invoices.
- **Left for after 14 Jan:** The History tab on every other record.

### SOC-11 · Every record has its own Levv number
*Must · Works · Can show*

**What it must do:** Levv gives every record a number the first time it is saved, even as a Draft. Example: JP-2026-0061, WO-2026-00031. Nobody types it. It never changes and is never used again. It is what people search by, and it shows in emails, History and downloads. A number from another system (Fieldglass, the ERP, the HR system, the old system at go-live) is kept beside it, and Levv matches on that when records arrive. One person is one worker number, across every assignment and supplier.
- **Who sees it:** Everyone
- **Depends on:** WKR-17, INT-03, INT-08, GLV-04, NOVA-07
- **In the product today:** Records have numbers. Some screens also show internal IDs.
- **CLT's value:** Shift numbers look like SH-2027-00412.

### HOME-06 · Notification bell
*Must · Works · Protect*

**What it must do:** Bell lists what changed since the last visit. Each item opens its record. Red dot only when something is unread.
- **Who sees it:** Everyone, own events only.
- **Depends on:** WFL-21, ACT-4
- **Screen:** Screens 03, 25, 26, 28, 36, 37
- **In the product today:** Red dot always shows. Clicking does nothing.
- **How on 14 Jan:** The bell and its list, in Levv. The worker and the agency also get an email.
- **CLT's value:** No Inbox in CLT's menu. A notification tells: the scheduling team of a new request and of every answer; the requester who is coming; the agency of a shift to fill; the supervisor of an invoice line to decide; the worker of an offer.

## 2. CLT's words, CLT's menu and the parts of Levv CLT uses

### CUS-13 · The company's own words
*Must · Set up by us*

**What it must do:** Levv's built-in names can be replaced with the company's own words, everywhere they show: the menu, page titles, buttons, emails, and the supplier's and the worker's pages. The record underneath stays the same, so reports and connections do not change. Example: Supplier shows as Agency partner, Hiring manager as Program supervisor, Onboarding as Clear to work.
- **Who sees it:** Administrators set them. Everyone sees them.
- **Depends on:** CUS-12
- **In the product today:** Missing
- **How on 14 Jan:** Levv's team sets the words for CLT.
- **CLT's value:** Supplier = Agency partner. Hiring manager = Program supervisor. Program office = Scheduling team. Onboarding = Clear to work. Shifts page = Scheduling. Invoices = Agency invoices. Worker stays Worker.
- **Left for after 14 Jan:** The screen where an admin changes a word.

### CMP-16 · Modules: the parts of Levv a company uses
*Should · Works · Can show*

**What it must do:** Settings, Company, a tab named Modules. It lists Levv's parts, each On or Off for this company: Shift cover; Onboarding; Supplier invoices; Supplier portal; Worker pages; Nova; Job postings and work orders; Statements of work; Timesheets and expenses; On top of SAP Fieldglass. Each line says what the part adds, the name this company uses for it (CUS-13), and what it adds in Settings. Only Levv's own team can switch a part. The company's administrator sees the page and cannot change it.
- **Who sees it:** Levv's team sets it. Administrators see it.
- **Depends on:** CMP-02, CUS-13, CMP-17
- **Screen:** Screen 23
- **In the product today:** Missing
- **How on 14 Jan:** The page shows CLT's parts. Levv's team can switch a part on or off there.
- **CLT's value:** On: Shift cover, Onboarding (Clear to work), Supplier invoices (Agency invoices), Supplier portal (Agency portal), Worker pages, Nova. Off: Job postings and work orders, Statements of work, Timesheets and expenses, On top of SAP Fieldglass.

### CMP-17 · What switching a part on or off changes
*Must · Set up by us*

**What it must do:** The menu (PNL-7) and the buttons on Home (HOME-12) follow the parts that are On. In Settings the panel is the same for every company. Inside it, Workflows, Compliance policies, Custom fields and Access roles list only what belongs to the parts that are On, with one line naming the parts that are Off. Switching a part On brings its starting workflows and rules (WFL-02). Switching a part Off hides it and deletes nothing: its records stay and can be read. Example: a company that only fills shifts sees no job posting workflows and no rate rules.
- **Who sees it:** Everyone
- **Depends on:** CMP-16, PNL-7, WFL-02, POL-01
- **Screen:** Screen 23
- **In the product today:** Missing
- **How on 14 Jan:** CLT's six parts are set by Levv's team. The menu, Home and the Settings lists follow them.

### PNL-7 · The menu follows what the company uses
*Must · Set up by us*

**What it must do:** Each item on the menu shows only if the company has that part of Levv switched on, and only to people whose role covers it. Example: a company that only fills shifts sees no Job postings, Work orders or SOWs. An item can carry a different name for a role. Example: the Shifts page is "Scheduling" for the scheduling team and "Requests" for a program supervisor, who sees only the shifts at her own sites (SHF-08).
- **Who sees it:** Everyone
- **Depends on:** PNL-6, PPL-08, CMP-16, SHF-08
- **Screen:** Screen 23
- **In the product today:** Missing
- **How on 14 Jan:** CLT's menu is set by Levv's team.
- **CLT's value:** Scheduling team: Home, Scheduling, Workers, Agency partners, Agency invoices, Reports, Settings. Program supervisor: Home, Requests, Workers, Agency invoices. Hidden: Job postings, Work orders, SOWs, Timesheets, Expenses.
- **Left for after 14 Jan:** The switch for each part, in Settings.

### PNL-6 · Shifts in the panel
*Must · Works · Can show*

**What it must do:** Add Shifts to the panel, below Work orders. People who never deal with shifts do not get the item.
- **Who sees it:** Scheduling team, supervisors, Procurement
- **Depends on:** SHF-06
- **Screen:** Screen 03
- **In the product today:** Missing
- **CLT's value:** Shown as "Scheduling".

### CMP-15 · The company's mark and colour
*Should · Set up by us*

**What it must do:** Captured: the company's logo, a short mark for small spaces, and one colour. Front end: they show at the top of the menu for the company's own people, at the top of the phone pages and in emails, with "Powered by Levv" at the foot. A supplier sees its own name there, with "Agency partner of" and the company's name. Example: a "CLT" tile and a coloured bar above the menu.
- **Who sees it:** Administrators set it. Everyone sees it.
- **Depends on:** CMP-02, CUS-13
- **Screen:** Screen 01
- **In the product today:** Missing
- **How on 14 Jan:** A stand-in tile and colour are loaded.
- **CLT's value:** CLT's real logo and colour are to come from CLT. The mock-ups use a stand-in for both.
- **Left for after 14 Jan:** The Settings screen, and the real logo.

### SPL-02 · The supplier's own Levv
*Must · Works · Protect*

**What it must do:** Supplier users sign in to their own Levv with a shorter menu: Inbox, Job postings, Work orders, Workers, Timesheets, Invoices. They see only what was sent to their company. A supplier that fills shifts also gets Open shifts, My shifts and My people. One that only fills shifts sees just those three and Invoices.
- **Who sees it:** Supplier users
- **Depends on:** SUPP: contact access
- **Screen:** Screens 11, 32
- **In the product today:** Missing: no supplier sign-in was seen
- **How on 14 Jan:** Open shifts, My shifts, My people and Invoices.

### SPL-14 · Each side has its own look
*Should · Works · Can show*

**What it must do:** The company's Levv, the supplier's Levv and the worker's pages each have their own colour for the menu, the top of the page and the main buttons, and a label that says which one it is, so nobody can mistake whose view they are in. The company's mark (CMP-15) stays on all three. Example: the company's Levv is navy and blue, the agency portal is green, the worker's pages are terracotta.
- **Who sees it:** Everyone
- **Depends on:** SPL-02, ONB-03, CMP-15
- **Screen:** Screens 11, 32
- **In the product today:** Missing
- **CLT's value:** Your ask of 24 Dec. Navy for CLT's own people, green for an agency partner, terracotta for a worker.

## 3. The company, its sites and its job roles

### CMP-02 · Company name
*Must · Set up by us*

**What it must do:** Captured: one name for the whole company. Front end: suppliers and workers see it on their pages and in emails. Example: "Levv, for Acme Canada", "working with Acme Canada".
- **Who sees it:** Administrator in Settings. Suppliers and workers on their pages.
- **Depends on:** Used by SPL, ONB
- **In the product today:** Not there
- **How on 14 Jan:** Loaded.
- **CLT's value:** Community Living Toronto.

### CMP-05 · Cost centre
*Must · Set up by us*

**What it must do:** Captured: code, name, business unit, legal entity, status. Front end: picked on a new job posting, where a person is offered the cost centres of the business units their role covers. On a SOW, "Who pays" splits across one or more by percentage. Shown on the job posting, work order, SOW, timesheet and invoice.
- **Who sees it:** Administrator in Settings. Company users on a record. Never suppliers or workers.
- **Depends on:** Used by JPC, SOWC, JOB, WO, SOW, TIME, INV
- **In the product today:** Also has owner email, currency, budget, GL account and ERP code. Legal entity is typed as text.
- **How on 14 Jan:** Loaded for the sample sites.
- **Left for after 14 Jan:** The Settings screen.

### CMP-06 · Site
*Must · Set up by us*

**What it must do:** Captured: code, name, city (optional), province or state, country, legal entity, status. Front end: picked on a new job posting, where it fills in the location and the legal entity. Shown as "Toronto, ON · Toronto HQ". A supplier's rate line applies to a country, a province or state, or one site. Country and province decide the classification check rules and which holidays count. There is no separate Locations list.
- **Who sees it:** Administrator in Settings. Everyone on a record, including the supplier and the worker.
- **Depends on:** Used by JPC, SPL, ONB, SUPP-26, SUPP-27
- **In the product today:** Two tabs, Locations and Worksites, with no link between them. Worksites also has street address, time zone, currency, hours, latitude, longitude and tax fields.
- **How on 14 Jan:** Four sample sites are loaded.
- **CLT's value:** Sample sites for the demo: Birchmount House, Kipling House, Lawrence Court, Danforth Day Program. CLT has more than 80. From your Key Users tab: SITE-001 Kipling House, Toronto ON, cost centre CC-1045.
- **Left for after 14 Jan:** The Settings screen, and CLT's real list.

### CMP-14 · What a site needs
*Must · Set up by us*

**What it must do:** On the site: the kind of program, the qualifications a worker must hold to work there, the supplier that usually serves it with the order of the others after it (SUPP-42), and who its supervisors are. The supervisors are read from the user records (PPL-11), not typed a second time. A new shift request at the site starts with these needs filled in. Example: Kipling House, group living, needs medication training, usual agency Northline Staffing.
- **Who sees it:** Administrators set it. Supervisors and the scheduling team see it on a request.
- **Depends on:** CMP-06, WKR-26, SUPP-42, PPL-11
- **In the product today:** Missing
- **How on 14 Jan:** Loaded for the sample sites.
- **CLT's value:** Kinds of program: group living, day program, individualized support, Passport, specialised services.
- **Left for after 14 Jan:** The Settings screen.

### JRL-01 · One list of job roles
*Must · Set up by us*

**What it must do:** The company keeps one list of its job roles, such as Software Engineer. A role says what the work is. It does not say where (the site does) or what it costs (each supplier's rates do). So Software Engineer exists once, not once per city. Everything that asks for a role picks from this list.
- **Who sees it:** Administrators manage it in Settings. Everyone else sees roles as a pick list and as a label on records.
- **In the product today:** The tab is called Roles. A role is a name plus a city, country, currency and unit, so the same role is repeated for each city.
- **How on 14 Jan:** Loaded.
- **CLT's value:** One role to start: Support worker.
- **Left for after 14 Jan:** The Settings screen.

### JRL-02 · What a job role holds
*Must · Set up by us*

**What it must do:** Code, name, group (optional), paid by (hour or day), hours a week, status (Active or Inactive). The code is the company's own; if it has none, Levv gives one. The code never changes. Hours a week fills the hours on a new job posting. Paid by sets the rate wording and the budget sum. Group lets a workflow or an onboarding plan apply to several roles at once. Example: JR-1011, Project Coordinator, Projects, Hour, 37.5, Active.
- **Who sees it:** Same as JRL-01
- **Depends on:** CMP-03, CMP-06
- **In the product today:** Has name, unit (hour or day), an active switch and a generated code. Also has country, region, city, currency and description, which go. No hours a week and no group.
- **How on 14 Jan:** Loaded.
- **CLT's value:** Paid by the hour.
