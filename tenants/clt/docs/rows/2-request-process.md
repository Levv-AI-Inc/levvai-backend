# Request Process: the requirement rows

From "Request a shift" to "the requester is told who is coming". The scheduling team decides who is asked. Nothing goes out by itself in scheduling hours.

From "S01 CLT rows" in `Levv master requirements v6 25 Dec.xlsx`. Do not change these rows here: ask Faraz, he keeps the master.

How to read a row. **Priority**: Must, Should, or Fixed (a move Levv makes by itself). **On 14 Jan**: Works (it really runs, on sample data), Staged (shown, but something behind it is not real yet; the row says what), Set up by us (a value in CLT's tenant, no code). **If time is short**: Protect (must really work) or Can show (may be shown from loaded data).

## 1. The program supervisor asks for a shift

### HOME-12 · Request a shift on Home
*Must · Works · Protect*

**What it must do:** A third button beside Create SOW and Create Job Posting: Request a shift. A button shows only if the company uses that part and the person may raise it. It opens the request screen (SHF-17) directly.
- **Who sees it:** People allowed to ask for cover
- **Depends on:** HOME-02, SHF-17, PNL-7
- **Screen:** Screen 01
- **In the product today:** Missing
- **CLT's value:** The only button a program supervisor sees.

### HOME-01 · The Nova bar on Home
*Must · Staged*

**What it must do:** Home has the Nova bar near the top: one box where a person asks a question or says what they need, in plain words. For shift cover: "Who is available tonight?" "Whose shifts end by 15:00?" "I need a support worker at Kipling House tomorrow, 7 to 3." Nova answers from the records (NOVA-18), or fills in a request for the person to confirm (SHF-11). The same bar is on the Shifts page. When Nova drafts a job posting, it gathers any classification facts in the same conversation and passes them to the form.
- **Who sees it:** Everyone at the company, within what they may see
- **Depends on:** NOVA-18, SHF-11, NOVA-01
- **Screen:** Screen 01
- **In the product today:** Not tested
- **How on 14 Jan:** The bar is on Home and on Scheduling. A set of prepared questions is answered from the real sample records.
- **CLT's value:** Your ask of 24 Dec: this is where people see who is available and whose shift is ending.
- **Left for after 14 Jan:** Nova answering any question.

### SHF-10 · Request a shift in under a minute
*Must · Works · Protect*

**What it must do:** On one page, on a computer: site, role, date, start and end, how many people, the reason from a short list (sick call, vacancy, extra support, training cover), and a note. The site comes from the sites on the person's user record (PPL-11): with one site it is filled in, with several the person picks from their own sites. The cost centre comes from the site. The needs come from the site (SHF-34). There is nothing to tick about her own team: the requester only asks. Finding cover is the work of the scheduling team. A request for two people makes two shifts.
- **Who sees it:** Supervisors, scheduling team
- **Depends on:** PPL-11, CMP-05, CUS-10, SHF-34
- **Screen:** Screens 01, 02
- **In the product today:** Missing
- **How on 14 Jan:** One site and one time per request.
- **CLT's value:** Called "Request a shift". Replaces creating the open shift in Workforce Manager and then emailing scheduling.
- **Left for after 14 Jan:** Several lines in one request.

### SHF-34 · What a shift needs
*Must · Works · Protect*

**What it must do:** Each shift carries its needs: the qualifications the worker must hold (filled in from the site and the role; the requester can add one), and, if wanted, a named person. Every step uses them: only people who hold the qualifications on that day are listed or can be offered. A named person is asked first if they can take the shift; a supplier sees "Asked for: Dana R." and offers that person or another cleared one.
- **Who sees it:** Supervisors, scheduling team, supplier
- **Depends on:** CMP-14, WKR-26, SHF-10
- **Screen:** Screens 01, 02
- **In the product today:** Missing
- **CLT's value:** Medication training and specialised services are the two CLT named. "Knows the site" is shown beside each person, not required.

### SHF-17 · Screen: request a shift
*Must · Works · Protect*

**What it must do:** One page, on a computer: site (filled in from her user record), role, date, start, end, how many, needs (filled in from the site), a named person (optional), reason, note, Send. Under the button one line says where it will go. In scheduling hours: "Goes to the scheduling team." Outside them: "Scheduling is closed. Goes straight to Northline Staffing." After Send she lands on the shift itself, in one view: a line saying the request was sent and when, the status, who has it now, who is coming once it is filled, and what was asked for. From there she can cancel the request or ask for another shift. She never sees hours, overtime, rates, cost, or who said no.
- **Who sees it:** Supervisors, scheduling team
- **Depends on:** SHF-10, SHF-34, SHF-35, SHF-42, SHF-49
- **Screen:** Screens 01, 02
- **In the product today:** Missing

### SHF-11 · Or tell Nova
*Should · Staged*

**What it must do:** "I need 2 PSWs tomorrow 7 to 3 at Birchmount." Nova fills the request and shows it. The person confirms with one tap. Nova never sends it by itself.
- **Who sees it:** Supervisors, scheduling team
- **Depends on:** NOVA-01, NOVA-11, HOME-01
- **Screen:** Screen 20
- **In the product today:** Missing
- **How on 14 Jan:** A prepared sentence fills the request and the person confirms.
- **Left for after 14 Jan:** Nova reading any sentence.

### SHF-14 · No approval unless a rule asks
*Must · Works · Protect*

**What it must do:** A shift needs no approval: the pool was approved. A company rule can add one. Example: "more than 10 agency shifts in a week at one site needs the regional manager".
- **Who sees it:** Supervisors, approvers
- **Depends on:** POL-21, WFL-08, SHF-01
- **In the product today:** Missing
- **How on 14 Jan:** Nothing to build: there is no approval step.

### SHF-33 · A shift needs no job posting and no work order
*Must · Works · Protect*

**What it must do:** The supplier's agreement is the basis for every shift. Its lines say which roles the supplier provides, at which sites and at what rate (SUPP-25 to 27). A shift is filled against the line for its role and site. Nothing is approved or signed for each shift, and no work order is made. Example: Northline Staffing's agreement has Support worker, all Toronto sites, CA$38.00 an hour; every Northline shift is priced from that line.
- **Who sees it:** Procurement and admins set the agreement. The scheduling team, the supplier and Accounting see the rate on a shift.
- **Depends on:** SUPP-25, SUPP-26, SUPP-27, SHF-31
- **Screen:** Screen 04
- **In the product today:** Missing
- **CLT's value:** Your decision of 24 Dec. The pool job posting (SHF-01) and the pool work order (SHF-03) move to Later.

## 2. The scheduling team sees it: the Scheduling page and the shift record

### SHF-47 · The scheduling team is told of each new request
*Must · Works · Protect*

**What it must do:** When a request is sent, everyone on the scheduling team gets a notification in Levv: the site, the date and times, and what the shift needs. Opening it opens that shift. There is no Inbox for this. The shift is on the Scheduling page whether or not anyone opens the notification. Example: "New request: Kipling House, today 14:00 to 22:00, medication training."
- **Who sees it:** Scheduling team
- **Depends on:** SHF-10, SHF-06, LIFE-59
- **Screen:** Screen 03
- **In the product today:** Missing
- **How on 14 Jan:** A new request raises the notification for the scheduling team.

### SHF-06 · Shifts page
*Must · Works · Protect*

**What it must do:** One list of every shift: date, start and end, site, role, needs, status, who has it now and the time left (SHF-42), who is coming, supplier, flags. Five counts at the top: Open, Waiting for an answer, With a supplier, At risk, Filled today. A day view groups them by site. Filter by date, site, role, supplier, status and who has it. Everything on the page comes from records Levv holds itself: the request, the offers and the answers, the supplier's offer, and the rules. Each shift's cells come from its own request: a shift that needs nothing shows nothing under Needs.
- **Who sees it:** Scheduling team: all. Supervisors: their own sites.
- **Depends on:** PNL-6, SHF-08, SHF-42
- **Screen:** Screen 03
- **In the product today:** Missing
- **How on 14 Jan:** The list, the counts and the filters.
- **CLT's value:** Called "Scheduling". The scheduling team's main screen.
- **Left for after 14 Jan:** The day view grouped by site.

### SHF-07 · One status for a shift
*Must · Works · Protect*

**What it must do:** Open, Filled, Worked, Invoiced, Paid. Stopped: Cancelled, Not filled. Flags: At risk (still Open a set time before it starts, for example 4 hours) and To confirm (it has ended and nobody has confirmed the hours).
- **Who sees it:** Everyone who sees the shift
- **Depends on:** Statuses, Record Life
- **Screen:** Screen 03
- **In the product today:** Missing

### SHF-08 · Who sees which shifts
*Must · Works · Protect*

**What it must do:** Scheduling team and Procurement: all. A supervisor: the sites they cover. A supplier: Open shifts it may fill, and its own. A worker: their own. Rates show only to people allowed to see rates, and to a supplier for its own.
- **Who sees it:** Everyone
- **Depends on:** SEE-04, SOC-01, PPL-11
- **Screen:** Screen 03
- **In the product today:** Missing

### SHF-18 · Screen: the Scheduling page
*Must · Works · Protect*

**What it must do:** Counts at the top. Under them, the shifts that need someone now, soonest start first, each with who has it now, the time left and one button for the next thing to do (Open, See answers, Remind the agency). A shift nobody has acted on yet is marked New. Filled shifts below, grouped by site. When the team opens in the morning, a strip: "Since 10 pm: 3 requests. 2 filled by agencies. 1 still open." One line from Nova: what is at risk and why.
- **Who sees it:** Scheduling team, supervisors
- **Depends on:** SHF-06, SHF-41, SHF-42, NOVA-17
- **Screen:** Screen 03
- **In the product today:** Missing

### SHF-46 · Screen: one shift, opened
*Must · Works · Protect*

**What it must do:** The shift's number, site, date, times and needs, and who asked. Who has it now. "Who can take it" (SHF-36): three lists, each person with one button, and the buttons "Offer to all" and "Send to an agency". Everyone who was asked and what each answered. Who is coming, with their type and who they work for, and for a supplier's worker the rate from the agreement and the cost of the shift. Activity: every move, with the time and who or what made it.
- **Who sees it:** Scheduling team. A supervisor, for their own sites, without rates.
- **Depends on:** SHF-36, SHF-42, SOC-02
- **Screen:** Screen 04
- **In the product today:** Missing

### SHF-42 · Who has it now, and how long is left
*Must · Works · Protect*

**What it must do:** Every Open shift shows who has it now and the time left, beside the time until the shift starts. Examples: "With the scheduling team (new)". "Dana R. asked, 22 minutes left". "Offer to all, 41 minutes left, 2 said yes". "Northline Staffing, asked 9 minutes ago". "Back with the scheduling team: Dana R. declined".
- **Who sees it:** Scheduling team, the requester
- **Depends on:** SHF-35, SHF-07
- **Screen:** Screen 03
- **In the product today:** Missing
- **CLT's value:** Replaces moving a shift by hand between holding spots in Workforce Manager.

### SHF-36 · Who can take this shift
*Must · Works · Protect*

**What it must do:** When a scheduler opens a shift, Levv lists who can take it, in three lists in this order: the company's float team; its other staff; and the suppliers, each with how many of its people can take it. People who cannot take it are listed apart, each with the reason. The lists are read from the worker records: type, qualifications and their dates, the shifts already booked, hours so far in the pay period and time off (WKR-31), and for a supplier's worker clear to work. The checks are fixed rules, not a judgement: free at that time and not on approved time off; holds every qualification the shift needs on that day; Cleared, for a supplier's worker; and, for own staff, the hours after this shift against contracted hours and the overtime line. Inside a list the order is: a named person first, then people short of their hours, then people who know the site. Nova marks the best with the reason (NOVA-17). Example: "Dana R., Float, 64 of 80 hours, 12 shifts at Kipling House." "Cannot: Sam T., medication training expired Dec 31."
- **Who sees it:** Scheduling team. A supplier, for its own people.
- **Depends on:** WKR-24, WKR-26, WKR-27, WKR-31, SHF-34, SHF-21
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** The rules really run, on the hours Levv holds (WKR-31).
- **CLT's value:** The three lists: 1 Float team. 2 Other CLT staff. 3 Agency partners. Overtime line: above 88 hours in two weeks.

### NOVA-17 · Nova keeps shifts filled
*Should · Works · Can show*

**What it must do:** On a shift Nova marks the best worker in each list, and the best supplier, with the reason in plain words. It tells the scheduling team what is At risk and why, and reminds suppliers that have not answered. Example: "Dana R. is free, has medication training, has worked 12 shifts at Kipling House and is 16 hours short this pay period." "Northline Staffing: 3 cleared people with medication training are free, and it is the usual agency for Kipling House." The fixed rules decide who can take a shift (SHF-36); Nova only explains and suggests. It never fills a shift and never picks a person.
- **Who sees it:** Scheduling team
- **Depends on:** SHF-36, SHF-42, NOVA-01
- **Screen:** Screen 03
- **In the product today:** Missing
- **How on 14 Jan:** The order comes from the fixed rules. Nova writes the reason itself.
- **Left for after 14 Jan:** Nova reminding agencies by itself.

## 3. CLT's own staff: Assign, Ask, or Offer to all

### SHF-35 · The scheduling team decides who is asked
*Must · Works · Protect*

**What it must do:** In scheduling hours nothing goes out by itself. Sending a request tells no worker and no supplier. The shift waits on the Scheduling page until a scheduler opens it and chooses: one worker (SHF-13), everyone who fits (SHF-38), or a supplier (SHF-15). Levv lists who can take it (SHF-36) and Nova marks the best (NOVA-17); the choice is the scheduler's. Outside scheduling hours the request goes straight to the site's usual supplier (SHF-41). The requester and the scheduling team always see who has the shift now (SHF-42).
- **Who sees it:** Scheduling team, supervisors
- **Depends on:** POL-22, LIFE-59, LIFE-67, SHF-36
- **Screen:** Screen 04
- **In the product today:** Missing

### SHF-13 · Assign or Ask: one button for each worker
*Must · Works · Protect*

**What it must do:** Beside each of the company's own staff who can take the shift there is one button. It reads Assign when the shift starts more than the set number of days away: the person is booked at once and told. It reads Ask when the shift is that close or closer: the person gets an offer and a set time to answer (SHF-37). The number of days and the time to answer are set in the workflow (POL-22). The float team is listed first, then the other staff. "Covered by our own staff" is recorded on the shift, with who.
- **Who sees it:** Scheduling team
- **Depends on:** POL-22, SHF-36, SHF-37, Record Life
- **Screen:** Screens 04, 05
- **In the product today:** Missing
- **CLT's value:** Assign: the shift is more than 14 days away. Ask: 14 days or less, with 30 minutes to answer.

### SHF-37 · An offer to one person
*Must · Works · Protect*

**What it must do:** The person is told in Levv and by email, and by text message where that is set up (INT-24): the site, the date and times, and two buttons, Accept and Decline. They answer in the worker portal. Accept fills the shift at once, because only this person was asked. Decline, or no answer in the set time, sends the shift back to the scheduling team (SHF-48): Levv does not ask the next person by itself. The scheduling team can also record an answer given by phone. The person never sees who else was asked.
- **Who sees it:** The worker. The scheduling team sees the answers.
- **Depends on:** SHF-36, SHF-48, INT-24, LIFE-60
- **Screen:** Screens 05, 06, 24, 27
- **In the product today:** Missing
- **How on 14 Jan:** In Levv and by email.
- **Left for after 14 Jan:** Text messages. A phone app.

### SHF-45 · Screen: an offer in the worker portal
*Must · Works · Protect*

**What it must do:** What a worker sees on Home in the worker portal: the site and its address, the date, start and end, the hours, anything the site wants them to know, and two buttons, Accept and Decline. After Accept, when only this person was asked: "You are booked", with who to ask for at the site. On an offer to all, the button reads "I can take it", and after it: "You are not booked yet. Scheduling will pick, and tell you by 13:01." If the shift is already gone: "This shift has been covered".
- **Who sees it:** Workers
- **Depends on:** SHF-37
- **Screen:** Screens 06, 24, 27, 30, 53
- **In the product today:** Missing

### SHF-38 · An offer to all who fit
*Must · Works · Protect*

**What it must do:** One button on the shift sends it to every one of the company's other staff who can take it (SHF-36), all at once, with a set time to answer. The button says how many: "Offer to all 10". Each answer is listed as it comes in, with the person's hours after this shift and a mark where that passes the overtime line. A yes does not fill the shift: the person sees "You are not booked yet. Scheduling will pick." The scheduling team is told at the first yes, and assigns one of those who said yes. Everyone else who was asked is told the shift is gone. When the time runs out with nobody, the shift is back with the scheduling team (SHF-48).
- **Who sees it:** Own staff who are asked. Scheduling team.
- **Depends on:** SHF-36, SHF-37, SHF-48, POL-22
- **Screen:** Screens 29, 30
- **In the product today:** Missing
- **CLT's value:** 60 minutes. The scheduler assigns, until CLT tells us how they choose. "All 10" is the list of other CLT staff: my call, to confirm.

### SHF-48 · Declined or no answer: back with the scheduling team
*Must · Works · Protect*

**What it must do:** When the person asked declines, when the time to answer runs out, or when an offer to all ends with nobody, the shift goes back to the scheduling team. They are told at once. The shift shows "Back with you" and what happened, and the person who declined moves to the bottom of the list with the time. The scheduler then asks someone else, offers it to all, or sends it to a supplier. In scheduling hours Levv never moves a shift on to the next person or to a supplier by itself.
- **Who sees it:** Scheduling team
- **Depends on:** SHF-37, SHF-38, SHF-42, HOME-06
- **Screen:** Screens 27, 28
- **In the product today:** Not in the demo

### SHF-39 · A shift covered by own staff
*Must · Works · Protect*

**What it must do:** The shift is Filled with a worker who is the company's own staff. Levv marks the person as not free for those hours and adds the hours to their pay period (WKR-31). The shift never goes to a supplier, has no rate and is never invoiced. The filled shift goes to the time system so the person shows on the site's schedule (INT-23), and their pay stays where it is today.
- **Who sees it:** Scheduling team, supervisor, the worker
- **Depends on:** SHF-07, WKR-31, INT-23
- **Screen:** Screen 25
- **In the product today:** Missing
- **How on 14 Jan:** The shift is Filled in Levv. Sending it to the time system is staged.
- **Left for after 14 Jan:** Sending the filled shift to the time system.

### SHF-49 · Who is told when a shift is filled, and what each one sees
*Must · Works · Protect*

**What it must do:** When a shift is filled Levv tells, once each: the worker (the site, the address, the times, who to ask for); the scheduling team (who took it and how); the requester (who is coming, and for a supplier's worker which supplier); and everyone else who was asked or said yes (the shift is gone). The requester is told once, with the name, and not at each step on the way. A program supervisor never sees hours in the pay period, overtime, rates, cost, or who said no.
- **Who sees it:** Worker, scheduling team, requester, supplier
- **Depends on:** SHF-22, SHF-39, HOME-06, LIFE-60
- **Screen:** Screens 24, 25, 26, 35, 36, 37
- **In the product today:** Not in the demo

### SHF-40 · The scheduling team can step in
*Must · Works · Can show*

**What it must do:** While a shift is out with a worker, with all staff or with a supplier, the scheduling team can take it back, ask someone else, or assign a person by hand. Each of these is recorded on the shift with who did it.
- **Who sees it:** Scheduling team
- **Depends on:** SHF-35, SOC-02
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** Take back from a worker, and ask someone else.
- **Left for after 14 Jan:** Taking a shift back from a supplier.

## 4. An agency fills it

### SHF-15 · Send the shift to a supplier
*Must · Works · Protect*

**What it must do:** When no own staff can cover, the scheduler sends the shift to a supplier. Levv lists only suppliers whose agreement covers that role at that site, the site's usual one first (SUPP-42), each with how many of its people can take this shift, and Nova marks the best with the reason (NOVA-17). The scheduler picks one and presses Send. The scheduler can also send it to several, or to all.
- **Who sees it:** Scheduling team
- **Depends on:** SUPP-26, SUPP-27, SUPP-42, SHF-36, SHF-50
- **Screen:** Screen 31
- **In the product today:** Missing
- **CLT's value:** Four agencies. The site's usual agency is listed first.

### SHF-19 · The supplier is told at once
*Must · Works · Protect*

**What it must do:** In the supplier's Levv, by email, and by text message where that is set up: role, site and address, date, start and end, the agreed rate. A link opens the shift. Never the cap, the cost centre or the requester's note.
- **Who sees it:** Supplier contacts with access to shifts
- **Depends on:** SUPP-35, INT-24, SHF-15
- **Screen:** Screens 11, 32
- **In the product today:** Missing
- **How on 14 Jan:** In the agency's Levv and by email.
- **Left for after 14 Jan:** Text messages.

### SHF-25 · Screen: open shifts in the supplier's Levv
*Must · Works · Protect*

**What it must do:** A list of Open shifts the supplier may fill, soonest first: role, site, date, time, rate. Beside each: "Offer a person". Below: the supplier's filled shifts for the week.
- **Who sees it:** Supplier contacts
- **Depends on:** SHF-19, SHF-20
- **Screen:** Screens 11, 32
- **In the product today:** Missing

### SHF-20 · Offer a person
*Must · Works · Protect*

**What it must do:** The supplier picks one of its people. Levv lists only those who can take the shift (SHF-36): Cleared on that day, holding every qualification the shift needs, and not already booked at that time. If the company asked for a named person, that person is at the top.
- **Who sees it:** Supplier contacts
- **Depends on:** SHF-04, SHF-21, SHF-34, SHF-36
- **Screen:** Screens 12, 33
- **In the product today:** Missing

### SHF-21 · Checks on the offer
*Must · Works · Protect*

**What it must do:** When a supplier offers a person, Levv runs four checks at once: the person is Cleared on the day of the shift; holds what the shift needs on that day; is not booked at that time, through this supplier or any other; and is not blocked through another supplier (WKR-30). All four pass: the shift is filled. One fails: Levv says which, and the supplier offers another person. Rest between shifts and the most hours in a day or a week follow the company's rule (POL-21).
- **Who sees it:** Supplier contacts, scheduling team
- **Depends on:** POL-21, SHF-04, WKR-30
- **Screen:** Screens 33, 34
- **In the product today:** Missing
- **How on 14 Jan:** The four checks.
- **Left for after 14 Jan:** Rest between shifts and the most hours in a day and a week.

### SHF-26 · Screen: offer a person
*Must · Works · Protect*

**What it must do:** The shift at the top. Below it, the supplier's people who can take it, each with "Cleared until" and the hours already booked that week. People who cannot take it are listed underneath with the reason. One button: Offer.
- **Who sees it:** Supplier contacts
- **Depends on:** SHF-20, SHF-21
- **Screen:** Screens 12, 33
- **In the product today:** Missing

### SHF-22 · The first valid offer fills the shift
*Must · Works · Protect*

**What it must do:** No one at the company has to confirm. The shift becomes Filled, the supervisor and the scheduling team are told who is coming, the other suppliers see it is gone, and the worker gets the details. A pool can be set to "the scheduling team confirms each offer" instead.
- **Who sees it:** Supervisor, scheduling team, suppliers, worker
- **Depends on:** SHF-07, Record Life
- **Screen:** Screen 34
- **In the product today:** Missing

### SHF-50 · A reminder when a supplier has not answered
*Must · Works · Protect*

**What it must do:** If a supplier has not offered a person within the set time, Levv reminds the supplier and tells the scheduling team. The shift stays with that supplier until the scheduler sends it elsewhere. Example: "Northline Staffing was asked 15 minutes ago and has not offered anyone."
- **Who sees it:** Scheduling team, supplier contacts
- **Depends on:** SHF-15, SHF-19, POL-22
- **Screen:** Screen 03
- **In the product today:** Not in the demo
- **CLT's value:** 15 minutes. Our proposal, to confirm with CLT.

### SHF-41 · Outside scheduling hours
*Must · Works · Protect*

**What it must do:** When a request is sent while the scheduling team is closed, Levv does not wait for the morning. It sends the shift straight to the site's usual supplier (SUPP-42) and reminds it as SHF-50 says. The requester sees who was asked and when it is filled. When the team opens, the Scheduling page shows what came in overnight and what happened to each. Example: "2:10 am, Kipling House, 7:00 to 15:00. Northline Staffing offered a person at 2:24 am. Filled."
- **Who sees it:** Supervisors, scheduling team, suppliers
- **Depends on:** POL-22, SHF-15, SHF-35, SHF-50, PPL-32
- **Screen:** Screen 03
- **In the product today:** Missing
- **CLT's value:** Closed about 10 pm to 7 am, to 9 am at weekends. Today programs are meant to phone the agencies themselves; many email, and the email is read after the shift has started.

### SHF-16 · Change or cancel
*Must · Works · Can show*

**What it must do:** Before it is filled: change or cancel freely. After: a cancel tells the supplier and the worker at once, with the reason. Each cancel is counted, with how long before the start it was made.
- **Who sees it:** Supervisors, scheduling team, supplier, worker
- **Depends on:** CUS-10, SHF-07
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** Cancel only.
- **Left for after 14 Jan:** Changing a shift that is already filled, and counting cancels.

### SHF-24 · A person drops out or does not arrive
*Must · Works · Can show*

**What it must do:** The supplier takes its person off a shift: the shift is Open again at once and goes back out. The supervisor marks "Did not arrive": the same, if there is time left. Both are counted against the supplier. A shift still Open at its start becomes Not filled. The scheduling team is told when it goes At risk, not when it is too late.
- **Who sees it:** Supervisor, scheduling team, supplier
- **Depends on:** SHF-07, RPT-14
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** The agency takes its person off and the shift goes back out.
- **Left for after 14 Jan:** "Did not arrive", and counting both against the agency.

## 5. Nova, and CLT's other systems

### NOVA-18 · Ask Nova about a worker or a shift
*Must · Staged*

**What it must do:** Anyone at the company can ask Nova about a worker or a shift in plain words and get the answer from the records, with where it came from, within what they are allowed to see. Examples: "Who is available tonight?" "Whose shifts end by 15:00?" "Has Dana been to Kipling House before?" "Is Dana oriented to Kipling House?" "Is Dana medication trained?" "Who covered Lawrence Court last night?" "Who is available" is answered with the same fixed rules as SHF-36.
- **Who sees it:** Scheduling team, supervisors
- **Depends on:** NOVA-06, WKR-26, WKR-27, SOC-01
- **Screen:** Screen 20
- **In the product today:** Missing
- **How on 14 Jan:** A set of prepared questions, each answered from the real sample records.
- **CLT's value:** The three questions CLT's scheduling lead asked on 22 Dec, plus who is available and whose shift is ending.
- **Left for after 14 Jan:** Nova answering any question.

### NOVA-01 · What Nova may do on its own
*Must · Set up by us*

**What it must do:** Three levels, set by an admin for each kind of activity. Tell: Nova flags, answers and researches. Prepare: Nova fills or drafts and a person confirms. Do: Nova does it and reports, for routine chasing and for closing a record once every rule is met. Nova can never approve, accept, publish rates, change a status outside the Record life tab, or see more than the person it is helping. An admin can switch any "Do" activity back to "Prepare". Every action records what Nova did, what it was based on and who confirmed.
- **Who sees it:** Admins set it. Everyone sees "Done by Nova" in History.
- **Depends on:** SOC-09, POL-17, POL-19
- **In the product today:** Nova button on most pages; digital worker steps in the workflow builder
- **How on 14 Jan:** Nova only tells and prepares. It does nothing by itself.
- **CLT's value:** As you told CLT: Nova gives information and guides, and does not act unless asked.
- **Left for after 14 Jan:** The admin's levels screen.

### INT-23 · Time and scheduling system
*Must · Staged*

**What it must do:** Four feeds, each by connection or as a file (INT-06). In: the company's own staff who can cover shifts, with their schedules, their hours in the pay period and approved time off (WKR-25, WKR-31). In: the approved start and end of each shift worked by supplier staff (SHF-27). Out: a Filled shift, so the person shows on the site's schedule. In, where the company wants shifts to keep starting in the time system: open shifts, which become requests in Levv. The first system is ADP Workforce Manager. The two feeds that bring hours in are Must. Shifts out and open shifts in are Should.
- **Who sees it:** Administrators
- **Depends on:** INT-01 to 06, SHF-27
- **Screen:** Screen 04
- **In the product today:** Missing
- **How on 14 Jan:** Sample files stand in for all four feeds. "Sent to Workforce Manager" shows on a filled shift; nothing is sent.
- **CLT's value:** Workforce Manager. What it lets another system read and write is not confirmed. Mark to check; CLT to say who knows.
- **Left for after 14 Jan:** The real feeds. Start with the two that bring hours in.

### INT-24 · Text messages
*Should · Staged*

**What it must do:** Open, filled and cancelled shifts can go by text message, with a link, to supplier contacts and workers who gave a mobile number and agreed to it.
- **Who sees it:** Supplier contacts, workers
- **Depends on:** SHF-19, PRV-08
- **In the product today:** Missing
- **How on 14 Jan:** The text message is shown on screen. Nothing is sent.
- **Left for after 14 Jan:** A provider, and real text messages.

## 6. Fixed moves: what Levv does by itself

### LIFE-59 · Shift: New to Open
*Fixed · Works · Protect*

**What it must do:** When: A supervisor or scheduler sends a request. Levv then: Creates one shift for each person asked for. Tells the scheduling team (SHF-47). Starts the workflow that runs on this event (WFL-37): in scheduling hours the shift waits for a scheduler; outside them it goes to the site's usual supplier (SHF-41). Event: Shift request submitted. Waits for a workflow: Yes: who is asked. No approval unless a rule asks (SHF-14).

### LIFE-60 · Shift: Open to Filled
*Fixed · Works · Protect*

**What it must do:** When: One of the company's own staff is assigned; or accepts an offer made to them alone; or, after an offer to all, is assigned by the scheduling team from those who said yes; or a supplier offers a person and every check passes (SHF-21). A yes on an offer to all does not by itself fill the shift. Levv then: Tells the worker, the scheduling team and the requester (SHF-49). Tells everyone else who was asked, or who said yes, that it is gone. Event: Shift filled. Waits for a workflow: No.

### LIFE-61 · Shift: Filled to Open
*Fixed · Works · Can show*

**What it must do:** When: The person drops out or does not arrive. Levv then: Sends it back to the suppliers. Counts it against the supplier. Event: Shift reopened. Waits for a workflow: No.

### LIFE-62 · Shift: Open to Open
*Fixed · Works · Protect*

**What it must do:** When: A set time before the start, with nobody on it. Levv then: Sets At risk. Tells the scheduling team. Event: Shift at risk. Waits for a workflow: No.

### LIFE-63 · Shift: Open to Not filled
*Fixed · Works · Protect*

**What it must do:** When: The start time passes with nobody on it. Levv then: Tells the supervisor and the scheduling team. Event: Shift not filled. Waits for a workflow: No.

### LIFE-64 · Shift: Filled to Worked
*Fixed · Works · Protect*

**What it must do:** When: Hours arrive from the time system, or the supervisor confirms. Levv then: Adds the line to the person's timesheet. Flags a difference from the plan. Event: Shift worked. Waits for a workflow: No.

### LIFE-65 · Shift: Open or Filled to Cancelled
*Fixed · Works · Can show*

**What it must do:** When: The requester or the scheduling team cancels. Levv then: Tells the supplier and the worker, and anyone with an open offer. Keeps the reason. Event: Shift cancelled. Waits for a workflow: No.

### LIFE-67 · Shift: Open, back to the scheduling team
*Fixed · Works · Protect*

**What it must do:** When: The person asked declines, the time to answer runs out, or an offer to all ends with nobody. Levv then: Puts the shift back with the scheduling team and tells them what happened (SHF-48). Event: Shift back with the owner team. Waits for a workflow: No: it is a move inside the workflow that fills the shift (WFL-37).
