"""Clearing a new agency worker, and the Workers pages, on the CLT pack's
sample day (S01 groups 3 and 5, "Onboarding" and "Worker & Agency")."""

import re

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django_tenants.test.client import TenantClient

from apps.notifications.models import Notification
from apps.policies.models import WorkflowRequirement
from apps.tenancy.testing import PackTestCase
from apps.workforce.models import Worker

NORTHLINE = "rita.gomez@northline.levvai.test"
LAKESHORE = "owen.fraser@lakeshore.levvai.test"
SCHEDULER = "tom.becker@clt.levvai.test"
SUPERVISOR = "amara.okafor@clt.levvai.test"

NEW_WORKER = {
    "first_name": "Keisha",
    "last_name": "Morris",
    "date_of_birth": "1997-03-09",
    "email": "keisha.morris@mail.levvai.test",
    "mobile": "416-555-0188",
    "supplier_ref": "NS-4520",
}


class ClearToWorkTests(PackTestCase):
    def test_from_add_and_invite_to_cleared(self):
        """SHF-02, ONB-02, ONB-16 to ONB-21, SHF-04, WKR-28, WFL-40's steps."""
        rita = self.client_for(NORTHLINE)
        response = rita.post("/api/supplier/people", NEW_WORKER, content_type="application/json")
        self.assertEqual(response.status_code, 201, response.content)
        worker = Worker.objects.get(pk=response.json()["worker_id"])
        self.assertEqual((worker.status, worker.clear_status), ("onboarding", "onboarding"))
        invite_mail = next(m for m in mail.outbox if NEW_WORKER["email"] in m.to)
        token = re.search(r"/worker/join/(\S+)", invite_mail.body).group(1)

        anonymous = TenantClient(self.tenant)
        self.assertEqual(anonymous.get(f"/api/portal/join/{token}").json()["first_name"], "Keisha")
        wrong = anonymous.post(f"/api/portal/join/{token}", {"date_of_birth": "1990-01-01", "password": "Str0ng-Passw0rd!"}, content_type="application/json")
        self.assertEqual(wrong.status_code, 400)
        joined = anonymous.post(f"/api/portal/join/{token}", {"date_of_birth": NEW_WORKER["date_of_birth"], "password": "Str0ng-Passw0rd!"}, content_type="application/json")
        self.assertEqual(joined.status_code, 200, joined.content)

        me = anonymous.get("/api/portal/me").json()
        self.assertEqual(me["menu"], ["onboarding", "details"])
        tasks = anonymous.get("/api/portal/onboarding").json()["tasks"]
        self.assertEqual(len(tasks), 4)
        by_kind = {t["kind"]: t for t in tasks}
        anonymous.post(f"/api/portal/onboarding/{by_kind['details']['id']}", {"address": "12 Main St, Toronto"}, content_type="application/json")
        police = SimpleUploadedFile("police.pdf", b"%PDF-1.4 sample", content_type="application/pdf")
        anonymous.post(f"/api/portal/onboarding/{by_kind['document']['id']}", {"valid_until": "2028-01-31", "file": police})
        med = WorkflowRequirement.objects.get(code="MED")
        cert = SimpleUploadedFile("med.pdf", b"%PDF-1.4 sample", content_type="application/pdf")
        anonymous.post(f"/api/portal/onboarding/{by_kind['certificates']['id']}", {"requirement_id": med.id, "valid_until": "2027-12-31", "file": cert})
        anonymous.post(f"/api/portal/onboarding/{by_kind['agreement']['id']}", content_type="application/json")
        sent = anonymous.post("/api/portal/onboarding/submit", content_type="application/json").json()
        self.assertEqual(sent["stage"], "with_supplier")
        self.assertTrue(Notification.objects.filter(event="onboarding.submitted", record_id=str(worker.id)).exists())

        confirmed = rita.post(f"/api/supplier/people/{worker.id}/confirm", content_type="application/json").json()
        self.assertTrue(confirmed["result"]["passed"])
        worker.refresh_from_db()
        self.assertEqual(worker.onboarding_stage, Worker.STAGE_FINAL_YES)

        tom = self.client_for(SCHEDULER)
        record = tom.get(f"/api/workforce/workers/{worker.id}").json()
        self.assertTrue(record["can"]["final_yes"])
        self.assertNotIn("file_name", record["proofs"][0])  # results and dates, never documents
        tom.post(f"/api/workforce/workers/{worker.id}/final-yes", content_type="application/json")
        worker.refresh_from_db()
        self.assertEqual(worker.clear_status, Worker.CLEAR_CLEARED)
        self.assertEqual(str(worker.cleared_until), "2028-01-31")
        self.assertTrue(worker.hr_reference)
        self.assertTrue(Notification.objects.filter(event="worker.cleared.supplier", record_id=str(worker.id)).exists())
        self.assertEqual(anonymous.get("/api/portal/me").json()["menu"], ["home", "shifts", "proofs", "details"])

    def test_a_blocked_person_is_never_invited(self):
        """WKR-30, SHF-02: same name, date of birth and mobile as a Not cleared worker."""
        owen = self.client_for(LAKESHORE)
        before = Worker.objects.count()
        sent_before = len(mail.outbox)
        response = owen.post(
            "/api/supplier/people",
            {"first_name": "Paul", "last_name": "Dumont", "date_of_birth": "1990-04-12", "email": "p.dumont@example.test", "mobile": "(416) 555-0199"},
            content_type="application/json",
        )
        self.assertEqual(response.json(), {"result": "blocked", "message": "This person is not cleared to work here."})
        self.assertEqual(Worker.objects.count(), before)
        self.assertFalse([m for m in mail.outbox[sent_before:] if "p.dumont@example.test" in m.to])
        self.assertTrue(Notification.objects.filter(event="worker.blocked_add").exists())

    def test_the_same_person_through_a_second_agency_keeps_one_record(self):
        """WKR-30, WKR-03, SOC-11."""
        owen = self.client_for(LAKESHORE)
        leah = self.worker("Leah Morgan")
        response = owen.post(
            "/api/supplier/people",
            {"first_name": "Leah", "last_name": "Morgan", "date_of_birth": str(leah.date_of_birth), "email": "leah@other.test", "mobile": leah.mobile},
            content_type="application/json",
        ).json()
        self.assertEqual(response["result"], "joined")
        self.assertEqual(response["worker_id"], leah.id)

    def test_three_concerns_make_a_worker_not_cleared_everywhere(self):
        """WKR-29, LIFE-68."""
        supervisor = self.client_for(SUPERVISOR)
        mina = self.worker("Mina Park")
        for _ in range(3):
            supervisor.post(f"/api/workforce/workers/{mina.id}/concern", {"what_happened": "Late", "occurred_on": "2027-01-10"}, content_type="application/json")
        mina.refresh_from_db()
        self.assertEqual(mina.clear_status, Worker.CLEAR_NOT_CLEARED)
        rita = self.client_for(NORTHLINE)
        person = rita.get(f"/api/supplier/people/{mina.id}").json()
        self.assertEqual(person["clear_label"], "Not cleared")
        self.assertIsNone(person["clear"]["reason"])
        # Found by the Cowork run: the block check itself must not show to a supplier.
        self.assertNotIn("not_blocked", [c["key"] for c in person["clear"]["checks"]])


class WorkersPageTests(PackTestCase):
    def test_one_list_with_a_tab_for_each_type(self):
        """WKR-24, WKR-06."""
        data = self.client_for(SCHEDULER).get("/api/workforce/workers").json()
        tabs = {t["key"]: t["count"] for t in data["tabs"]}
        self.assertEqual(set(tabs), {"all", "float", "relief", "staff", "agency"})
        self.assertEqual(tabs["float"], 6)
        self.assertEqual(tabs["all"], sum(v for k, v in tabs.items() if k != "all"))
        grace = next(r for r in data["results"] if r["name"] == "Grace Lee")
        self.assertEqual((grace["type"]["name"], grace["works_for"], grace["clear_label"]), ("Agency worker", "Northline Staffing", "Cleared"))
        dana = next(r for r in data["results"] if r["name"] == "Dana Reyes")
        self.assertEqual(dana["works_for"], "Community Living Toronto")

    def test_a_supervisor_sees_no_hours_on_own_staff(self):
        """WKR-33."""
        dana = self.worker("Dana Reyes")
        scheduler = self.client_for(SCHEDULER).get(f"/api/workforce/workers/{dana.id}").json()
        self.assertEqual(scheduler["hours"]["so_far"], 64.0)
        supervisor = self.client_for(SUPERVISOR).get(f"/api/workforce/workers/{dana.id}").json()
        self.assertNotIn("hours", supervisor)

    def test_agency_sees_only_its_own_people(self):
        """SHF-43, PPL-29."""
        rows = self.client_for(NORTHLINE).get("/api/supplier/people").json()["results"]
        self.assertTrue(rows)
        self.assertEqual({r["works_for"] for r in rows}, {"Northline Staffing"})
        tara = self.worker("Tara Singh")
        self.assertEqual(self.client_for(NORTHLINE).get(f"/api/supplier/people/{tara.id}").status_code, 403)

    def test_agency_partner_record_with_its_agreement(self):
        """SUPP-17, SUPP-24 to SUPP-27, SUPP-35, SUPP-40, SUPP-42."""
        from apps.masterdata.models import Supplier

        northline = Supplier.objects.get(name="Northline Staffing")
        data = self.client_for(SCHEDULER).get(f"/api/workforce/suppliers/{northline.id}").json()
        line = data["agreements"][0]["lines"][0]
        self.assertEqual((line["role"], line["rate"]), ("Support worker", 38.0))
        self.assertIn({"site": "Kipling House", "rank": 1}, line["site_order"])
        self.assertEqual(data["contacts"][0]["name"], "Rita Gomez")
        self.assertEqual(data["invoice_creator"], "The supplier creates it")
