# Workers: the requirement rows

One list for agency workers and CLT's own staff, the agency partners (the supplier list and record of the main product), and the worker portal.

From "S01 CLT rows" in `Levv master requirements v6 25 Dec.xlsx`. Do not change these rows here: ask Faraz, he keeps the master.

How to read a row. **Priority**: Must, Should, or Fixed (a move Levv makes by itself). **On 14 Jan**: Works (it really runs, on sample data), Staged (shown, but something behind it is not real yet; the row says what), Set up by us (a value in CLT's tenant, no code). **If time is short**: Protect (must really work) or Can show (may be shown from loaded data).

## 1. One list of workers: agency workers and CLT's own staff

### WKR-24 · Worker type, and who the worker works for
*Must · Works · Protect*

**What it must do:** Every worker has a type from the company's own list, shown as a tag beside the name wherever a worker is listed. A second field, "Works for", holds the supplier for a supplier's worker and the company itself for its own staff. The Workers page has a tab for each type and one for All, each with its count. The type and "Works for" are what tell workers apart everywhere: who is listed first for a shift (POL-22), who has a rate, who is invoiced. The company's own staff are workers in Levv too: the same list and the same record, with no supplier and no rate. Example: Float, Relief, Staff, Agency worker.
- **Who sees it:** Administrators set the list. Everyone who sees workers sees the type.
- **Depends on:** WKR-06, POL-22
- **Screen:** Screen 07
- **In the product today:** Missing
- **How on 14 Jan:** The four types, the tabs and "Works for".
- **CLT's value:** Float (about 70 people), Relief (35 to 40), Staff, Agency worker (about 279). Works for: Community Living Toronto, or one of the four agencies.
- **Left for after 14 Jan:** The screen where an admin changes the list.

### WKR-01 · Real workers only
*Must · Works · Protect*

**What it must do:** A worker appears here in one of four ways: their work order is accepted; they are added under a SOW; a supplier adds them for shift cover (SHF-02), and the record shows Onboarding until they are cleared; or they are the company's own staff, loaded from the HR or time system (WKR-25). Nobody types a worker in on this page.
- **Who sees it:** Everyone allowed.
- **Depends on:** Work orders, SHF-02, WKR-25
- **Screen:** Screen 07
- **In the product today:** Four sample workers.

### WKR-25 · The company's own staff are loaded, not typed
*Must · Staged*

**What it must do:** Own staff who can cover shifts arrive from the HR or time system, by connection or as a file (INT-06): name, work email, mobile number, type, home site, contracted hours in a pay period, and qualifications with their dates. Changes arrive the same way. Someone who has left stops being offered shifts.
- **Who sees it:** Administrators, scheduling lead
- **Depends on:** INT-23, INT-06, WKR-24
- **Screen:** Screen 07
- **In the product today:** Missing
- **How on 14 Jan:** A sample file of about 20 staff is loaded once before the demo.
- **CLT's value:** From Workforce Manager and Dynamics F&O. Float staff first.
- **Left for after 14 Jan:** The real feed, or a file CLT sends each day.

### WKR-03 · One person, one record
*Must · Works · Protect*

**What it must do:** Someone who returns, or works on two engagements, is one worker with all their assignments. Example: "Sam Okafor, 2 assignments, 14 months in total".
- **Who sees it:** Everyone allowed.
- **Screen:** Screens 08, 45
- **In the product today:** None.

### WKR-04 · Same look as other lists
*Must · Works · Can show*

**What it must do:** Looks and works like Job postings and Work orders.
- **Who sees it:** Everyone.
- **Depends on:** JOB-02
- **Screen:** Screen 07
- **In the product today:** A different design.

### WKR-06 · Columns that matter
*Must · Works · Protect*

**What it must do:** Columns are worker and role, type, works for, status, clear to work with "cleared until" for a supplier's worker, home site and last shift. Keep the worker number. Filter by type, works for, site, qualification and clear to work.
- **Who sees it:** Everyone.
- **Screen:** Screen 07
- **In the product today:** Worker, ID and type, lifecycle, ends, compliance.

### WKR-05 · Clear status
*Must · Works · Can show*

**What it must do:** Status is Onboarding, Active, Offboarding or Closed, with what is holding it up. Example: "Onboarding, 2 of 4 items done, waiting on IT".
- **Who sees it:** Everyone.
- **Depends on:** Statuses
- **Screen:** Screen 07
- **In the product today:** "In engagement" plus four tabs.
- **How on 14 Jan:** The status only.
- **Left for after 14 Jan:** "What is holding it up", with onboarding.

### WKR-12 · A full worker record
*Must · Works · Protect*

**What it must do:** Opening a worker shows a full page. The header has name, role, type, supplier (for a supplier's worker), worker number, one status, clear to work, and home site (for own staff).
- **Who sees it:** Everyone allowed.
- **Depends on:** WKR-01
- **Screen:** Screens 08, 45
- **In the product today:** No record page.

### WKR-13 · Overview first, the rest in tabs
*Must · Works · Protect*

**What it must do:** Tabs are Overview, Shifts, Qualifications, Sites, Clear to work, Documents and History. Shifts lists every shift the person worked or is booked for, with the date, the site and the supplier they came through. A company that uses job postings also gets Assignments, Onboarding, and Time and expenses.
- **Who sees it:** Everyone.
- **Screen:** Screens 08, 45
- **In the product today:** None.
- **How on 14 Jan:** Overview, Shifts, Qualifications, Sites and Clear to work.
- **Left for after 14 Jan:** Documents and History tabs.

### WKR-26 · Qualifications
*Must · Works · Protect*

**What it must do:** The company keeps one list of qualifications. Each worker holds some of them, each with a valid-until date. A supplier keeps its own workers' qualifications current in its Levv; own staff's arrive with the staff file (WKR-25). A qualification past its date counts as not held from that day. Example: Medication training, valid until Jun 30.
- **Who sees it:** Scheduling team, supervisors. A supplier for its own people.
- **Depends on:** WKR-18, CMP-14
- **Screen:** Screens 08, 45
- **In the product today:** Missing
- **CLT's value:** Medication training, CPI, Safe management, Specialised services. CLT to confirm the list.

### WKR-18 · Checks with an expiry date
*Must · Works · Can show*

**What it must do:** Each required check or document shows its status and when it expires, with a reminder beforehand. Example: "Background check valid until Mar 31".
- **Who sees it:** Hiring manager, procurement.
- **Depends on:** WFL-28
- **Screen:** Screens 08, 45
- **In the product today:** None.
- **How on 14 Jan:** The status and the date. No reminder yet.
- **Left for after 14 Jan:** The reminder before a date passes.

### WKR-27 · Sites a worker knows
*Must · Works · Protect*

**What it must do:** For each site: whether the person has been oriented there (yes, with the date, set by the site's supervisor or the scheduling team), how many shifts they have worked there, and when the last one was (counted by Levv from shifts). It shows on the worker's Sites tab and beside the person wherever someone picks who to ask. Example: Kipling House: oriented Mar 3, 12 shifts, last on Jan 9.
- **Who sees it:** Scheduling team, supervisors. A supplier for its own people.
- **Depends on:** SHF-07, WKR-13
- **Screen:** Screens 08, 45
- **In the product today:** Missing

### SHF-05 · Cleared workers at a glance
*Must · Works · Can show*

**What it must do:** The Workers page, filtered to suppliers' workers: person, supplier, role, clear to work, "Cleared until" (the first proof to expire), shifts worked, last shift. Filter by supplier, role, site and "expires soon".
- **Who sees it:** Scheduling lead, Procurement, HR. A supplier sees its own people.
- **Depends on:** WKR-04, WKR-28, SHF-04
- **Screen:** Screen 07
- **In the product today:** Missing

### WKR-31 · Hours, time off and availability for own staff
*Must · Works · Protect*

**What it must do:** For the company's own staff the worker record holds: the shifts already scheduled, the hours so far in the pay period against contracted hours, and approved time off. Whether a person is free for a shift is worked out from these each time; there is no "available" switch to keep up to date. A shift filled through Levv marks the person as not free for those hours and adds the hours to the pay period at once (SHF-39). Where the company has a time system these figures come from it (INT-23). Until that connection exists Levv holds them itself: loaded from a file, and kept up to date by the shifts filled in Levv.
- **Who sees it:** Scheduling team
- **Depends on:** INT-23, WKR-25, SHF-39
- **Screen:** Screen 45
- **In the product today:** Missing
- **How on 14 Jan:** Levv holds them itself: sample schedules and hours are loaded, and every shift filled in Levv updates them.
- **CLT's value:** From Workforce Manager later. The pay period is two weeks. On 14 Jan we say: Levv manages it today, and it can be connected.
- **Left for after 14 Jan:** The real feed from the time system.

### WKR-33 · Worker record for the company's own staff
*Must · Works · Protect*

**What it must do:** The same record as a supplier's worker, with what fits own staff: type, "Works for" the company, home site, contracted hours, hours so far in the pay period with the overtime line, the next shifts, approved time off, qualifications with their dates, and the sites the person knows. No supplier, no rate, no clear-to-work field and no invoices. A program supervisor who opens it sees no hours and no overtime.
- **Who sees it:** Scheduling team, HR. Supervisors, without hours.
- **Depends on:** WKR-12, WKR-24, WKR-31
- **Screen:** Screen 45
- **In the product today:** Not in the demo
- **CLT's value:** Example: Dana Reyes, Float, 72 of 80 hours.

## 2. Agency partners: the supplier list and the supplier record of the main product

### SUPP-02 · Same look as other lists
*Must · Works · Can show*

**What it must do:** Use the shared list design: a table with columns, not cards.
- **Who sees it:** Everyone who gets the page
- **Depends on:** Shared list design
- **Screen:** Screen 09
- **In the product today:** Card rows

### SUPP-03 · Clear status
*Must · Works · Can show*

**What it must do:** One status per supplier: Invited, Active or Inactive. A new supplier starts Inactive. It becomes Invited when Procurement invites its main contact, and Active when that person signs in. Problems are flags, not statuses.
- **Who sees it:** Same
- **Depends on:** Statuses, SUPP-25
- **Screen:** Screen 09
- **In the product today:** Three badges: Active, Low risk, Compliant

### SUPP-04 · Columns that matter
*Must · Works · Can show*

**What it must do:** Supplier name and ID, type, what they supply, active workers, active SOWs, agreement end date, owner, status. Example: "5 lines".
- **Who sees it:** Same
- **Depends on:** SUPP-24
- **Screen:** Screen 09
- **In the product today:** Name, ID, type, category, owner, workers, SOWs
- **CLT's value:** Four agencies.

### SUPP-17 · Header
*Must · Works · Can show*

**What it must do:** Name, supplier ID, type, status, flags and owner, with actions on the right.
- **Who sees it:** Everyone allowed to see the supplier
- **Depends on:** Record pattern
- **Screen:** Screen 10
- **In the product today:** Name, ID and category; no status

### SUPP-22 · Supplier details
*Must · Works · Can show*

**What it must do:** Shown on the Overview: name, vendor reference, type, owner, buying legal entity, business units and the company's own fields. Procurement and admins change them with Edit. Name and vendor reference cannot be changed once the ERP keeps them in step. A supplier is offered to all business units unless some are chosen. No tax ID, bank details or address. No label saying where a value came from.
- **Who sees it:** Same as SUPP-17. Edit: Procurement and admins
- **Depends on:** SUPP-15, CMP-03, CMP-04
- **Screen:** Screen 10
- **In the product today:** Eight read-only fields, all "Not set"; edit form allows changing name and tax ID
- **How on 14 Jan:** Shown on the record. The four agencies are loaded by Levv's team.
- **Left for after 14 Jan:** Edit on the record.

### SUPP-25 · Agreement
*Must · Works · Can show*

**What it must do:** A supplier's rates sit under an agreement: name, valid from and to, currency, the file, and status (Waiting to be published, Published, Ended). A supplier can have several over time; one is in force on any date.
- **Who sees it:** Procurement and admins
- **Depends on:** SUPP-24
- **Screen:** Screen 10
- **In the product today:** Rates tab has agreements with supplier, country, currency, unit, dates, source and status
- **How on 14 Jan:** One agreement per agency, typed in by Levv's team and shown on the record.
- **Left for after 14 Jan:** Uploading the agreement and Levv reading it (SUPP-28). A second person publishes (SUPP-29).

### SUPP-26 · Line
*Must · Works · Can show*

**What it must do:** Each line is a job role, where it applies (a country, a province or state, or one site), a bill rate from and to, and an overtime multiple. A line is what says the supplier supplies that role in that place. A line with no rate is allowed. No pay rate or markup.
- **Who sees it:** Procurement and admins
- **Depends on:** JRL-02, CMP-06, CMP-07
- **Screen:** Screen 10
- **In the product today:** Lines have a typed role, a location or "All Canada", min, max and overtime. Who may supply sits in a separate tab as tiers.
- **CLT's value:** A line is: Support worker, a site or all sites, the hourly rate.

### SUPP-27 · Where a line applies
*Must · Works · Can show*

**What it must do:** Each line says where it applies: a country, a province or state, or one site. For a job posting at a site, Levv uses the line for that site. If there is none, it uses the line for the province or state, then the line for the country. If there is none at all, the supplier is not recommended for that role there. Example: Acme has Software Engineer at All Canada (CA$90 to 105) and at Toronto HQ (CA$95 to 110). Toronto HQ gets 95 to 110. Mississauga and a new Ottawa office get 90 to 105. New York gets nothing.
- **Who sees it:** Procurement and admins set the lines. Hiring managers see the result on a job posting.
- **Depends on:** SUPP-26, CMP-06, CMP-07, JPC
- **Screen:** Screen 10
- **In the product today:** Rates matches by supplier, role, location and date, and already has "All Canada". Supplier Network gives each supplier a tier per job role.
- **How on 14 Jan:** By role and site.

### SUPP-24 · Rates tab
*Must · Works · Can show*

**What it must do:** One row per line from the agreement in force: role, where it applies, agreed rate, overtime, and how many work orders use it. Above the list: the agreement's name, dates, currency and file. An agreement waiting to be published shows at the top; earlier ones are listed below. A line with no rate is flagged. People not allowed to see rates see the roles and places without the amounts. Example: "Software Engineer, All Canada, CA$90.00 to 105.00 an hour, 1.5 times".
- **Who sees it:** Same as SUPP-17. Amounts only for those allowed to see rates.
- **Depends on:** SUPP-25, SUPP-26
- **Screen:** Screen 10
- **In the product today:** Roles & sites is live but empty. Rates are a separate Settings tab, not on the supplier.

### SUPP-42 · The suppliers that serve a site, in order
*Must · Set up by us*

**What it must do:** For each site, the suppliers that serve it are put in an order: first, second, and so on. Levv asks them in that order (SHF-15), so the worker who comes knows the people there. It is set on the supplier's Rates tab, beside each line. A supplier with no line for a site is never asked for it.
- **Who sees it:** Procurement, scheduling lead
- **Depends on:** SUPP-27, CMP-06, SHF-15
- **Screen:** Screen 10
- **In the product today:** Missing
- **How on 14 Jan:** The order is loaded for the sample sites and shows on the record.
- **CLT's value:** Each site has one usual agency, then the other three in an order. CLT to give us the real pattern.
- **Left for after 14 Jan:** Setting the order on screen.

### SUPP-35 · Contacts tab
*Must · Set up by us*

**What it must do:** Lists each contact: name, job title, email, what they may do (job postings, work orders, SOWs, timesheets, invoices), status (Invited, Active, Inactive), who added them and last sign-in. Procurement enters only the main contact, or it comes in the uploaded list, and presses Invite. That person signs in with no company form to fill, adds colleagues and picks what each can do. Procurement sees every contact, can switch any off and can change the main contact.
- **Who sees it:** Procurement and admins. The supplier's main contact, for their own people.
- **Depends on:** PPL-29
- **Screen:** Screen 10
- **In the product today:** One contact; access behind a button
- **How on 14 Jan:** One contact for each agency is loaded and can sign in.
- **Left for after 14 Jan:** The agency adds its own colleagues.

### SUPP-32 · Workers tab is the Workers list, filtered
*Must · Works · Can show*

**What it must do:** Same columns and statuses as the Workers page, one row per person, opens the worker record. No personal email.
- **Who sees it:** Follows worker visibility
- **Depends on:** WKR-04, WKR-17
- **Screen:** Screen 10
- **In the product today:** Card list of 11 work orders with work order statuses and personal emails

### SHF-43 · Screen: the supplier's people
*Must · Works · Protect*

**What it must do:** In the supplier's Levv, My people: one row for each person with role, clear to work, each qualification with its valid-until date, and shifts worked. A person still in onboarding shows how many tasks are done. "Add a person" opens the form in SHF-02. Opening a person shows each proof, who uploaded it and when it was confirmed, and lets the supplier confirm a renewed one (ONB-19). Anything about to expire is at the top.
- **Who sees it:** Supplier contacts
- **Depends on:** SHF-02, WKR-26, WKR-32, ONB-19
- **Screen:** Screen 13. The add form drawn on it is the old one: screen 38 is the new one.
- **In the product today:** Missing
- **CLT's value:** This is where the agency keeps its people's information current, as CLT asked.

## 3. The worker portal

### ONB-03 · The worker's own Levv: the worker portal
*Must · Works · Can show*

**What it must do:** A site for workers, used on a computer, with its own colour and the company's mark. The menu follows who the worker is. A supplier's worker: Home, My shifts, My proofs, My details. The company's own staff: Home, Offers, My shifts, My details. A worker still in onboarding: My onboarding, My details. A worker on an assignment: Home, My onboarding, My assignment, Timesheets. The worker sees only their own records. Never bill rate, budget, cost centre, other workers, or concerns recorded about them.
- **Who sees it:** Worker
- **Depends on:** SOC-01, SPL-14
- **Screen:** Screens 47, 49 to 53
- **In the product today:** Missing
- **How on 14 Jan:** The three menus CLT needs.
- **Left for after 14 Jan:** A phone app.

### WKR-34 · Worker portal: Home
*Must · Works · Protect*

**What it must do:** What needs the worker now comes first: an offer to answer, with Accept and Decline (SHF-45); a proof about to expire; a task to finish. Under it: the next shift, with the site, the address, the times and who to ask for; and, for a supplier's worker, clear to work with the date it runs to.
- **Who sees it:** Workers
- **Depends on:** ONB-03, SHF-45, SHF-23, WKR-28
- **Screen:** Screens 49, 53
- **In the product today:** Not in the demo

### SHF-23 · The worker's shifts
*Must · Works · Can show*

**What it must do:** My shifts, in the worker portal: coming shifts and past ones, each with site, address, time, who to ask for, and notes from the site. The worker can say "I can't make it". For a supplier's worker that goes to the supplier, who offers someone else or gives the shift back. For the company's own staff it goes to the scheduling team.
- **Who sees it:** Workers
- **Depends on:** DAY-01, SHF-24
- **Screen:** Screen 50
- **In the product today:** Missing

### WKR-35 · Worker portal: My proofs
*Must · Works · Protect*

**What it must do:** Each proof the worker holds: what it is, the date it runs to, whether the supplier has confirmed it, and the file. The worker uploads a new file when one is about to expire, and the supplier confirms it (ONB-19). Anything about to expire is at the top.
- **Who sees it:** Supplier's workers
- **Depends on:** ONB-18, ONB-19, WKR-18
- **Screen:** Screen 51
- **In the product today:** Not in the demo

### WKR-36 · Worker portal: My details
*Must · Works · Protect*

**What it must do:** Name, date of birth, email, mobile number, address and emergency contact, with who the worker works for and their worker number. The worker can change the contact fields. A change to the name or the date of birth goes to the supplier to confirm, or to the company for its own staff.
- **Who sees it:** Workers
- **Depends on:** ONB-03, WKR-03
- **Screen:** Screen 52
- **In the product today:** Not in the demo

### SHF-44 · Own staff use the same worker portal
*Must · Works · Protect*

**What it must do:** A float, relief or staff worker signs in to the same worker portal: Home, Offers, My shifts, My details. Offers lists every offer made to them, open and past, with their answer. My shifts shows only shifts arranged through Levv. Their full schedule, time cards and pay stay in the time system. Levv does not copy them for the worker.
- **Who sees it:** The company's own staff
- **Depends on:** SHF-37, SHF-45, ONB-03
- **Screen:** Screen 53
- **In the product today:** Missing
- **How on 14 Jan:** Home with the offer, Offers and My shifts.
- **CLT's value:** Float, relief and staff do not need a second place to live in: Workforce Manager stays their schedule.
