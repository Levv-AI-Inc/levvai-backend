"""Shift cover, run on the CLT pack's sample day (S01 group 2, "Request Process").

Each test names the rows it proves. The clock is held at 11:52 on Thu Jan 14,
2027 unless a test moves it.
"""

from datetime import datetime, timedelta

from django.core import mail

from apps.notifications.models import Notification
from apps.shifts.clock import run_due
from apps.shifts.models import Shift, ShiftOffer, SupplierRequest
from apps.tenancy.testing import DEMO_NOW, TORONTO, PackTestCase
from apps.workforce.models import ScheduleBlock

SUPERVISOR = "amara.okafor@clt.levvai.test"
SCHEDULER = "tom.becker@clt.levvai.test"
NORTHLINE = "rita.gomez@northline.levvai.test"


class TenantConfigTests(PackTestCase):
    def test_supervisor_sees_clts_words_and_her_menu(self):
        """CUS-13, CMP-16, PNL-7, HOME-12, SPL-14."""
        data = self.client_for(SUPERVISOR).get("/api/tenant/config").json()
        self.assertEqual(data["tenant"]["name"], "Community Living Toronto")
        self.assertEqual(data["tenant"]["skin"], "clt")
        self.assertEqual(data["terms"]["supplier"]["singular"], "Agency partner")
        self.assertEqual(data["viewer"]["role_name"], "Program supervisor")
        labels = [item["label"] for section in data["menu"] for item in section["items"]]
        self.assertEqual(labels, ["Home", "Requests", "Workers"])
        self.assertEqual(data["home_actions"], ["request_shift"])
        self.assertFalse(data["viewer"]["sees"]["rates"])

    def test_scheduler_menu_has_no_inbox_or_job_postings(self):
        """PNL-7, CMP-17: hidden because the parts are off."""
        data = self.client_for(SCHEDULER).get("/api/tenant/config").json()
        keys = [item["key"] for section in data["menu"] for item in section["items"]]
        self.assertEqual(keys, ["home", "shifts", "workers", "suppliers"])
        labels = [item["label"] for section in data["menu"] for item in section["items"]]
        self.assertIn("Scheduling", labels)
        self.assertIn("Agency partners", labels)

    def test_anonymous_gets_only_the_skin(self):
        from django_tenants.test.client import TenantClient

        data = TenantClient(self.tenant).get("/api/tenant/config").json()
        self.assertEqual(data["tenant"]["short_mark"], "CLT")
        self.assertNotIn("menu", data)

    def test_only_levvs_team_switches_a_part(self):
        """CMP-16."""
        admin = self.client_for("admin@clt.levvai.test")
        self.assertTrue(admin.get("/api/tenant/modules").json()["modules"])
        response = admin.patch("/api/tenant/modules", {"modules": {"job_postings": True}}, content_type="application/json")
        self.assertEqual(response.status_code, 403)
        staff = self.client_for("support@levvai.test")
        response = staff.patch("/api/tenant/modules", {"modules": {"shift_cover": False}}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        keys = [i["key"] for s in self.client_for(SCHEDULER).get("/api/tenant/config").json()["menu"] for i in s["items"]]
        self.assertNotIn("shifts", keys)


class VisibilityTests(PackTestCase):
    def test_supervisor_sees_only_her_sites_on_the_server(self):
        """SOC-01, SHF-08, PPL-11: Birchmount is not hers."""
        client = self.client_for(SUPERVISOR)
        data = client.get("/api/shifts").json()
        sites = {s["site"]["name"] for s in data["needs_someone"] + data["filled_today"]}
        self.assertTrue(sites)
        self.assertTrue(sites <= {"Kipling House", "Lawrence Court"})
        birchmount = self.shift(416)
        self.assertEqual(client.get(f"/api/shifts/{birchmount.id}").status_code, 403)

    def test_supervisor_never_gets_rates_hours_or_who_said_no(self):
        """SHF-17, SHF-49."""
        client = self.client_for(SUPERVISOR)
        filled = client.get(f"/api/shifts/{self.shift(409).id}").json()
        self.assertNotIn("rate", filled)
        self.assertNotIn("cost", filled)
        self.assertNotIn("offers", filled)
        self.assertNotIn("who_can_take", filled)
        asked = client.get(f"/api/shifts/{self.shift(413).id}").json()
        self.assertNotIn("Sam", asked["stand"]["text"])

    def test_supervisor_activity_never_names_who_was_asked_or_did_not_answer(self):
        """Rule 9, SHF-49: found by the Cowork run on 00413."""
        shift = self.shift(413)
        self.clock.advance(minutes=31)
        run_due()
        summaries = [a["summary"] for a in self.client_for(SUPERVISOR).get(f"/api/shifts/{shift.id}").json()["activity"]]
        self.assertFalse([line for line in summaries if "Sam Tran" in line], summaries)
        scheduler = [a["summary"] for a in self.client_for(SCHEDULER).get(f"/api/shifts/{shift.id}").json()["activity"]]
        self.assertTrue([line for line in scheduler if "Sam Tran" in line])

    def test_agency_never_sees_the_cost_centre_or_the_note(self):
        """SHF-19."""
        shift = self.shift(412)
        from apps.masterdata.models import Supplier
        from apps.shifts import services
        from apps.accounts.models import User

        services.send_to_suppliers(shift, [Supplier.objects.get(name="Northline Staffing")], by_user=User.objects.get(email=SCHEDULER))
        data = self.client_for(NORTHLINE).get(f"/api/supplier/shifts/{shift.id}").json()
        self.assertEqual(data["rate"], 38.0)
        for hidden in ("cost_center", "note", "requested_by", "reason"):
            self.assertNotIn(hidden, data)

    def test_agency_cannot_open_a_shift_not_sent_to_it(self):
        response = self.client_for(NORTHLINE).get(f"/api/supplier/shifts/{self.shift(414).id}")
        self.assertEqual(response.status_code, 403)

    def test_worker_cannot_reach_company_pages(self):
        client = self.client_for("grace.lee@mail.levvai.test")
        self.assertEqual(client.get("/api/shifts").status_code, 403)
        self.assertEqual(client.get("/api/workforce/workers").status_code, 403)
        self.assertEqual(client.get("/api/portal/me").status_code, 200)


class RequestTests(PackTestCase):
    def _request(self, client, **extra):
        site = self.ctx.sites["SITE-001"]
        role = next(iter(self.ctx.roles.values()))
        body = {"site_id": site.id, "role_id": role.id, "date": "2027-01-15", "start": "07:00", "end": "15:00", "reason": "sick_call"}
        body.update(extra)
        return client.post("/api/shifts", body, content_type="application/json")

    def test_request_in_scheduling_hours_waits_for_the_team(self):
        """SHF-10, SHF-34, SHF-35, SHF-47, LIFE-59."""
        client = self.client_for(SUPERVISOR)
        options = client.get("/api/shifts/request-options").json()
        self.assertEqual(options["primary_site_id"], self.ctx.sites["SITE-001"].id)
        self.assertEqual({s["name"] for s in options["sites"]}, {"Kipling House", "Lawrence Court"})
        self.assertEqual(options["sites"][0]["goes"]["text"], "Goes to the scheduling team.")
        response = self._request(client, count=2)
        self.assertEqual(response.status_code, 201, response.content)
        shifts = Shift.objects.filter(id__in=[s["id"] for s in response.json()["shifts"]])
        self.assertEqual(shifts.count(), 2)
        shift = shifts.first()
        self.assertEqual(shift.cost_center.code, "CC-1045")
        self.assertEqual([n.name for n in shift.needs.all()], ["Medication training"])
        self.assertEqual(shift.stage, Shift.STAGE_WITH_TEAM)
        self.assertFalse(SupplierRequest.objects.filter(shift__in=shifts).exists())
        told = Notification.objects.filter(event="shift.requested", record_id=str(shift.id))
        self.assertEqual(told.count(), 4)

    def test_request_for_another_site_is_refused(self):
        client = self.client_for(SUPERVISOR)
        response = self._request(client, site_id=self.ctx.sites["SITE-002"].id)
        self.assertEqual(response.status_code, 403)

    def test_request_at_night_goes_straight_to_the_usual_agency(self):
        """SHF-41, PPL-32, WFL-38."""
        night = datetime(2027, 1, 15, 2, 10, tzinfo=TORONTO)
        with self.at(night):
            client = self.client_for(SUPERVISOR)
            options = client.get("/api/shifts/request-options").json()
            kipling = next(s for s in options["sites"] if s["name"] == "Kipling House")
            self.assertEqual(kipling["goes"]["text"], "Scheduling is closed. Goes straight to Northline Staffing.")
            response = self._request(client, date="2027-01-15", start="07:00", end="15:00")
            self.assertEqual(response.status_code, 201, response.content)
            shift = Shift.objects.get(pk=response.json()["first_id"])
            self.assertTrue(shift.after_hours)
            self.assertEqual(shift.stage, Shift.STAGE_WITH_SUPPLIER)
            request = shift.supplier_requests.get()
            self.assertEqual(request.supplier.name, "Northline Staffing")
            self.assertIsNone(request.sent_by_user_id)
            self.assertTrue(Notification.objects.filter(event="supplier_request.sent", email=NORTHLINE).exists())

    def test_supervisor_cancels_her_request(self):
        """SHF-16, LIFE-65."""
        client = self.client_for(SUPERVISOR)
        shift = self.shift(412)
        response = client.post(f"/api/shifts/{shift.id}/cancel", {"reason": "Staff member came in"}, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], "cancelled")


class WhoCanTakeItTests(PackTestCase):
    def test_three_lists_follow_the_fixed_rules(self):
        """SHF-36, SHF-46, NOVA-17, WKR-31."""
        data = self.client_for(SCHEDULER).get(f"/api/shifts/{self.shift(412).id}").json()
        lists = data["who_can_take"]["lists"]
        floats = lists[0]
        self.assertEqual([c["name"] for c in floats["able"]], ["Dana Reyes", "Priya Nair"])
        dana = floats["able"][0]
        self.assertEqual((dana["hours_now"], dana["hours_after"], dana["contracted"]), (64.0, 72.0, 80.0))
        self.assertEqual(dana["site_shifts"], 12)
        self.assertIn("Dana Reyes is free, holds medication training, has worked 12 shifts at Kipling House", dana["nova"])
        reasons = {c["name"]: c["reasons"][0] for c in floats["unable"]}
        self.assertIn("Medication training expired", reasons["Sam Tran"])
        self.assertIn("Already on a shift", reasons["Nina Brooks"])
        self.assertEqual(reasons["Leo Martins"], "On approved time off")
        self.assertIn("Would pass contracted hours", reasons["Omar Haddad"])
        self.assertEqual(len(lists[1]["able"]), 10)
        aisha = next(c for c in lists[1]["able"] if c["name"] == "Aisha Khan")
        self.assertTrue(aisha["over_overtime"])
        self.assertEqual(data["who_can_take"]["offer_all_count"], 10)
        self.assertEqual(data["who_can_take"]["button"], "ask")
        suppliers = data["who_can_take"]["suppliers"]
        self.assertEqual(suppliers[0]["name"], "Northline Staffing")
        self.assertTrue(suppliers[0]["usual"])
        self.assertIn("Northline Staffing:", suppliers[0]["nova"])

    def test_far_away_shift_reads_assign(self):
        """SHF-13: more than 14 days away."""
        data = self.client_for(SCHEDULER).get(f"/api/shifts/{self.shift(415).id}").json()
        self.assertEqual(data["who_can_take"]["button"], "assign")


class OwnStaffTests(PackTestCase):
    def test_ask_and_accept_fills_the_shift(self):
        """SHF-13, SHF-37, SHF-45, SHF-39, SHF-49, LIFE-60."""
        scheduler = self.client_for(SCHEDULER)
        shift = self.shift(412)
        dana = self.worker("Dana Reyes")
        response = scheduler.post(f"/api/shifts/{shift.id}/ask", {"worker_id": dana.id}, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["stand"]["key"], "asked")
        self.assertEqual(response.json()["stand"]["time_left"], 30)

        portal = self.client_for("dana.reyes@staff.clt.levvai.test")
        me = portal.get("/api/portal/me").json()
        self.assertEqual(me["menu"], ["home", "offers", "shifts", "details"])
        offer = me["offers"][0]
        self.assertEqual(offer["site"]["name"], "Kipling House")
        answer = portal.post(f"/api/portal/offers/{offer['id']}/answer", {"accept": True}, content_type="application/json").json()
        self.assertEqual(answer["result"], "booked")

        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.STATUS_FILLED)
        self.assertEqual(shift.filled_worker, dana)
        self.assertIsNone(shift.rate)
        self.assertTrue(ScheduleBlock.objects.filter(shift_id=shift.id, worker=dana).exists())
        events = set(Notification.objects.filter(record_id=str(shift.id)).values_list("event", flat=True))
        self.assertTrue({"shift.filled.worker", "shift.filled.team", "shift.filled.requester"} <= events)
        told = Notification.objects.get(event="shift.filled.requester", record_id=str(shift.id))
        self.assertIn("Dana Reyes", told.title)

    def test_decline_comes_back_to_the_team_and_nobody_else_is_asked(self):
        """SHF-48, LIFE-67."""
        scheduler = self.client_for(SCHEDULER)
        shift = self.shift(412)
        scheduler.post(f"/api/shifts/{shift.id}/ask", {"worker_id": self.worker("Priya Nair").id}, content_type="application/json")
        offer = shift.offers.get(answer=ShiftOffer.ANSWER_PENDING)
        data = scheduler.post(f"/api/shifts/{shift.id}/answer-by-phone", {"offer_id": offer.id, "accept": False}, content_type="application/json").json()
        self.assertEqual(data["stand"]["key"], "back")
        self.assertIn("Priya Nair declined", data["stand"]["text"])
        self.assertEqual(shift.offers.filter(answer=ShiftOffer.ANSWER_PENDING).count(), 0)
        floats = data["who_can_take"]["lists"][0]["able"]
        self.assertEqual(floats[-1]["name"], "Priya Nair")

    def test_no_answer_in_time_comes_back(self):
        """SHF-37: 30 minutes, then back with the team."""
        scheduler = self.client_for(SCHEDULER)
        shift = self.shift(412)
        scheduler.post(f"/api/shifts/{shift.id}/ask", {"worker_id": self.worker("Dana Reyes").id}, content_type="application/json")
        self.clock.advance(minutes=31)
        run_due()
        shift.refresh_from_db()
        self.assertEqual(shift.stage, Shift.STAGE_BACK_WITH_TEAM)
        self.assertEqual(shift.offers.get().answer, ShiftOffer.ANSWER_EXPIRED)

    def test_offer_to_all_needs_the_scheduler_to_pick(self):
        """SHF-38."""
        scheduler = self.client_for(SCHEDULER)
        shift = self.shift(412)
        scheduler.post(f"/api/shifts/{shift.id}/offer-all", content_type="application/json")
        self.assertEqual(shift.offers.filter(kind=ShiftOffer.KIND_ALL).count(), 10)
        ben = self.client_for("ben.carter@staff.clt.levvai.test")
        offer = ben.get("/api/portal/me").json()["offers"][0]
        answer = ben.post(f"/api/portal/offers/{offer['id']}/answer", {"accept": True}, content_type="application/json").json()
        self.assertEqual(answer["result"], "said_yes")
        self.assertIn("You are not booked yet", answer["message"])
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.STATUS_OPEN)
        self.assertTrue(Notification.objects.filter(event="offer.first_yes", record_id=str(shift.id)).exists())
        yes = shift.offers.get(answer=ShiftOffer.ANSWER_ACCEPTED)
        scheduler.post(f"/api/shifts/{shift.id}/assign-yes", {"offer_id": yes.id}, content_type="application/json")
        shift.refresh_from_db()
        self.assertEqual(shift.filled_worker.full_name, "Ben Carter")
        self.assertEqual(shift.offers.filter(answer=ShiftOffer.ANSWER_GONE).count(), 9)

    def test_assign_when_far_away_books_at_once(self):
        scheduler = self.client_for(SCHEDULER)
        shift = self.shift(415)
        scheduler.post(f"/api/shifts/{shift.id}/assign", {"worker_id": self.worker("Fatima Noor").id}, content_type="application/json")
        shift.refresh_from_db()
        self.assertEqual(shift.filled_via, Shift.FILLED_ASSIGNED)

    def test_a_changed_time_to_answer_changes_what_happens(self):
        """POL-22, POL-23: an administrator changes a value and the next shift follows it."""
        admin = self.client_for("admin@clt.levvai.test")
        response = admin.patch("/api/tenant/policies", {"values": {"routing.offer_one_minutes": 20}}, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        supervisor = self.client_for(SUPERVISOR)
        site = self.ctx.sites["SITE-001"]
        role = next(iter(self.ctx.roles.values()))
        new_id = supervisor.post("/api/shifts", {"site_id": site.id, "role_id": role.id, "date": "2027-01-19", "start": "07:00", "end": "15:00"}, content_type="application/json").json()["first_id"]
        data = self.client_for(SCHEDULER).post(f"/api/shifts/{new_id}/ask", {"worker_id": self.worker("Dana Reyes").id}, content_type="application/json").json()
        self.assertEqual(data["stand"]["time_left"], 20)


class AgencyTests(PackTestCase):
    def _send(self):
        shift = self.shift(412)
        from apps.masterdata.models import Supplier

        northline = Supplier.objects.get(name="Northline Staffing")
        self.client_for(SCHEDULER).post(f"/api/shifts/{shift.id}/send", {"supplier_ids": [northline.id]}, content_type="application/json")
        return shift

    def test_the_four_checks_and_the_first_valid_offer_fills(self):
        """SHF-15, SHF-19, SHF-20, SHF-21, SHF-22, SHF-31."""
        shift = self._send()
        rita = self.client_for(NORTHLINE)
        listing = rita.get("/api/supplier/shifts").json()
        self.assertEqual([s["number"] for s in listing["open"]], [shift.number])
        detail = rita.get(f"/api/supplier/shifts/{shift.id}").json()
        able = [c["name"] for c in detail["able"]]
        self.assertIn("Leah Morgan", able)
        self.assertNotIn("Grace Lee", able)  # booked 07:00 to 15:00 today
        busy = rita.post(f"/api/supplier/shifts/{shift.id}/offer", {"worker_id": self.worker("Grace Lee").id}, content_type="application/json").json()
        self.assertFalse(busy["result"]["filled"])
        failed = [c["key"] for c in busy["result"]["checks"] if not c["passed"]]
        self.assertEqual(failed, ["not_booked"])
        done = rita.post(f"/api/supplier/shifts/{shift.id}/offer", {"worker_id": self.worker("Leah Morgan").id}, content_type="application/json").json()
        self.assertTrue(done["result"]["filled"])
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.STATUS_FILLED)
        self.assertEqual(float(shift.rate), 38.0)
        self.assertEqual(float(shift.cost), 304.0)
        self.assertEqual(shift.supplier.name, "Northline Staffing")

    def test_an_agency_that_does_not_answer_is_reminded(self):
        """SHF-50: 15 minutes."""
        shift = self._send()
        self.clock.advance(minutes=16)
        run_due()
        request = shift.supplier_requests.get()
        self.assertIsNotNone(request.reminded_at)
        self.assertTrue(Notification.objects.filter(event="supplier_request.no_answer", record_id=str(shift.id)).exists())

    def test_agency_takes_its_person_off_and_the_shift_goes_back_out(self):
        """SHF-24, LIFE-61."""
        shift = self._send()
        rita = self.client_for(NORTHLINE)
        rita.post(f"/api/supplier/shifts/{shift.id}/offer", {"worker_id": self.worker("Leah Morgan").id}, content_type="application/json")
        rita.post(f"/api/supplier/shifts/{shift.id}/drop", {"reason": "Sick"}, content_type="application/json")
        shift.refresh_from_db()
        self.assertEqual(shift.status, Shift.STATUS_OPEN)
        self.assertEqual(shift.stage, Shift.STAGE_WITH_SUPPLIER)
        self.assertTrue(shift.supplier_requests.filter(dropped_at__isnull=False).exists())

    def test_overnight_strip_shows_what_came_in(self):
        """SHF-18, SHF-41."""
        data = self.client_for(SCHEDULER).get("/api/shifts").json()
        self.assertEqual(data["overnight"]["count"], 3)
        self.assertEqual(data["overnight"]["filled"], 3)
        self.assertEqual(data["counts"]["needs_you"], 3)
        self.assertEqual(data["counts"]["with_supplier"], 1)
        self.assertGreaterEqual(data["counts"]["filled_today"], 17)
