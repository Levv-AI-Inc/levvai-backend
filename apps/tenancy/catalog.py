"""The parts of Levv a tenant can switch on, and the product's own words.

Everything here is product-level and the same for every company. A tenant
chooses from it through its pack (``tenants/<pack>/tenant.toml``): which
modules are on, which words replace the defaults, and which menu items each
access role sees. Code always uses the keys below, never a tenant's words.
"""

# CMP-16. Each module: what it adds, the term key a tenant renames it with,
# and what it adds in Settings.
MODULES = {
    "shift_cover": {
        "name": "Shift cover",
        "adds": "Request a shift, the Shifts page, offers to own staff and to suppliers.",
        "settings": "Shift rules in Compliance policies.",
        "term": "shifts_module",
    },
    "onboarding": {
        "name": "Onboarding",
        "adds": "Clearing a supplier's new worker: tasks, proofs and the clear-to-work check.",
        "settings": "Requirements, and Clear-to-work rules in Compliance policies.",
        "term": "onboarding",
    },
    "supplier_invoices": {
        "name": "Supplier invoices",
        "adds": "Suppliers create their invoice in Levv from the shifts their people worked.",
        "settings": "Invoice rules in Compliance policies.",
        "term": "invoices_page",
    },
    "supplier_portal": {
        "name": "Supplier portal",
        "adds": "Each supplier signs in to its own Levv.",
        "settings": "Contact access on each supplier.",
        "term": "supplier_portal",
    },
    "worker_pages": {
        "name": "Worker pages",
        "adds": "Each worker signs in to the worker portal.",
        "settings": "",
        "term": "worker_portal",
    },
    "nova": {
        "name": "Nova",
        "adds": "Nova explains and suggests on every page.",
        "settings": "Nova's limits in Compliance policies.",
        "term": "",
    },
    "job_postings": {
        "name": "Job postings and work orders",
        "adds": "Job postings, candidates and work orders.",
        "settings": "Job posting workflows and rate rules.",
        "term": "",
    },
    "sows": {
        "name": "Statements of work",
        "adds": "SOWs, milestones and their approval.",
        "settings": "SOW workflows.",
        "term": "",
    },
    "timesheets": {
        "name": "Timesheets and expenses",
        "adds": "Workers and suppliers enter time and expenses.",
        "settings": "Timesheet workflows.",
        "term": "",
    },
    "fieldglass": {
        "name": "On top of SAP Fieldglass",
        "adds": "Records that live in Fieldglass arrive in Levv and stay in step.",
        "settings": "The Fieldglass connection.",
        "term": "",
    },
}

# CUS-13. Built-in words a tenant may replace. (singular, plural)
DEFAULT_TERMS = {
    "supplier": ("Supplier", "Suppliers"),
    "hiring_manager": ("Hiring manager", "Hiring managers"),
    "program_office": ("Program office", "Program office"),
    "onboarding": ("Onboarding", "Onboarding"),
    "worker": ("Worker", "Workers"),
    "shift": ("Shift", "Shifts"),
    "shifts_page": ("Shifts", "Shifts"),
    "shifts_module": ("Shift cover", "Shift cover"),
    "invoices_page": ("Invoices", "Invoices"),
    "supplier_portal": ("Supplier portal", "Supplier portal"),
    "worker_portal": ("Worker portal", "Worker portal"),
    "request_shift": ("Request a shift", "Request a shift"),
    "clear_to_work": ("Clear to work", "Clear to work"),
}

# PNL-7. Every menu item the product knows. ``modules``: the item shows when
# any of them is on (empty means always). ``label_term``: the word it shows.
MENU_ITEMS = {
    "home": {"section": "", "label": "Home", "href": "/home", "icon": "home", "modules": []},
    "inbox": {
        "section": "",
        "label": "Inbox",
        "href": "/inbox",
        "icon": "inbox",
        "modules": ["job_postings", "sows", "timesheets"],
    },
    "shifts": {
        "section": "shift_cover",
        "label_term": "shifts_page",
        "href": "/shifts",
        "icon": "calendar",
        "modules": ["shift_cover"],
    },
    "job_postings": {
        "section": "contingent",
        "label": "Job postings",
        "href": "/cw/job-postings",
        "icon": "briefcase",
        "modules": ["job_postings"],
    },
    "work_orders": {
        "section": "contingent",
        "label": "Work orders",
        "href": "/cw/work-orders",
        "icon": "file",
        "modules": ["job_postings"],
    },
    "sows": {"section": "services", "label": "Statements of work", "href": "/services/sow", "icon": "file", "modules": ["sows"]},
    "workers": {"section": "people", "label_term": "worker", "plural": True, "href": "/workers/workers", "icon": "users", "modules": []},
    "suppliers": {"section": "people", "label_term": "supplier", "plural": True, "href": "/suppliers", "icon": "building", "modules": []},
    "timesheets": {"section": "people", "label": "Timesheets", "href": "/workers/timesheets", "icon": "clock", "modules": ["timesheets"]},
    "expenses": {"section": "people", "label": "Expenses", "href": "/workers/expenses", "icon": "receipt", "modules": ["timesheets"]},
    "invoices": {
        "section": "finance",
        "label_term": "invoices_page",
        "href": "/payments/invoices",
        "icon": "invoice",
        "modules": ["supplier_invoices", "timesheets", "sows"],
    },
    "settings": {"section": "more", "label": "Settings", "href": "/admin", "icon": "settings", "modules": []},
    # The supplier's own Levv (SPL-02).
    "supplier_open_shifts": {
        "section": "shift_cover",
        "label": "Open shifts",
        "href": "/supplier/shifts",
        "icon": "calendar",
        "modules": ["shift_cover"],
    },
    "supplier_my_shifts": {
        "section": "shift_cover",
        "label": "My shifts",
        "href": "/supplier/shifts/mine",
        "icon": "check",
        "modules": ["shift_cover"],
    },
    "supplier_people": {
        "section": "people",
        "label": "My people",
        "href": "/supplier/people",
        "icon": "users",
        "modules": ["shift_cover", "onboarding"],
    },
}

MENU_SECTIONS = {
    "": "",
    "shift_cover": "Shift cover",
    "contingent": "Contingent workforce",
    "services": "Services",
    "people": "People",
    "finance": "Finance",
    "more": "More",
}

# PPL-08. The kinds of record a role's permissions speak about, the scopes a
# role can cover and the actions it can take.
RESOURCES = ["shifts", "workers", "suppliers", "invoices", "users", "settings"]
SCOPES = ["none", "own", "supplier", "sites", "all"]
ACTIONS = ["view", "create", "change", "decide", "close"]
# Field groups a role may or may not see (SHF-08, SHF-49, WKR-33).
FIELD_GROUPS = ["rates", "hours", "answers", "documents"]

# Which side of Levv a membership role signs in to (SPL-14).
SIDE_COMPANY = "company"
SIDE_SUPPLIER = "supplier"
SIDE_WORKER = "worker"
