# Workflow Studio: the requirement rows

The three CLT processes are three workflows in the builder that exists today. They are meant to really run on 14 Jan: change a value, test, publish.

From "S01 CLT rows" in `Levv master requirements v6 25 Dec.xlsx`. Do not change these rows here: ask Faraz, he keeps the master.

How to read a row. **Priority**: Must, Should, or Fixed (a move Levv makes by itself). **On 14 Jan**: Works (it really runs, on sample data), Staged (shown, but something behind it is not real yet; the row says what), Set up by us (a value in CLT's tenant, no code). **If time is short**: Protect (must really work) or Can show (may be shown from loaded data).

## 1. CLT's three workflows

### POL-22 · Who is asked, and how: set as one workflow
*Must · Works · Protect*

**What it must do:** For shift cover the company sets, as one workflow in Settings, Workflows (WFL-37): what happens to a request in scheduling hours and outside them; the lists a scheduler sees and their order (for example its float team, then its other staff, then suppliers); when a person is simply assigned and when they are asked; how long one person has to answer, and how long an offer to all stays open; who assigns when several say yes; and how long a supplier has before it is reminded. The hours the team works are on the team (PPL-32). Levv follows the workflow and shows every move on the shift. There is no separate page of shift rules.
- **Who sees it:** Administrators, scheduling lead
- **Depends on:** WFL-36, WFL-37, WFL-38, WFL-42, PPL-32, WKR-24, SUPP-42
- **Screen:** Screen 21
- **In the product today:** Missing
- **How on 14 Jan:** CLT's values sit in the workflow. Changing one there, and publishing, changes what happens.
- **CLT's value:** Float, then other staff, then agencies. Assign: more than 14 days away. Ask: 14 days or less, 30 minutes. Offer to all: 60 minutes, the scheduler assigns. Agency reminded after 15 minutes. Closed: straight to the site's usual agency.

### WFL-37 · The workflow "Fill a vacant shift"
*Must · Works · Protect*

**What it must do:** A workflow runs on the event Shift request submitted (LIFE-59). It is drawn between a fixed start and fixed ends (WFL-07): "Filled", which raises Shift filled (LIFE-60), and "Not filled". In order: Shift requested. Is the owner team open (WFL-38)? If not: straight to the site's usual supplier. If so: Shift match lists who can take it and Nova marks the best (WFL-44). The team picks (WFL-42): one worker, all who fit, or a supplier. The Offer (WFL-36). For a supplier's person, the clear-to-work check (WFL-44). Tell everyone (WFL-22). End. A decline or no answer goes back to "the team picks". A new company that uses Shift cover starts with this workflow Live (WFL-02).
- **Who sees it:** Admins
- **Depends on:** WFL-02, WFL-03, WFL-07, WFL-36, WFL-38, WFL-42, WFL-44, LIFE-59, LIFE-60, LIFE-67
- **Screen:** Screen 21
- **In the product today:** Missing
- **How on 14 Jan:** Built in the builder from its blocks, and it is what runs. Change a value, test, publish, and the next request follows it.
- **CLT's value:** One workflow, for all sites.
- **Left for after 14 Jan:** Different workflows for different sites.

### WFL-40 · The workflow "Clear an agency worker to work"
*Must · Works · Protect*

**What it must do:** A workflow runs on the event Worker added by a supplier (LIFE-69). In order: Worker added. The digital worker "Duplicate & ghost worker" looks for the same person under every supplier; a blocked person ends here. Invite the worker (WFL-22). Onboarding tasks for the worker (WFL-17). Approval by the supplier that added the person (WFL-43). The clear-to-work check (WFL-44). Approval by the company's team, the final yes, which the company can switch off (ONB-20). Tell the worker and the supplier. Send to the HR system (WFL-31). End: Cleared. Sent back at either approval returns to the step before, with the reason (WFL-13).
- **Who sees it:** Admins
- **Depends on:** LIFE-69, WFL-13, WFL-17, WFL-22, WFL-31, WFL-43, WFL-44, ONB-20
- **Screen:** Screen 54
- **In the product today:** Not in the demo
- **How on 14 Jan:** Built in the builder from its blocks, and it is what runs. "Send to the HR system" is Staged (INT-25).
- **CLT's value:** The final yes is switched on.

### WFL-41 · The workflow "Agency invoice"
*Must · Works · Protect*

**What it must do:** A workflow runs when a supplier sends an invoice (LIFE-52). In order: Invoice sent. The digital worker "Invoice match" checks each line against the approved hours and the agreed rate. Lines left as listed are approved at once. Each changed or added line gets its own Approval, by the supervisor of the site on that line (WFL-43), with reminders (WFL-14). A line sent back becomes a task for the supplier (WFL-18) and is checked again. When every line is settled: File for Accounting (WFL-31), Tell Accounting and the supplier (WFL-22). End: Approved.
- **Who sees it:** Admins
- **Depends on:** LIFE-52, INV-41, INV-47, WFL-14, WFL-18, WFL-22, WFL-31, WFL-43
- **Screen:** Screen 55
- **In the product today:** Not in the demo
- **How on 14 Jan:** Built in the builder from its blocks, and it is what runs. The file for Accounting is Staged (INV-44).
- **CLT's value:** Lines left as listed need nobody. That is a setting (INV-47).

### WFL-39 · The list of workflows follows the parts a company uses
*Must · Works · Protect*

**What it must do:** In Workflows, the list a person picks a workflow from (the Flows button and the drop-down beside the workflow's name) shows only workflows for the parts the company uses (CMP-17). A company that uses Shift cover starts with its shift workflow already Live (WFL-37). Example: CLT sees three: Fill a vacant shift; Clear an agency worker to work; Agency invoice.
- **Who sees it:** Admins
- **Depends on:** WFL-01, CMP-17, WFL-37, WFL-40, WFL-41
- **Screen:** Screens 21, 54, 55
- **In the product today:** Missing
- **How on 14 Jan:** The three workflows are in the list, and each opens in the builder.
- **CLT's value:** Fill a vacant shift; Clear an agency worker to work; Agency invoice.

## 2. The builder itself

### WFL-01 · Workflows list
*Must · Works · Can show*

**What it must do:** Settings > Workflows has three tabs: Workflows, Requirements, Running. The first is one list of every workflow, grouped by record and laid out in the order of that record's life, status by status. Each wait shows the workflow that covers it, or "Levv does this by itself". Each line: name, runs when, applies to, status (Draft, Live, Live with unpublished changes, Off), version, last published by and when, how many records are in it now.
- **Who sees it:** Admins change. Auditors read.
- **Depends on:** Record Life, PPL-30
- **In the product today:** No list: you pick from a dropdown inside the builder (26 in it). Approval Chains and Workers are separate tabs.
- **How on 14 Jan:** As it is today: the workflow is picked from the drop-down in the builder.
- **Left for after 14 Jan:** The list page with three tabs.

### WFL-03 · Which workflow runs
*Must · Works · Can show*

**What it must do:** For one record and one event, exactly one workflow runs: the one whose "applies to" fits most closely. One with nothing in "applies to" is the fallback. Levv refuses to publish two with the same event and the same "applies to", and refuses to switch off the last fallback. Example: a Toronto HQ timesheet workflow beats the general one.
- **Who sees it:** Admins
- **Depends on:** WFL-04; same idea as SUPP-27
- **In the product today:** Three workflows start on "Work order submitted". Nothing says which wins.
- **How on 14 Jan:** One workflow for each of CLT's three events, so there is nothing to choose between.
- **Left for after 14 Jan:** Picking between several workflows for one event.

### WFL-04 · Workflow settings
*Must · Works · Can show*

**What it must do:** Name; runs when (one event); applies to (any of business unit, cost centre, legal entity, country, site, worker type, job role group); owner (a team, told when a record gets stuck). Several picks in one box mean any of them; boxes combine with "and".
- **Who sees it:** Admins
- **Depends on:** CMP-03 to 06, JRL-02, PPL-14
- **In the product today:** Has these, plus "starts from another system", an effective date and "who hears about a final rejection"
- **How on 14 Jan:** Name, runs when, owner. "Applies to" is left empty: one workflow for all sites.

### WFL-05 · Events a workflow can start from
*Must · Works · Protect*

**What it must do:** "Runs when" offers the events on the Record life tab. Events are of two kinds. A waiting event holds the record in its status until the workflow ends (Job posting submitted holds it In approval). Any other event does not hold the record: Levv has already moved it on, and a workflow there can only tell people or give tasks. A record is in at most one waiting workflow at a time. If a second waiting event arrives (the job posting is changed while In approval), the running workflow stops and the new one starts from step 1. A workflow has no step that changes a status.
- **Who sees it:** Admins
- **Depends on:** Record Life, Statuses
- **Screen:** Screens 21, 54, 55
- **In the product today:** 42 events, named differently in places (created, rejected, assignment)
- **How on 14 Jan:** Three events are used: Shift request submitted; Worker added by a supplier; and the supplier's invoice. The first two are new.

### WFL-06 · Builder and steps
*Must · Works · Protect*

**What it must do:** An admin builds a workflow as a drawing, left to right, by adding steps: If, Approve, Collect and verify, Task, Notify, Wait (a set time, or N days before or after a date on the record), At the same time (branches that all must finish), End.
- **Who sees it:** Admins
- **Screen:** Screens 21, 54, 55
- **In the product today:** Has all of these, plus the steps in WFL-34
- **How on 14 Jan:** The steps CLT's three workflows use: If, Approve, Collect and verify, Task, Notify, System, End, and the new ones (WFL-36, WFL-42, WFL-44).

### WFL-07 · Fixed start and ends, and the hand-off to what comes next
*Must · Works · Can show*

**What it must do:** Every workflow is drawn between ends nobody can edit or delete. The start names the event and the status the record sits in ("Job posting submitted. Status: In approval"). Each end names the result, the status Levv moves the record to, and the event that move raises ("All approved: With suppliers. Raises Job posting approved; Levv sends it to the chosen suppliers" and "Sent back: Draft. Raises Job posting sent back"). The hand-off always goes through Levv, never from one workflow straight into another: the workflow ends, Levv saves the move, the next event is raised once, and any workflow set up for that event starts. If the next workflow cannot start, the record keeps its new status and is marked Stuck. A strip across the top shows the record's statuses, with this workflow's part marked and the workflows before and after it.
- **Who sees it:** Admins
- **Depends on:** Record Life
- **In the product today:** Start shows only the event. End says "Completed". Steps such as "Send to suppliers" and "Close the work order" can be deleted. One sample says the next workflow "starts by itself".
- **How on 14 Jan:** Fixed start and ends on the three workflows.

### WFL-08 · Conditions
*Must · Works · Protect*

**What it must do:** Built by picking a field, a comparison (is, is not, over, under, is empty) and a value; lines join with "all" or "any". Fields: anything on the record, your company fields, and whether one of Levv's checks raised a flag (rate above the agreed range, supplier has no rate for this role and site, known person, agreement does not cover the dates, SOW has an AI agent, SOW looks like staffing, hours over the work order, a named policy rule). If a needed field is empty, the record stops and the owner team gets a task.
- **Who sees it:** Admins
- **Depends on:** JPC-11, JPC-15, SOWC-18, CUS-07
- **In the product today:** If step works this way. "Only needed when" is typed to Nova in words.
- **How on 14 Jan:** One condition is used: the owner team is open or closed (WFL-38).

### WFL-24 · Checks before publishing
*Must · Works · Can show*

**What it must do:** Publish is refused, with the reason in plain words, if: a path has no end; an approval workflow has no approver who is always asked; an Approve step sits in a workflow whose event is not marked "Yes: approval" on the Record life tab; a step names a team with no active members; a condition is unfinished; or it breaks WFL-03.
- **Who sees it:** Admins
- **Depends on:** WFL-03, WFL-05, Record Life
- **In the product today:** A Publish button and a problem count
- **How on 14 Jan:** The Publish button and its problem count, as today.

### WFL-26 · Versions
*Must · Works · Can show*

**What it must do:** Each publish is a new version, kept with who changed it, who published it and when, and shown in the Change log. A record already in a workflow finishes on the version it started with. An earlier version can be published again.
- **Who sees it:** Admins, auditors
- **Depends on:** PPL-24, SOC-02
- **In the product today:** Shows "Live v1" and "unpublished changes"
- **How on 14 Jan:** "Live v1" and "unpublished changes", as today. A shift already on its way finishes on the version it started with.

### WFL-27 · Test before publishing
*Must · Works · Can show*

**What it must do:** An admin picks a real record, or types values, and Levv shows the route it would take: which path, who would be asked and why. Nothing is sent; the record is not touched.
- **Who sees it:** Admins
- **Depends on:** WFL-12
- **In the product today:** A Test button exists; not pressed
- **How on 14 Jan:** Test on one sample shift: it shows the path and who would be asked. Nothing is sent.

### WFL-29 · Running (third tab)
*Must · Works · Can show*

**What it must do:** Every record in a workflow now: record, workflow and version, current step, who has it, how long, Overdue or Stuck. Stuck ones first. Each line also shows the chain it belongs to: what it came from and what it started (job posting, then work order, then worker), so one request can be followed from end to end. An admin can open the record, remind, or step in with a reason, never on their own item.
- **Who sees it:** Admins act. Auditors read.
- **Depends on:** PPL-31, INB-11
- **In the product today:** "Running workflows" is in the main menu and shows none
- **How on 14 Jan:** "Running workflows" lists the shifts, workers and invoices that are in a workflow now.

## 3. The blocks the three workflows are made of

### WFL-09 · Approve step: who approves
*Must · Works · Protect*

**What it must do:** One approver per step: someone linked to the record (the requester's manager, the hiring manager, the hiring manager's manager, the SOW owner) or a team. The team's own setting says whether any one member or every member must approve.
- **Who sees it:** Admins set up. Approvers act in Inbox and on the record.
- **Depends on:** PPL-01 to 06, PPL-14, PPL-15
- **Screen:** Screen 54
- **In the product today:** 17 roles, an approval group or a named person; several roles in one step
- **How on 14 Jan:** A team as approver: the Scheduling team gives the final yes.

### WFL-43 · Approve step: an approver outside the company, or read from the record
*Must · Works · Protect*

**What it must do:** Two more ways to name the approver in an Approve step (WFL-09). One: a contact at the supplier the record belongs to. Example: the agency that added the worker confirms her documents. Two: a person read from a line of the record, with one approval for each line. Example: each changed invoice line goes to the supervisor of the site on that line, and the lines do not wait for each other.
- **Who sees it:** Admins
- **Depends on:** WFL-09, PPL-11, PPL-29, INV-47
- **Screen:** Screens 54, 55
- **In the product today:** Not in the demo
- **How on 14 Jan:** Used in the clearance workflow and in the invoice workflow.

### WFL-13 · Send back, with a reason, and counted
*Must · Works · Can show*

**What it must do:** An approver has two choices: Approve or Send back. There is no Reject and no Rejected status. Send back needs a reason picked from a short list plus a comment, and returns the record to its owner with the Sent back flag. Every send back is saved for good: record, step, who, to whom, reason, comment, time. From that Levv can count send backs by supplier, requester, approver, record type and period. A request cancelled after a send back is counted as a final no.
- **Who sees it:** Approvers decide. Owner, admins and auditors see the count on the record.
- **Depends on:** APR-09, Statuses
- **In the product today:** Approve and Reject; "if rejected" can go back to the requester, back one step or end the flow
- **How on 14 Jan:** Send back, with a reason, in the clearance workflow and the invoice workflow.

### WFL-14 · Reminders, Overdue and Stuck
*Must · Works · Can show*

**What it must do:** Approve, Task and Collect and verify steps each have "remind after N working days" (starts at 2) and "tell their manager after N working days" (starts at 4). A step past its reminder wait or due date is Overdue. A step with nobody valid, or past the second wait, is Stuck. The manager is told what is waiting, how long, and what it holds up; they cannot act in the person's place. Reminders stop when someone acts and show in History. A requester can also remind once a day.
- **Who sees it:** Admins set up. The late person, their manager, the requester.
- **Depends on:** APR-05, SOWP-02, SOWP-12, INB-4, MRQ-5, CMP-08
- **In the product today:** Remind after 24 hours, escalate to their manager after 48
- **How on 14 Jan:** One reminder after a set time, for an invoice line and for an agency that has not answered.
- **Left for after 14 Jan:** Telling the person's manager. Overdue and Stuck.

### WFL-17 · Collect and verify step
*Must · Works · Protect*

**What it must do:** Picks one or more requirements from the Requirements tab. Who provides it, what is accepted and how it is checked come from the requirement; the step adds the due date and reminders. If the check fails, a team named on the step decides: carry on or stop.
- **Who sees it:** Admins set up
- **Depends on:** WFL-28
- **Screen:** Screen 54
- **In the product today:** The new builder types the requirement into each step
- **How on 14 Jan:** Used for the worker's onboarding tasks (ONB-17).

### WFL-28 · Requirements (second tab)
*Must · Set up by us*

**What it must do:** A list of things a person must provide or do, defined once and reused. Each holds: name; who provides it; what is accepted (for example passport, driving licence or national ID, any one); the proof needed; how it is checked (a team signs off, an outside checking service, or no check); who it applies to; whether it expires; and its undo step (what, done by Levv or a team, on the end date or on the final invoice). Inactive, never deleted once used.
- **Who sees it:** Admins
- **Depends on:** PPL-14, ONB-09
- **In the product today:** Workers > Requirement Library has this (5 samples), plus a Nova pre-check
- **How on 14 Jan:** CLT's requirements are loaded: police check with the vulnerable sector, medication training, CPI, safe management, the confidentiality agreement.
- **CLT's value:** The list is our guess. The real one must come from CLT.
- **Left for after 14 Jan:** The Requirements tab under Workflows. Today it is under Workers, Requirement Library.

### WFL-18 · Task step
*Must · Works · Protect*

**What it must do:** A to-do for a team, a supplier contact or someone linked to the record: what to do, due date, reminders, and the proof needed to mark it done (nothing, a note, or a file). It lands in their Inbox. The owner can also say "I cannot do it by the date" with a reason, and the hiring manager is told. A task can be marked "gives the worker something" (equipment, access, a badge) with its undo step: what, who, when.
- **Who sees it:** Admins set up. The owner in Inbox.
- **Depends on:** ONB-07, ONB-09, ONB-10, ONB-12, ONB-14, INB-1
- **Screen:** Screen 55
- **In the product today:** Has the task, the reminders and "gives the worker something"
- **How on 14 Jan:** Used when an invoice line is sent back to the agency.

### WFL-22 · Notify step
*Must · Works · Protect*

**What it must do:** Tells extra people (a team or someone linked to the record), in Levv and by email. Nothing for them to do. Wording is fixed per event.
- **Who sees it:** Admins set up
- **Depends on:** WFL-21
- **Screen:** Screens 21, 54, 55
- **In the product today:** Has it: who, and email
- **How on 14 Jan:** Used for every "Tell" block: the worker, the scheduling team, the requester, the agency, Accounting.

### WFL-31 · System step
*Should · Staged*

**What it must do:** Creates, updates or checks something in a connected system (for example raise the IT ticket) and waits for the answer.
- **Who sees it:** Admins
- **Depends on:** INT-01 to 06
- **Screen:** Screens 54, 55
- **In the product today:** Has it, with sample connections
- **How on 14 Jan:** The two blocks show in the workflows: Send to the HR system, and File for Accounting. Nothing is sent.
- **Left for after 14 Jan:** The real hand-over (INT-25, INV-44).

### WFL-36 · Offer: a new kind of step
*Must · Works · Protect*

**What it must do:** A step that offers a piece of work and waits for someone to take it. It holds: who is offered it (one named worker, all the workers who fit, or a supplier); for one worker, the number of days before the start above which the person is assigned without being asked; the time to answer; who gets it (the one person asked, the person the owner team assigns from those who said yes, or the first person a supplier offers who passes every check); when a supplier is reminded; and where the workflow goes on a decline or no answer. Only people who can take the work are offered it (SHF-36). Example: "One worker. Assigned above 14 days, asked below. 30 minutes. On decline or no answer: back to the team." Later the same step can send a job posting to a first group of suppliers and then to a second.
- **Who sees it:** Admins
- **Depends on:** WFL-06, SHF-36, SHF-37, SHF-38, SHF-15, SHF-50
- **Screen:** Screen 21
- **In the product today:** Missing
- **How on 14 Jan:** Used three times in "Fill a vacant shift". Its values can be changed in the builder.
- **CLT's value:** Offer to one worker: 30 minutes. Offer to all who fit: 60 minutes. Send to an agency: reminder at 15 minutes.
- **Left for after 14 Jan:** Asking suppliers one after another by itself.

### WFL-42 · A step where a person chooses the path
*Must · Works · Protect*

**What it must do:** A step that stops and gives a named team the choices the admin set, each with its own way out. The team makes the choice on the record itself, not in the builder. Whoever on the team acts first decides, and the choice is recorded with their name. Example: on a shift, "Scheduling team picks": one worker; all who fit; an agency.
- **Who sees it:** Admins set it. The team chooses on the record.
- **Depends on:** WFL-06, PPL-14, SHF-35
- **Screen:** Screens 21, 04
- **In the product today:** Not in the demo
- **How on 14 Jan:** Used once, in "Fill a vacant shift".

### WFL-44 · Two more digital workers: Shift match and Clear-to-work check
*Must · Works · Protect*

**What it must do:** Two checks Levv runs by itself as steps in a workflow, beside the ones in the rail today. Shift match: for a shift, lists who can take it by the fixed rules (SHF-36) and lets Nova mark the best (NOVA-17). It has one way out. Clear-to-work check: for a new worker, or a worker a supplier offers for a shift, checks tasks done, proofs held and in date, not booked at that time, not blocked (SHF-04, SHF-21). It has two ways out: Passed and Not passed. Each shows on the record what it checked and what it found.
- **Who sees it:** Admins place them. Everyone sees the result on the record.
- **Depends on:** SHF-36, SHF-04, SHF-21, NOVA-17, WFL-06
- **Screen:** Screens 21, 54
- **In the product today:** Not in the demo
- **How on 14 Jan:** Both run. They show in the rail with the six that are there today.

### WFL-38 · What an If step can read on a shift
*Must · Works · Protect*

**What it must do:** Added to the fields a condition can use (WFL-08): the owner team is closed, from the team's working hours (PPL-32); the hours until the shift starts; the days until the shift starts; the site and its kind of program; a qualification the shift needs. Example: "If the Scheduling team is closed, go straight to the suppliers step."
- **Who sees it:** Admins
- **Depends on:** WFL-08, PPL-32, SHF-41, CMP-14
- **Screen:** Screen 21
- **In the product today:** Missing
- **How on 14 Jan:** One condition is used and really runs: the Scheduling team is closed (SHF-41). It can be changed in the builder.
- **Left for after 14 Jan:** The other fields a condition can read on a shift.

### PPL-32 · A team's working hours
*Must · Set up by us*

**What it must do:** On a team: the days and hours it works, and its time zone. Levv uses them wherever a workflow or a rule asks whether the team is open. Example: the Scheduling team works Monday to Friday 7:00 to 22:00 and at weekends 9:00 to 22:00; a request sent at 2:10 am goes straight to the suppliers (SHF-41).
- **Who sees it:** Admins
- **Depends on:** PPL-14, SHF-41, WFL-38
- **Screen:** Screen 21
- **In the product today:** Missing
- **How on 14 Jan:** The Scheduling team's hours are loaded and really drive the night path.
- **CLT's value:** Closed about 10 pm to 7 am, to 9 am at weekends. Exact hours to confirm with CLT.
- **Left for after 14 Jan:** The Teams screen.

## 4. Limits, and what Nova may do

### POL-23 · Screen: Compliance policies, with the shift limits
*Must · Works · Can show*

**What it must do:** Settings, Compliance policies. The limits in POL-21 show in a group named Shift cover, each with its number, what it does (POL-03), where it applies and how many open records it flags today. The other groups follow the parts the company uses (CMP-17): for CLT, Clear to work and Agency invoices, then Nova's limits (POL-17). An admin changes a number and saves. The change applies from then on, and History keeps who changed what.
- **Who sees it:** Administrators
- **Depends on:** POL-21, POL-03, CMP-17
- **Screen:** Screen 22
- **In the product today:** Missing
- **How on 14 Jan:** The page shows CLT's numbers. An admin changes one and saves.

### POL-21 · Rules for shifts
*Must · Set up by us*

**What it must do:** The kinds of rule Levv ships for shifts: rest between shifts; most hours in a day and in a week; how long before the start a shift goes At risk; the minutes of difference that raise a flag; the unpaid break; when a request needs approval. The company sets the numbers.
- **Who sees it:** Administrators
- **Depends on:** POL-01 to 03, SHF-14, SHF-21, SHF-29
- **Screen:** Screen 22
- **In the product today:** Missing
- **How on 14 Jan:** Two numbers are used: when a shift goes At risk, and the minutes of difference that raise a flag.
- **CLT's value:** At risk: still Open 4 hours before the start. To confirm with CLT.
- **Left for after 14 Jan:** Rest between shifts and the most hours in a day and a week.
