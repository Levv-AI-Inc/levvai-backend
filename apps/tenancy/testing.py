"""A test tenant built from a tenant pack, with the clock held still.

Tests sign in through the real password login so the session is bound to the
tenant exactly as in production, then call the API with the tenant's host.
"""

from contextlib import contextmanager
from datetime import datetime, timedelta
from unittest import mock
from zoneinfo import ZoneInfo

from django.db import connection
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from apps.tenancy.packs import apply_config, drop_tenant, load_pack

TORONTO = ZoneInfo("America/Toronto")
# The demo: Thursday Jan 14, 2027 at 11:52, scheduling open.
DEMO_NOW = datetime(2027, 1, 14, 11, 52, tzinfo=TORONTO)


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, **delta):
        self.now += timedelta(**delta)


class PackTestCase(TenantTestCase):
    pack_name = "clt"
    anchor = DEMO_NOW

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.clock = Clock(cls.anchor)
        with mock.patch("django.utils.timezone.now", cls.clock):
            pack = load_pack(cls.pack_name)
            cls.pack = pack
            apply_config(pack)
            from apps.tenancy.seeding import seed_pack

            cls.ctx = seed_pack(pack, anchor=cls.anchor.isoformat())
        cls.password = cls.ctx.password

    @classmethod
    def tearDownClass(cls):
        drop_tenant(cls.tenant)
        cls.remove_allowed_test_domain()

    def setUp(self):
        super().setUp()
        self.clock = Clock(self.anchor)
        patcher = mock.patch("django.utils.timezone.now", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)
        connection.set_tenant(self.tenant)

    def client_for(self, email):
        client = TenantClient(self.tenant)
        response = client.post(
            "/auth/password/login-user",
            {"email": email, "password": self.password},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        return client

    @contextmanager
    def at(self, moment):
        previous = self.clock.now
        self.clock.now = moment
        try:
            yield
        finally:
            self.clock.now = previous

    def shift(self, number):
        from apps.shifts.models import Shift

        return Shift.objects.get(number=f"SH-{self.anchor.year}-{number:05d}")

    def worker(self, name):
        return self.ctx.workers[name]
