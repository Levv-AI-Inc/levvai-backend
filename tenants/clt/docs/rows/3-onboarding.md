# Onboarding: the requirement rows

Clearing a new agency worker: the agency adds and invites her, she does her tasks in the worker portal, the agency confirms, Levv checks, CLT gives the final yes.

From "S01 CLT rows" in `Levv master requirements v6 25 Dec.xlsx`. Do not change these rows here: ask Faraz, he keeps the master.

How to read a row. **Priority**: Must, Should, or Fixed (a move Levv makes by itself). **On 14 Jan**: Works (it really runs, on sample data), Staged (shown, but something behind it is not real yet; the row says what), Set up by us (a value in CLT's tenant, no code). **If time is short**: Protect (must really work) or Can show (may be shown from loaded data).

## 1. The agency adds a worker and invites her

### SHF-02 · The supplier adds a person and invites them
*Must · Works · Protect*

**What it must do:** In its own Levv a supplier adds a person at any time: name, date of birth, email, mobile number, role, and its own ID for the person. It uploads no documents. When it presses "Add and invite", Levv first looks for the same person under every other supplier (WKR-30). If the person is blocked, nothing is sent, and the supplier is told only that the person is not cleared to work here. Otherwise Levv makes the worker record with the status Onboarding and sends the invite (ONB-02).
- **Who sees it:** Supplier contacts
- **Depends on:** SUPP-35, WKR-30, ONB-02
- **Screen:** Screens 38, 41
- **In the product today:** Missing
- **CLT's value:** Replaces the shared secure file.

### WKR-30 · One person, whichever supplier they come through
*Must · Works · Protect*

**What it must do:** When a supplier adds a person, Levv looks for the same person under any other supplier, by name, date of birth and mobile number, before anything is sent. A sure match joins the existing worker record, so the person keeps one worker number, one history and one clear-to-work answer. A likely match is shown to the scheduling team to confirm. A person who is Not cleared cannot be added through another supplier: no invite is sent, and that supplier is told only "This person is not cleared to work here".
- **Who sees it:** Scheduling team. The supplier sees the result.
- **Depends on:** WKR-03, SOC-11, WKR-28
- **Screen:** Screens 38, 41
- **In the product today:** Missing
- **CLT's value:** CLT matches on the name and part of the SIN today. Levv stores no government ID numbers (WKR-17), so the fields to match on need CLT's yes.

### ONB-02 · The worker's invite
*Must · Works · Can show*

**What it must do:** An email, and a text message where that is set up (INT-24), to the address and number the supplier entered, with a one-time link to the worker portal. It names the company and the supplier and says what to do next. No money.
- **Who sees it:** Worker
- **Depends on:** SHF-02, INT-24
- **Screen:** Screen 46
- **In the product today:** Missing
- **How on 14 Jan:** By email.
- **Left for after 14 Jan:** Text messages.

## 2. The worker registers and does her tasks in the worker portal

### ONB-16 · The worker sets up a sign-in
*Must · Works · Protect*

**What it must do:** From the link the worker confirms their date of birth and makes a sign-in. After a set number of wrong tries the link is locked and the supplier is told. From then on the worker signs in to the worker portal like anyone else (PPL-27).
- **Who sees it:** Worker
- **Depends on:** ONB-02, PPL-27
- **Screen:** Screen 46
- **In the product today:** Not in the demo

### ONB-17 · My onboarding: the worker's list of tasks
*Must · Works · Protect*

**What it must do:** In the worker portal the worker sees a short list of tasks and how many are done. The list comes from what the role needs (WFL-17, WFL-28), so the company changes it without a developer. Each task is one of three kinds: confirm details; upload a document and give the date it runs to; accept an agreement. The worker can stop and come back. When every task is done the worker presses Send, and the supplier is told.
- **Who sees it:** Worker. The supplier sees how far the worker is.
- **Depends on:** ONB-16, WFL-17, WFL-28, WKR-26
- **Screen:** Screen 47
- **In the product today:** Not in the demo
- **CLT's value:** Four tasks for the demo: her details; the police check that includes the vulnerable sector; the certificates she holds; CLT's confidentiality agreement. The agreement is made up. The real list must come from CLT.

### ONB-18 · The worker uploads her own proofs
*Must · Works · Protect*

**What it must do:** For each document the worker uploads a file and types the date it runs to. Levv keeps the file, who uploaded it and when. The worker can replace a file until the supplier confirms it. The same step is used later to renew a proof (WKR-35).
- **Who sees it:** Worker
- **Depends on:** ONB-17, WKR-18, WKR-32, PRV-02
- **Screen:** Screens 47, 51
- **In the product today:** Not in the demo

## 3. The agency confirms, Levv checks, CLT gives the final yes

### ONB-19 · The supplier checks and confirms
*Must · Works · Protect*

**What it must do:** The supplier opens each thing the worker sent, ticks that it has seen it and that the dates are right, and presses "Confirm and send". It can send one task back to the worker with a reason; the worker then fixes that task only. The supplier stays answerable for its people's proofs (WKR-32).
- **Who sees it:** Supplier contacts
- **Depends on:** ONB-17, ONB-18, WKR-32, WFL-13
- **Screen:** Screen 39
- **In the product today:** Not in the demo
- **CLT's value:** The button reads "Confirm and send to CLT".

### SHF-04 · Cleared before the first shift, and kept cleared
*Must · Works · Protect*

**What it must do:** Before a person can be offered for a shift, Levv checks by itself: every task is done; the supplier has confirmed; every proof the company says is needed is held and in date; and the person is not blocked (WKR-29, WKR-30). Proofs that expire are tracked. A person can be offered for a shift only while Cleared and with nothing needed expired on the day of the shift. "Cleared until" is the date the first needed proof runs out. The worker and the supplier are told 30 days before a proof expires; the worker uploads the new one and the supplier confirms it.
- **Who sees it:** Supplier, worker, scheduling lead
- **Depends on:** WKR-18, WKR-26, WKR-32, ONB-19, PRV-02
- **Screen:** Screens 40, 08
- **In the product today:** Missing
- **How on 14 Jan:** The checks run. Dates on the worker record. No reminder yet.
- **CLT's value:** Needed to be cleared: the police check with the vulnerable sector. Certificates decide which shifts she can take, not whether she is cleared. My call, to confirm with CLT.
- **Left for after 14 Jan:** The reminder 30 days before a proof expires.

### ONB-20 · The company's final yes
*Must · Works · Protect*

**What it must do:** When Levv's checks pass, one person on the team the company names sees the new worker: who they are, the supplier, and each check with its result and date, not the documents. One button, "Clear to work", makes the worker Cleared. "Send back" returns the worker to the supplier with a reason. The company can switch this step off: then a worker is Cleared the moment Levv's checks pass.
- **Who sees it:** The team the company names
- **Depends on:** SHF-04, WKR-28, WFL-09, WFL-40
- **Screen:** Screen 40
- **In the product today:** Not in the demo
- **CLT's value:** Switched on. One person on the scheduling team. Who exactly: to confirm with CLT.

### ONB-21 · The worker and the supplier are told
*Must · Works · Protect*

**What it must do:** When the worker becomes Cleared, Levv tells the worker and the supplier, in Levv and by email. The worker's Home in the worker portal says "You are cleared to work", and the menu changes from My onboarding to the worker's normal menu (ONB-03). The supplier can offer the person for shifts from that moment.
- **Who sees it:** Worker, supplier contacts
- **Depends on:** ONB-20, ONB-03, HOME-06
- **Screen:** Screen 48
- **In the product today:** Not in the demo

### WKR-28 · Clear to work
*Must · Works · Protect*

**What it must do:** One field on every supplier's worker: Onboarding, Cleared or Not cleared, with the date and the reason. Only a Cleared person can be offered for a shift. It shows wherever a person is listed or picked. A supplier sees Onboarding, Cleared or Not cleared for its own people, and never a reason that came from another supplier.
- **Who sees it:** Scheduling team, supervisors, HR. The supplier, for its own people.
- **Depends on:** WKR-30, WKR-29, SHF-04
- **Screen:** Screens 07, 08
- **In the product today:** Missing
- **CLT's value:** CLT's words: "cleared to work".

### WKR-32 · The worker uploads, the supplier confirms, the company sees the result
*Must · Works · Can show*

**What it must do:** The proofs of a supplier's worker (for example the police check and training certificates) are uploaded by the worker in the worker portal and confirmed by the supplier (ONB-18, ONB-19). The supplier keeps them current. People at the company see the result: held or not, valid until, and who confirmed it. Opening the document itself is limited to the roles the company names, and each opening is recorded.
- **Who sees it:** The worker and the supplier. The scheduling team sees the result. Named roles can open a document.
- **Depends on:** WKR-26, WKR-17, PRV-11, ONB-18, ONB-19
- **Screen:** Screens 08, 40
- **In the product today:** Missing
- **How on 14 Jan:** The result only.
- **CLT's value:** CLT does not want to manage agency workers' files, but must be able to look when the ministry asks. The roles that may open a document: to confirm with CLT's privacy and HR people.
- **Left for after 14 Jan:** Opening a document, by role, with a record of who opened it.

### INT-25 · A cleared person is sent to the HR system
*Must · Staged*

**What it must do:** When a supplier's worker becomes Cleared, Levv sends the person to the company's HR system, so the time system can schedule them. The reference from the HR system comes back onto the worker record. If the person becomes Not cleared, that is sent too. By connection, or as a file until one exists (INT-06).
- **Who sees it:** Administrators. The scheduling team sees "Sent" on the worker.
- **Depends on:** INT-06, WKR-28
- **Screen:** Screen 48
- **In the product today:** Missing
- **How on 14 Jan:** The worker record shows "Sent to the HR system" with a sample reference. Nothing is sent.
- **CLT's value:** Dynamics F&O, which passes the person on to Workforce Manager. Replaces typing the person in by hand.
- **Left for after 14 Jan:** The real connection or file. What Dynamics F&O accepts is not confirmed.

## 4. Blocked workers, and fixed moves

### WKR-29 · Performance concerns
*Must · Works · Can show*

**What it must do:** A supervisor or the scheduling team records a concern about a supplier's worker: date, site, what happened, and whether it is serious. Levv counts them. At the company's limit the person becomes Not cleared, through every supplier, and the supplier and the scheduling lead are told. Only the role the company names can clear the person again, with a reason. Example: 3 concerns, or 1 serious one.
- **Who sees it:** Supervisors record. The scheduling lead and HR see all of them. The supplier is told the result.
- **Depends on:** WKR-28, POL-22
- **Screen:** Screen 08
- **In the product today:** Missing
- **CLT's value:** 3 concerns, or 1 serious one. Who may clear a person again: to confirm with CLT.

### LIFE-69 · Worker: Onboarding to Cleared
*Fixed · Works · Protect*

**What it must do:** When: A supplier adds a person and no block is found. Levv then: Makes the worker record with the status Onboarding and starts the workflow that runs on this event (WFL-40): the worker's tasks, the supplier's confirmation, Levv's checks, and the company's final yes where that is switched on. At the end: sets Cleared with the date, tells the worker and the supplier (ONB-21), and sends the person to the HR system (INT-25). Event: Worker added by a supplier; Worker cleared. Waits for a workflow: Yes: the tasks and the approvals.

### LIFE-68 · Worker: Cleared to Not cleared
*Fixed · Works · Can show*

**What it must do:** When: Performance concerns reach the company's limit, or a proof the role needs has expired. Levv then: Stops the person being offered for shifts. Flags any shift they are already booked on for the scheduling team. Tells the supplier and the scheduling lead. Event: Worker not cleared. Waits for a workflow: No.
