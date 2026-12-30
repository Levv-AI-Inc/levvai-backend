# Invoicing: the requirement rows

The agency creates its invoice in Levv from the shifts its people worked. Only the lines it changed or added need a supervisor.

From "S01 CLT rows" in `Levv master requirements v6 25 Dec.xlsx`. Do not change these rows here: ask Faraz, he keeps the master.

How to read a row. **Priority**: Must, Should, or Fixed (a move Levv makes by itself). **On 14 Jan**: Works (it really runs, on sample data), Staged (shown, but something behind it is not real yet; the row says what), Set up by us (a value in CLT's tenant, no code). **If time is short**: Protect (must really work) or Can show (may be shown from loaded data).

## 1. The hours behind the invoice

### INT-06 · A file in place of a connection
*Must · Set up by us*

**What it must do:** Every feed can also be loaded or downloaded as a file in the same layout, for a first load or until a connection exists. Example: approved invoices download as a file for finance.
- **Who sees it:** Admins, Finance, Procurement
- **Depends on:** INV-38, SUPP-14, JRL-03
- **In the product today:** Bulk upload on a few lists
- **How on 14 Jan:** Two sample files are loaded before the demo: staff with their hours, and approved time cards.
- **Left for after 14 Jan:** Loading a file on screen.

### SHF-27 · Hours come from the time system where there is one
*Must · Staged*

**What it must do:** Where the company records agency staff in its own time system, the real start and end of each shift arrive from it, by connection or as a weekly file, and are matched to the shift by person, site and time. Example: ADP Workforce Manager shows 07:02 to 15:04. Hours for a shift that was not asked for in Levv still create a Worked shift, marked "Not booked in Levv", so the invoice can be checked from the first week. Where supervisors already approve time cards in the time system, that approval is the confirmation: Levv does not ask the supervisor a second time.
- **Who sees it:** Scheduling team, supervisor, Finance
- **Depends on:** INT-23, INT-06
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** Sample approved time cards are loaded for last week's shifts.
- **CLT's value:** Supervisors already approve time cards in Workforce Manager, agency staff included. That stays as it is.
- **Left for after 14 Jan:** The real feed or weekly file.

### SHF-29 · Differences are shown, not hidden
*Must · Works · Can show*

**What it must do:** When the real times differ from the planned ones by more than a set number of minutes (15 unless changed), the shift is flagged and the supervisor says which stands. The unpaid break is taken off as the company's rule says. Example: "Planned 8.0 h. Worked 07:02 to 15:04, less 30 minutes: 7.5 h."
- **Who sees it:** Supervisors, scheduling team
- **Depends on:** POL-21, SHF-27
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** Shown on the shift and used by the invoice check.
- **Left for after 14 Jan:** The unpaid break rule.

### SHF-31 · Paid at the agreed rate for that day
*Must · Works · Protect*

**What it must do:** Hours times the rate on the supplier's line for the role and site. A line can carry a second rate for public holidays. Levv picks the rate from the date of the shift.
- **Who sees it:** Supplier, Finance, Procurement
- **Depends on:** SUPP-26, CMP-08
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** One rate for each line.
- **Left for after 14 Jan:** A second rate for public holidays.

### SHF-32 · Each shift is charged to its site
*Must · Works · Protect*

**What it must do:** The cost of a shift goes to the cost centre of the site where it was worked, not to one cost centre for the person.
- **Who sees it:** Finance, supervisors
- **Depends on:** CMP-05, INV-14, INV-44
- **Screen:** Screen 17
- **In the product today:** Missing

## 2. The agency creates its invoice in Levv

### INV-32 · Invoicing method per supplier
*Must · Set up by us*

**What it must do:** Each supplier is set to Automatic or "supplier creates". Default is Automatic.
- **Who sees it:** Admins set it; shown on the supplier record
- **Depends on:** SUPP-40
- **In the product today:** Missing
- **How on 14 Jan:** All four agencies are set to "supplier creates".

### SUPP-40 · Payment terms, invoice frequency and who creates the invoice
*Must · Set up by us*

**What it must do:** Three more fields on Supplier details: payment terms in days; how often the supplier invoices (every week, every two weeks, or once at month end; every week unless changed); and who creates the invoice: Levv by itself unless changed, or the supplier. An invoice is due that many days after it is approved, and keeps the terms it was created with. A supplier with no payment terms is flagged, and its invoices show no due date. SOW payments are invoiced when the owner accepts them, and expenses when approved, whatever the frequency. Example: Harbour, 45 days, monthly: one invoice for November on Dec 1, due Jan 15.
- **Who sees it:** Procurement and admins set them. Finance sees them.
- **Depends on:** SUPP-22, INV-23 to 40
- **Screen:** Screen 10
- **In the product today:** Not on the supplier. Payment terms show only as a company field.
- **How on 14 Jan:** Loaded for the four agencies and shown on the record.
- **CLT's value:** All four agencies create their own invoice. Their cycles: weekly, every two weeks, monthly.
- **Left for after 14 Jan:** Edit on the record.

### INV-40 · The supplier creates its invoice in Levv
*Must · Works · Protect*

**What it must do:** A supplier set to "supplier creates" starts an invoice for its cycle (a week, two weeks or a month) in its own Levv. Levv lists every shift its people worked in that period, one line each: the worker, the date, the site, the approved hours and the agreed rate. Nothing is uploaded and nothing is typed from scratch. The supplier types its own invoice number, checks the lines and presses Send. A shift whose hours are not approved yet is left out and goes on the next invoice.
- **Who sees it:** Supplier contacts with access to invoices
- **Depends on:** INV-32, SHF-27, SHF-31, INV-49, INV-50
- **Screen:** Screen 14
- **In the product today:** Missing
- **CLT's value:** All four agencies. Example: Levv lists 45 lines, 359.5 hours, CA$13,661.00.

### INV-46 · Screen: create an invoice in the supplier's Levv
*Must · Works · Protect*

**What it must do:** The period and the supplier's own invoice number at the top. Under them every line Levv listed, with the hours, the rate and the amount, and a total. On a line: Change hours. Under the list: Add a line. Each asks for a reason. A line the supplier touched is marked, with Levv's figure beside the supplier's. Send. Then the result, line by line (INV-43).
- **Who sees it:** Supplier contacts
- **Depends on:** INV-40, INV-43, INV-49, INV-50
- **Screen:** Screens 14, 42
- **In the product today:** Missing

### INV-49 · Change the hours on a line, with a reason
*Must · Works · Protect*

**What it must do:** The supplier can change the hours on a line Levv listed, and must give a reason. The line keeps both figures: Levv's, from the approved hours, and the supplier's. A changed line is not approved by itself: it goes to the person who decides (INV-47). Example: "Grace Lee, 7.5 h changed to 8.5 h. She stayed to finish handover."
- **Who sees it:** Supplier contacts
- **Depends on:** INV-40, INV-47
- **Screen:** Screen 14
- **In the product today:** Not in the demo
- **CLT's value:** My call that an agency may do this. To confirm with CLT.

### INV-50 · Add a line Levv did not list, with a reason
*Must · Works · Protect*

**What it must do:** The supplier can add a line for a shift Levv has no approved hours for: the worker, the date, the site, the hours and a reason. The rate comes from the agreement. An added line always goes to the person who decides (INV-47). Example: "Mina Park, Kipling House, 8 h. Called in by the site."
- **Who sees it:** Supplier contacts
- **Depends on:** INV-40, INV-47, SUPP-26
- **Screen:** Screen 14
- **In the product today:** Not in the demo

### INV-51 · The rate cannot be changed on an invoice
*Must · Works · Protect*

**What it must do:** Every line is priced at the rate in the supplier's agreement for that role, site and day (SHF-31). The supplier sees the rate and cannot type over it. A different rate means changing the agreement, not the invoice.
- **Who sees it:** Supplier contacts
- **Depends on:** SHF-31, SUPP-26
- **Screen:** Screen 14
- **In the product today:** Not in the demo

## 3. Levv checks each line, and only the changed ones need a supervisor

### INV-41 · Every line is checked by itself
*Must · Works · Protect*

**What it must do:** Each line stands by itself. A line the supplier left as Levv listed it is approved at once, unless the company has set every line to be approved (INV-47). A line the supplier changed or added is shown with both figures and goes to the person who decides. The result for each line is one of: As listed; Hours changed; Added by the supplier; Billed twice; Hours not approved yet.
- **Who sees it:** Accounting, scheduling team, supplier
- **Depends on:** INV-23, INV-31, INV-47
- **Screen:** Screens 17, 42
- **In the product today:** Missing

### INV-23 · Only approved items can be invoiced
*Must · Works · Can show*

**What it must do:** An invoice cannot contain hours, expenses or SOW items that were not approved.
- **Who sees it:** Applies to everyone
- **Depends on:** SOC-08
- **In the product today:** Sample data

### INV-31 · No double billing
*Must · Works · Can show*

**What it must do:** A timesheet, expense or milestone can be on one invoice only. Part payments show how much of a line is used. Example: "60% billed".
- **Who sees it:** Applies to everyone
- **Depends on:** SOC-08
- **Screen:** Screen 17
- **In the product today:** Missing
- **How on 14 Jan:** "Billed twice" is caught.

### INV-35 · Every amount is before tax
*Must · Works · Can show*

**What it must do:** Budgets, values, timesheet amounts and invoice amounts are all before tax and say so. Levv never calculates tax and has no tax settings.
- **Who sees it:** Applies to everyone
- **In the product today:** Not stated
- **How on 14 Jan:** A label on each amount.

### INV-42 · Only the changed and added lines need a person
*Must · Works · Protect*

**What it must do:** Lines left as listed are approved by themselves, unless the company has set every line to be approved (INV-47). The rest are listed with both figures side by side and the supplier's reason. Example: "Supplier: 8.5 h. Approved hours: 7.5 h. Reason: she stayed to finish handover." For each one the person named in INV-47 accepts the confirmed figure, accepts the supplier's figure with a reason, or sends the line back to the supplier.
- **Who sees it:** Supervisors or Finance, as the company sets. Scheduling team.
- **Depends on:** INV-47, INV-16, SOC-03
- **Screen:** Screens 17, 18
- **In the product today:** Missing

### INV-47 · Who decides, set by the company
*Must · Set up by us*

**What it must do:** Two settings. Who decides a line the supplier changed or added: the supervisor of the site where the shift was worked, or Finance. And whether lines left as listed need anyone: no, they are approved by themselves; or yes, the same person approves them in one go. One invoice from a supplier can cover many sites: each supervisor sees and decides only the lines for their own sites, and lines already decided are not held up by the others. Both are set in Settings: who decides is the invoice workflow, in Workflows (WFL-41); whether lines left as listed need anyone is a rule, in Compliance policies.
- **Who sees it:** Administrators set it. Supervisors, Finance.
- **Depends on:** INV-42, INV-16, PPL-11, WFL-41
- **Screen:** Screen 22
- **In the product today:** Missing
- **How on 14 Jan:** Set for CLT, and it really drives who gets each line.
- **CLT's value:** The site's program supervisor decides. Lines left as listed being approved by themselves is our advice: CLT's supervisors approve every invoice today, and approving late is the pain they named. To settle with CLT.
- **Left for after 14 Jan:** The setting on screen.

### INV-45 · Screen: the invoice check
*Must · Works · Protect*

**What it must do:** For Accounting. At the top: "46 lines. 44 approved at once. 2 with a supervisor." Then the lines that wait, each with the supplier's figure, Levv's figure, the difference in hours and dollars, who has it and since when, and a Remind button (INV-52). A total of what is approved so far.
- **Who sees it:** Accounting, scheduling team
- **Depends on:** INV-41, INV-42, INV-52
- **Screen:** Screen 17
- **In the product today:** Missing

### INV-48 · Screen: my lines to look at
*Must · Works · Protect*

**What it must do:** For a supervisor, on a computer: only the changed and added lines at her sites. Each shows the worker, the date, the supplier's figure and reason, Levv's figure from the approved hours, and the difference in hours and dollars, with three buttons: Accept the confirmed figure, Accept the supplier's figure (asks for a reason), Send back. With nothing to do it says "Nothing waiting on you".
- **Who sees it:** Supervisors
- **Depends on:** INV-47, INV-42
- **Screen:** Screens 18, 43
- **In the product today:** Missing
- **CLT's value:** Replaces checking the whole invoice, signing the Excel on Teams and moving the file.

### INV-52 · Accounting can remind
*Must · Works · Protect*

**What it must do:** On a line that waits for a supervisor, Accounting presses Remind. The supervisor gets a notification with the line. The invoice shows when each reminder was sent. Levv also reminds by itself after the set time (WFL-14).
- **Who sees it:** Accounting
- **Depends on:** INV-45, INV-47, HOME-06, WFL-14
- **Screen:** Screen 17
- **In the product today:** Not in the demo

### INV-43 · The supplier sees where each line stands
*Must · Works · Can show*

**What it must do:** Right after Send, and at any time after: each line as Approved, With the supervisor, or Sent back with the reason and Levv's figure. For a line sent back the supplier corrects it or takes it off. Approved lines are not held up by the others.
- **Who sees it:** Supplier contacts
- **Depends on:** INV-41, INV-42
- **Screen:** Screen 42
- **In the product today:** Missing
- **Left for after 14 Jan:** Paying an invoice in parts while a line is still open. To settle with CLT's Accounting.

### INV-53 · The invoice is Approved when its last line is settled
*Must · Works · Protect*

**What it must do:** When every line is approved, kept at Levv's figure, or taken off, the invoice becomes Approved with its final total. Levv tells Accounting and the supplier, and shows what was approved and what was not, with the reason. The approved invoice is then ready as a file for Accounting (INV-44). Example: "Sent: 46 lines, CA$14,003.00. Approved: 45 lines, CA$13,661.00. Not paid: CA$342.00."
- **Who sees it:** Accounting, supplier contacts
- **Depends on:** INV-42, INV-44, HOME-06
- **Screen:** Screen 44
- **In the product today:** Not in the demo

## 4. The invoice list and record, and the hand-over to Accounting

### INV-01 · Real invoices only
*Must · Works · Can show*

**What it must do:** Show invoices created from approved timesheets, expenses and SOW items. No sample rows.
- **Who sees it:** Everyone allowed to see invoices
- **Depends on:** Timesheets, SOWs live
- **Screen:** Screen 16
- **In the product today:** Four sample rows from 2024

### INV-02 · One list, same look
*Must · Works · Can show*

**What it must do:** Staffing and SOW invoices sit in one list with a Type column (Timesheet, Expense, SOW), in the shared list design.
- **Who sees it:** Same
- **Depends on:** Shared list design
- **Screen:** Screen 16
- **In the product today:** One list with a type; its own table style

### INV-03 · One status
*Must · Works · Can show*

**What it must do:** In approval, Approved or Paid. "Sent to finance on Dec 3" shows as a note beside the status, not as a second status.
- **Who sees it:** Same
- **Depends on:** Statuses
- **Screen:** Screen 16
- **In the product today:** An approval status plus a separate payment status

### INV-06 · Columns that matter
*Must · Works · Can show*

**What it must do:** Invoice number, supplier, type, what it is for, amount before tax, supplier's invoice number, due date, status, who has it. Example of "what it is for": "Sam Okafor, week of Dec 7" or "SOW-2026-014, Design complete".
- **Who sees it:** Same
- **Depends on:** INV-35
- **Screen:** Screen 16
- **In the product today:** Invoice, supplier, linked ID, amount, type, match label, two statuses

### INV-07 · Check result in plain words
*Must · Works · Can show*

**What it must do:** Show "Matches what was approved", or a flag with the reason. Example: "Supplier's invoice is CAD 5,000 above the approved amount".
- **Who sees it:** Same
- **Depends on:** INV-16
- **Screen:** Screen 16
- **In the product today:** "3-way match", "2-way match", "Exception", with no reason

### INV-11 · A real record for each invoice
*Must · Works · Can show*

**What it must do:** Each invoice has its own page and web address, opened from the list, the Inbox, the timesheet, the SOW or the supplier. One page plus a History tab.
- **Who sees it:** Everyone allowed to see that invoice
- **Depends on:** Record pattern
- **Screen:** Screen 17
- **In the product today:** No record
- **How on 14 Jan:** One page. No History tab yet.
- **Left for after 14 Jan:** The History tab.

### INV-12 · Header
*Must · Works · Can show*

**What it must do:** Invoice number, supplier, type, status with a stage bar (In approval, Approved, Paid), who has it. Key facts: amount before tax, what it is for, due date, supplier's invoice number.
- **Who sees it:** Same
- **Screen:** Screen 17
- **In the product today:** No record

### INV-13 · Lines linked to their source
*Must · Works · Can show*

**What it must do:** Each line says what it is for and links to the approved timesheet, expense or SOW line. Example: "Sam Okafor, week of Dec 7: 40 h at CAD 105 = CAD 4,200". No line without a source.
- **Who sees it:** Rates: only those allowed to see them
- **Depends on:** TIME-15, SOW-18
- **Screen:** Screen 17
- **In the product today:** One linked ID per invoice

### INV-44 · One invoice, split for finance
*Must · Staged*

**What it must do:** The week's invoice goes to the finance system as one invoice, with the amount split by site and cost centre.
- **Who sees it:** Finance
- **Depends on:** INT-16, SHF-32, INV-38
- **Screen:** Screen 17
- **In the product today:** Missing
- **How on 14 Jan:** A file for Accounting, split by site, is shown and can be downloaded.
- **Left for after 14 Jan:** The file in the layout Accounting's system loads. What Finance is building is not known yet.

### INV-18 · Sent to finance and paid
*Must · Staged*

**What it must do:** Show when it was sent to the finance system, the reference it got there, and when it was paid. If sending failed, show a flag with the reason.
- **Who sees it:** Finance, procurement; supplier sees paid only
- **Depends on:** INV-38
- **Screen:** Screen 16
- **In the product today:** "Payment: scheduled" text
- **How on 14 Jan:** Marked paid by hand.
- **Left for after 14 Jan:** Sent to the finance system, and "paid" coming back.

### LIFE-66 · Shift: Worked to Invoiced, then Paid
*Fixed · Works · Can show*

**What it must do:** When: Its timesheet line is invoiced; the invoice is paid. Levv then: Follows the invoice. Event: None. Waits for a workflow: No.
