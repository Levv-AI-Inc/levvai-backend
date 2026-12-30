# CLT, step by step

Each process in order: who acts, what they see and do, what Levv does behind, and the data. Build from this together with the rows and the screens.

The sample story: Thu Jan 14, 2027. Shift SH-2027-00412, Kipling House, 14:00 to 22:00, needs medication training.

## Key Users

### K1 · Sign in
- **Who acts:** Anyone
- **What they see and do:** Signs in. Sees the menu for her role, and only the sites on her user record.
- **What Levv does behind:** Reads the role and the sites from the user record. Every page and every list is cut to them on the server.
- **The data:** Reads: user record (role, primary site, additional sites).
- **Screens:** 01
- **Rows:** PPL-27, PPL-08, PPL-11, PNL-7, SOC-01

### K2 · A user record is set up
- **Who acts:** Administrator
- **What they see and do:** Settings, Users: name, email, role, primary site, additional sites.
- **What Levv does behind:** Saves it. From then on the person's requests start with the primary site filled in.
- **The data:** Writes: user record.
- **Rows:** PPL-01, PPL-03, PPL-11

### K3 · A site record is set up
- **Who acts:** Administrator
- **What they see and do:** Settings, Company: the site, its cost centre, the kind of program, what a worker needs there, its usual agency.
- **What Levv does behind:** Saves it. The site shows its supervisors by reading the user records.
- **The data:** Writes: site record. Reads: user records, agency agreements.
- **Rows:** CMP-05, CMP-06, CMP-14, SUPP-42

## Request Process

### R1 · The supervisor asks for a shift
- **Who acts:** Program supervisor
- **What they see and do:** Home, Request a shift. The site is filled in. She picks role, date, start, end, how many and the reason. The needs are filled in. Send.
- **What Levv does behind:** Fills the site from her user record, and the cost centre and the needs from the site record. Makes one shift for each person asked for, with a number.
- **The data:** Reads: user record, site record. Writes: shift (site, role, date, times, needs, reason, note, who asked, cost centre).
- **Screens:** 01
- **Rows:** HOME-12, SHF-10, SHF-34, SHF-17

### R2 · She sees it was sent
- **Who acts:** Program supervisor
- **What they see and do:** Lands on the shift: sent at, the status, who has it now.
- **What Levv does behind:** Starts the workflow "Fill a vacant shift". Looks at the scheduling team's hours: open, or closed (R16).
- **The data:** Reads: the team's hours. Writes: the shift's place in the workflow.
- **Screens:** 02
- **Rows:** SHF-17, SHF-42, LIFE-59, WFL-37

### R3 · The scheduling team is told
- **Who acts:** Scheduling team
- **What they see and do:** A notification. The shift is on the Scheduling page, marked New. No worker and no agency has been told.
- **What Levv does behind:** Sends the notification to every member of the team. Adds the shift to the page and to its counts.
- **The data:** Writes: notification. Reads: shift.
- **Screens:** 03
- **Rows:** SHF-47, SHF-06, SHF-18, HOME-06

### R4 · The scheduler opens the shift
- **Who acts:** Scheduling team
- **What they see and do:** The shift record: the shift, who asked, and "Who can take it" in three lists, with Nova's pick and its reason.
- **What Levv does behind:** Runs Shift match. For each worker: the right type, free at that time, holds what the shift needs on that day, hours after this shift against contracted hours and the overtime line. For each agency: how many cleared people fit. Orders each list. Nova writes the reason.
- **The data:** Reads: worker records (type, qualifications and dates, booked shifts, hours in the pay period, time off, clear to work, sites known), agency agreements, the site's usual agency.
- **Screens:** 04
- **Rows:** SHF-46, SHF-36, NOVA-17, WFL-44

### R5 · She asks one worker, or assigns
- **Who acts:** Scheduling team
- **What they see and do:** Presses the button beside Dana. It reads Ask, because the shift is 14 days away or less. More than 14 days away it reads Assign.
- **What Levv does behind:** Ask: makes an offer to Dana with 30 minutes to answer, tells her, starts the clock. Assign: books her at once (R7).
- **The data:** Writes: offer (shift, worker, sent at, answer by). Reads: the workflow's values (14 days, 30 minutes).
- **Screens:** 05
- **Rows:** SHF-35, SHF-13, SHF-37, WFL-42, WFL-36

### R6 · The worker answers
- **Who acts:** Worker (CLT staff)
- **What they see and do:** Worker portal, Home: the offer, with Accept and Decline.
- **What Levv does behind:** Records the answer and the time.
- **The data:** Writes: the offer's answer.
- **Screens:** 06, 24
- **Rows:** SHF-45, SHF-44, WKR-34

### R7 · Accepted: the shift is filled
- **Who acts:** Levv
- **What they see and do:** Nobody has to do anything.
- **What Levv does behind:** Sets the shift Filled with Dana. Marks her as not free for those hours and adds 8 hours to her pay period. Tells Dana, the scheduling team and the requester, once each. Sends the filled shift to the time system (Staged).
- **The data:** Writes: shift (worker, filled at, how), the worker's booked shifts and hours, notifications, activity.
- **Screens:** 24, 25, 26
- **Rows:** SHF-39, SHF-49, WKR-31, LIFE-60, INT-23

### R8 · Declined, or no answer
- **Who acts:** Levv, then the scheduling team
- **What they see and do:** The scheduler is told. The shift shows "Back with you". Dana is at the bottom of the list with the time.
- **What Levv does behind:** Closes the offer. Puts the shift back with the team. Does not ask the next person by itself.
- **The data:** Writes: offer (declined, or timed out), notification.
- **Screens:** 27, 28
- **Rows:** SHF-48, LIFE-67

### R9 · Offer to all
- **Who acts:** Scheduling team
- **What they see and do:** Presses "Offer to all 10". Watches the answers come in, each with the person's hours after this shift.
- **What Levv does behind:** Makes one offer for each person who fits, with 60 minutes. Tells the scheduler at the first yes. A yes does not book anyone.
- **The data:** Writes: offers, answers.
- **Screens:** 29, 30
- **Rows:** SHF-38, WFL-36

### R10 · She assigns one who said yes
- **Who acts:** Scheduling team
- **What they see and do:** Presses Assign beside one of them.
- **What Levv does behind:** As R7. Tells the others the shift is gone.
- **The data:** As R7.
- **Screens:** 29
- **Rows:** SHF-38, LIFE-60

### R11 · Send to an agency
- **Who acts:** Scheduling team
- **What they see and do:** Picks an agency in the third list: the site's usual agency is first, and Nova marks the best. Send.
- **What Levv does behind:** Sends the shift to that agency and tells its contacts. Starts the 15 minute clock for the reminder.
- **The data:** Writes: the request to the agency (shift, agency, sent at). Reads: agreements, the site's agency order.
- **Screens:** 31
- **Rows:** SHF-15, SHF-19, SHF-50

### R12 · The agency sees the shift
- **Who acts:** Agency contact
- **What they see and do:** In its own Levv: the open shift, with role, site, address, times and the agreed rate.
- **What Levv does behind:** Shows only what an agency may see: no cost centre and no note from the requester.
- **The data:** Reads: shift, the rate in the agreement.
- **Screens:** 32, 11
- **Rows:** SHF-19, SHF-25, SPL-02

### R13 · The agency names a person
- **Who acts:** Agency contact
- **What they see and do:** Picks one of its people from those who can take it. Offer.
- **What Levv does behind:** Runs the four checks: cleared on the day, holds what the shift needs, not booked at that time, not blocked through another agency.
- **The data:** Reads: worker record, proofs, bookings through every agency, concerns.
- **Screens:** 33, 12
- **Rows:** SHF-20, SHF-21, SHF-26, WFL-44

### R14 · The checks pass: filled
- **Who acts:** Levv
- **What they see and do:** Nobody at CLT has to confirm.
- **What Levv does behind:** Sets the shift Filled with the worker, the agency and the rate from the agreement, and works out the cost. Tells the worker, the scheduler and the requester. If a check fails it says which, and the agency names another person.
- **The data:** Writes: shift (worker, agency, rate, cost), notifications, activity.
- **Screens:** 34, 35, 36, 37
- **Rows:** SHF-22, SHF-49, LIFE-60

### R15 · The agency does not answer
- **Who acts:** Levv
- **What they see and do:** The scheduler sees the reminder on the shift.
- **What Levv does behind:** After 15 minutes reminds the agency and tells the scheduler. The shift stays with that agency until she sends it elsewhere.
- **The data:** Writes: reminder, notification.
- **Screens:** 03
- **Rows:** SHF-50

### R16 · At night
- **Who acts:** Program supervisor
- **What they see and do:** Sends the request as usual. Under the button: "Scheduling is closed. Goes straight to Northline Staffing."
- **What Levv does behind:** Reads the team's hours: closed. Sends the shift to the site's usual agency, then R12 to R14. In the morning the Scheduling page shows what came in and what happened.
- **The data:** Reads: the team's hours, the site's usual agency.
- **Screens:** 01, 03
- **Rows:** SHF-41, PPL-32, WFL-38

### R17 · Talk to Nova
- **Who acts:** Scheduling team, supervisors
- **What they see and do:** Asks in plain words about a worker or a shift.
- **What Levv does behind:** Answers from the records, within what the person may see, with where the answer came from.
- **The data:** Reads: workers, shifts.
- **Screens:** 20
- **Rows:** NOVA-18, HOME-01

## Onboarding

### O1 · The agency adds a worker
- **Who acts:** Agency contact
- **What they see and do:** My people, Add a person: name, date of birth, email, mobile number, role, its own ID. No documents. "Add and invite".
- **What Levv does behind:** Looks for the same person under all four agencies, by name, date of birth and mobile number. Blocked: stops, and no invite is sent (O8). Otherwise makes the worker record: status Onboarding, type Agency worker, works for that agency. Starts the workflow.
- **The data:** Reads: every worker record, concerns. Writes: worker record.
- **Screens:** 38
- **Rows:** SHF-02, WKR-30, LIFE-69, WFL-40

### O2 · The worker is invited
- **Who acts:** Worker
- **What they see and do:** An email with a one-time link. She confirms her date of birth and makes her sign-in.
- **What Levv does behind:** Sends the invite. Checks the date of birth. Makes her user, with the role Worker.
- **The data:** Writes: invite, user.
- **Screens:** 46
- **Rows:** ONB-02, ONB-16

### O3 · She does her tasks
- **Who acts:** Worker
- **What they see and do:** Worker portal, My onboarding: four tasks. She uploads files, types the dates and accepts the agreement. Send.
- **What Levv does behind:** Builds the list from what the role needs. Keeps each file with who uploaded it and when. Tells the agency when she sends.
- **The data:** Writes: tasks, proofs (file, valid until, uploaded by, uploaded at), agreement accepted at.
- **Screens:** 47
- **Rows:** ONB-17, ONB-18, WFL-17

### O4 · The agency confirms
- **Who acts:** Agency contact
- **What they see and do:** Opens each thing she sent, ticks it, and presses "Confirm and send to CLT". Or sends one task back with a reason.
- **What Levv does behind:** Records who confirmed and when. On a send-back opens that one task again for the worker.
- **The data:** Writes: the confirmation on each proof.
- **Screens:** 39
- **Rows:** ONB-19, WFL-43, WFL-13

### O5 · Levv checks
- **Who acts:** Levv
- **What they see and do:** Nobody has to do anything.
- **What Levv does behind:** The clear-to-work check: every task done, confirmed by the agency, every needed proof held and in date, not blocked.
- **The data:** Reads: tasks, proofs, concerns.
- **Screens:** 40
- **Rows:** SHF-04, WFL-44

### O6 · CLT gives the final yes
- **Who acts:** Scheduling team, one person
- **What they see and do:** Sees who she is, the agency, and each check with its result and date. Not the documents. "Clear to work".
- **What Levv does behind:** Sets Cleared, with the date and "cleared until". This step can be switched off for a company.
- **The data:** Writes: clear to work, cleared until, who and when.
- **Screens:** 40
- **Rows:** ONB-20, WKR-28

### O7 · Everyone is told
- **Who acts:** Worker, agency
- **What they see and do:** Her Home says "You are cleared to work", and her menu changes to the normal one.
- **What Levv does behind:** Tells the worker and the agency. Sends her to the HR system (Staged). The agency can offer her for shifts from now.
- **The data:** Writes: notifications, "sent to the HR system" with a reference.
- **Screens:** 48
- **Rows:** ONB-21, INT-25, ONB-03

### O8 · A blocked worker is stopped
- **Who acts:** Agency contact
- **What they see and do:** Sees only "This person is not cleared to work here".
- **What Levv does behind:** Finds the same person, Not cleared, under another agency. Sends nothing. Never says why.
- **The data:** Reads: worker records, concerns.
- **Screens:** 41
- **Rows:** WKR-30, WKR-29, LIFE-68

## Invoicing

### I1 · The hours arrive
- **Who acts:** Levv
- **What they see and do:** Supervisors approve time cards in Workforce Manager, as today. Nobody confirms hours a second time in Levv.
- **What Levv does behind:** Takes in the approved hours for each worked shift and matches them to the shift by person, site and time. For 14 Jan a sample is loaded.
- **The data:** Writes: the shift's approved hours.
- **Rows:** SHF-27, INT-23, INT-06, LIFE-64

### I2 · The agency starts an invoice
- **Who acts:** Agency contact
- **What they see and do:** In its own Levv, for its period: every shift its people worked, with the approved hours and the rate. It types its own invoice number.
- **What Levv does behind:** Lists the worked shifts with approved hours that are not invoiced yet. Prices each at the rate in the agreement.
- **The data:** Reads: shifts, approved hours, agreement. Writes: invoice with its lines.
- **Screens:** 14
- **Rows:** INV-40, INV-46, INV-51

### I3 · It changes hours, or adds a line
- **Who acts:** Agency contact
- **What they see and do:** Change hours on a line, or Add a line. Each asks for a reason.
- **What Levv does behind:** Keeps both figures on the line, and marks it.
- **The data:** Writes: line (the agency's hours, the reason).
- **Screens:** 14
- **Rows:** INV-49, INV-50

### I4 · It sends, and sees where each line stands
- **Who acts:** Agency contact
- **What they see and do:** Send. Each line shows Approved, or With the supervisor.
- **What Levv does behind:** Invoice match: a line left as listed is approved at once. Each changed or added line gets its own approval, with the supervisor of that site, who is told.
- **The data:** Writes: line status, approvals, notifications.
- **Screens:** 42
- **Rows:** INV-41, INV-43, WFL-41, WFL-43

### I5 · The supervisor decides her lines
- **Who acts:** Program supervisor
- **What they see and do:** Only her lines: both figures and the agency's reason. Three buttons.
- **What Levv does behind:** Records the decision. A line sent back becomes a task for the agency.
- **The data:** Writes: the decision on the line, who, when, the reason.
- **Screens:** 18, 43
- **Rows:** INV-42, INV-47, INV-48

### I6 · Accounting watches, and reminds
- **Who acts:** Accounting
- **What they see and do:** The invoice check: which lines wait, and with whom. Remind.
- **What Levv does behind:** Sends the reminder and keeps when it was sent.
- **The data:** Writes: reminder.
- **Screens:** 17, 16
- **Rows:** INV-45, INV-52

### I7 · The invoice is approved
- **Who acts:** Levv
- **What they see and do:** Accounting and the agency are told: what was sent, what is approved, what is not paid.
- **What Levv does behind:** When the last line is settled sets the invoice Approved with its final total. Makes the file for Accounting, split by site and cost centre (Staged).
- **The data:** Writes: invoice status, total, the file.
- **Screens:** 44
- **Rows:** INV-53, INV-44, INV-18, LIFE-66

## Workers

### W1 · The Workers page
- **Who acts:** Scheduling team, supervisors
- **What they see and do:** One list. A tab for each type. A tag beside each name. "Works for".
- **What Levv does behind:** Lists what the person may see.
- **The data:** Reads: worker records.
- **Screens:** 07
- **Rows:** WKR-24, WKR-06, SHF-05

### W2 · A worker record: agency worker
- **Who acts:** Scheduling team, supervisors
- **What they see and do:** Clear to work and "cleared until", each proof with its date, the sites she knows, her shifts.
- **What Levv does behind:** Works out "cleared until" from the first needed proof to run out.
- **The data:** Reads: proofs, shifts, concerns.
- **Screens:** 08
- **Rows:** WKR-12, WKR-13, WKR-18, WKR-28, WKR-32

### W3 · A worker record: CLT's own staff
- **Who acts:** Scheduling team
- **What they see and do:** Hours in the pay period against contracted hours, the next shifts, time off, qualifications. A supervisor sees no hours.
- **What Levv does behind:** Keeps the hours and the booked shifts up to date from the shifts filled in Levv.
- **The data:** Reads and writes: booked shifts, hours in the pay period.
- **Screens:** 45
- **Rows:** WKR-33, WKR-31

### W4 · Agency partners, and one agency
- **Who acts:** Scheduling team, Accounting
- **What they see and do:** The supplier list and the supplier record of the main product, with CLT's words: the agreement, the rate, the sites, the contacts, its people.
- **What Levv does behind:** Nothing new.
- **The data:** Reads: supplier records, agreements.
- **Screens:** 09, 10
- **Rows:** SUPP-02, SUPP-17, SUPP-25, SUPP-26, SUPP-42

### W5 · The agency's people
- **Who acts:** Agency contact
- **What they see and do:** My people: each person, clear to work, proofs with dates. A person in onboarding shows how far she is.
- **What Levv does behind:** Shows an agency only its own people, and never a reason that came from another agency.
- **The data:** Reads: its workers.
- **Screens:** 13
- **Rows:** SHF-43

### W6 · The worker portal
- **Who acts:** Workers
- **What they see and do:** Agency worker: Home, My shifts, My proofs, My details. CLT staff: Home, Offers, My shifts, My details.
- **What Levv does behind:** Shows a worker only her own records.
- **The data:** Reads: her shifts, offers, proofs.
- **Screens:** 49 to 53
- **Rows:** ONB-03, WKR-34, SHF-23, WKR-35, WKR-36, SHF-44

## Workflow Studio

### S1 · Open a workflow
- **Who acts:** Administrator
- **What they see and do:** Settings, Workflows. Picks one of CLT's three from Flows.
- **What Levv does behind:** Lists only the workflows for the parts CLT uses.
- **The data:** Reads: workflows.
- **Screens:** 21, 54, 55
- **Rows:** WFL-39, WFL-01

### S2 · Change a value
- **Who acts:** Administrator
- **What they see and do:** Opens a block, for example "Offer to one worker", and changes 30 minutes to 20.
- **What Levv does behind:** Keeps it as an unpublished change. What is Live still runs.
- **The data:** Writes: the workflow's draft.
- **Screens:** 21
- **Rows:** WFL-36, WFL-26

### S3 · Test
- **Who acts:** Administrator
- **What they see and do:** Test on a sample shift. Sees the path, and who would be asked.
- **What Levv does behind:** Runs the workflow without sending anything.
- **The data:** Reads: the sample record.
- **Screens:** 21
- **Rows:** WFL-27

### S4 · Publish
- **Who acts:** Administrator
- **What they see and do:** Publish.
- **What Levv does behind:** The new version is Live. A shift already on its way finishes on the version it started with.
- **The data:** Writes: a new version, who published it and when.
- **Screens:** 21
- **Rows:** WFL-24, WFL-26

### S5 · It runs
- **Who acts:** Levv
- **What they see and do:** Nobody has to do anything.
- **What Levv does behind:** Every new request, new worker and new invoice follows the Live workflow. "Running workflows" shows where each one is.
- **The data:** Reads: the Live workflow. Writes: each record's place in it.
- **Rows:** WFL-29, POL-22, WFL-37, WFL-40, WFL-41

### S6 · Change a limit
- **Who acts:** Administrator
- **What they see and do:** Settings, Compliance Policies: changes a number and saves.
- **What Levv does behind:** Uses the new number from then on, and keeps who changed what.
- **The data:** Writes: the limit, history.
- **Screens:** 22
- **Rows:** POL-23, POL-21
