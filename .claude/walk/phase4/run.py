"""The Phase 4 gate's walk-through, Workflow A steps 1 to 7:

    python3 .claude/walk/phase4/run.py en-light en-dark ar-light ar-dark

PARTS=engineer,manager,... runs some parts only; each part skips what its pass has done already.
Everything is synthetic. Kept as the example a later gate's walk follows."""

import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import WORK  # noqa: E402
from pilot import Pilot  # noqa: E402
from walk import ORDER, F, T, Walk  # noqa: E402

CAIRO = ZoneInfo("Africa/Cairo")
ENGINEER, MANAGER, GM = "sales.engineer", "sales.manager", "general.manager"
PARTS = ("engineer", "manager", "customer", "convert", "contract", "signed", "importer")
HEADS = ["customer_ref", "kind", "name_en", "name_ar", "segment", "city",
         "contact_name", "contact_job_title", "contact_email"]


class Gate(Walk):
    def run(self, parts=PARTS):
        assert self.name in ORDER, self.name
        self.today = datetime.now(CAIRO).date()
        self.enroll(GM)
        self.start(MANAGER, ENGINEER, GM)
        self.lead = json.loads((WORK / "leads.json").read_text())[self.name]
        for part in parts:
            getattr(self, part)()
        self.sheets()

    def mine(self, who, path):
        """The quotations or contracts of this pass's customer."""
        items = self.ask(who, "GET", f"{path}?limit=50")["items"]
        return [item for item in items if item["customer"]["id"] == self.state()["customer"]]

    def decide(self, kind, who=MANAGER):
        p = self.p
        tasks = self.ask(who, "GET", "/approval-tasks?status=pending&limit=50")["items"]
        task = next(t for t in tasks if kind in json.dumps(t["instance"]))
        p.go(f"/requests/tasks/{task['id']}")
        time.sleep(2.5)
        self.shot(f"decide-{kind.split('.')[-1]}")
        # The first opens the sheet; its own button is the first of the two.
        p.press(T("approvals.actions.approve"))
        time.sleep(1.5)
        p.press(T("approvals.actions.approve"), nth=0)
        time.sleep(4)

    def engineer(self):
        """A1 to A3: the lead qualified, the quotation priced in the app, and sent for approval."""
        p = self.p
        self.sign_in(ENGINEER)
        self.shot("home")
        p.scroll(480)
        self.shot("home-figures")
        p.scroll(0)
        if self.ask(ENGINEER, "GET", f"/leads/{self.lead}")["status"] != "qualified":
            p.go(f"/crm/leads/{self.lead}")
            time.sleep(1.5)
            self.shot("lead")
            p.press(T("crm.leads.actions.qualify"))
            time.sleep(2)
            self.shot("qualify")
            p.press(T("crm.leads.actions.qualify"))
            time.sleep(4)
        lead = self.ask(ENGINEER, "GET", f"/leads/{self.lead}")
        customer, opportunity = lead["customer"], lead["opportunity"]
        self.keep(customer=customer["id"], opportunity=opportunity["id"])
        p.go(f"/crm/opportunities/{opportunity['id']}")
        time.sleep(2)
        self.shot("opportunity")
        if not self.mine(ENGINEER, "/quotations"):
            p.go("/sales/new")
            time.sleep(2)
            p.type(F("sales.fields.title"), self.say("Synthetic BMS for the clinic", "نظام إدارة مبنى تجريبي للعيادة"))
            self.choose("sales.fields.customer", customer.get("name_en") or customer.get("name_ar"))
            self.choose("sales.fields.opportunity", opportunity.get("title"))
            self.day("sales.fields.validUntil", self.today + timedelta(days=30))
            self.choose("sales.fields.currency", "EGP")
            self.shot("quotation-form")
            p.press(T("actions.save"))
            time.sleep(4)
        [quotation] = self.mine(ENGINEER, "/quotations")
        self.keep(quotation=quotation["id"])
        q, screen = f"/quotations/{quotation['id']}", f"/sales/{quotation['id']}"
        if not self.ask(ENGINEER, "GET", q)["revision"]["sections"]:
            p.go(f"{screen}/sections/new")
            time.sleep(1.5)
            p.type(F("sales.sections.fields.title"), self.say("Synthetic controls", "تحكم تجريبي"))
            p.press(T("actions.save"))
            time.sleep(3)
        [section] = self.ask(ENGINEER, "GET", q)["revision"]["sections"]
        if not section["lines"]:
            p.go(f"{screen}/lines/new?sectionId={section['id']}")
            time.sleep(1.5)
            required = lambda key: T("forms.requiredLabel", label=self.text(key))  # noqa: E731
            p.type(required("sales.lines.fields.description"), self.say("Synthetic BMS controller", "وحدة تحكم تجريبية لإدارة المبنى"))
            p.type(required("sales.lines.fields.quantity"), "10")
            p.type(required("sales.lines.fields.unit"), self.say("pcs", "قطعة"))
            p.type({"starts": self.text("sales.lines.fields.unitPrice")}, "1500")
            p.type({"starts": self.text("sales.lines.fields.unitCost")}, "900")
            time.sleep(1)
            self.shot("line")
            p.press(T("actions.save"))
            time.sleep(3)
        assert self.ask(ENGINEER, "GET", q)["revision"]["sections"][0]["lines"], "the line was saved"
        p.go(screen)
        time.sleep(2)
        self.shot("quotation")
        p.scroll()
        self.shot("quotation-figures")
        p.press(T("approvals.records.send"))
        time.sleep(4)
        p.scroll(0)
        self.shot("quotation-in-review")
        assert self.ask(ENGINEER, "GET", q)["status"] == "in_review"
        self.out()

    def manager(self):
        """A4: the sales manager, the engineer's direct manager, approves it."""
        p = self.p
        self.sign_in(MANAGER)
        p.go("/notifications")
        time.sleep(2)
        self.shot("notifications")
        q = f"/quotations/{self.state()['quotation']}"
        if self.ask(MANAGER, "GET", q)["status"] == "in_review":
            self.decide("sales.quotation")
        assert self.ask(MANAGER, "GET", q)["status"] == "approved"
        self.out()

    def customer(self):
        """A5 and A6: sent and accepted, and the opportunity won."""
        p = self.p
        self.sign_in(ENGINEER)
        q = self.state()["quotation"]
        screen = f"/sales/{q}"
        status = lambda: self.ask(ENGINEER, "GET", f"/quotations/{q}")["status"]  # noqa: E731
        if status() == "approved":
            p.go(screen)
            time.sleep(2)
            self.shot("approved")
            p.press(T("sales.actions.send"))
            time.sleep(2)
            self.shot("record-sent")
            p.press(T("sales.actions.send"))
            self.confirm_it_is_me(ENGINEER)
            time.sleep(2)
        if status() == "sent":
            p.go(screen)
            time.sleep(2)
            p.press(T("sales.actions.accept"))
            time.sleep(2)
            self.shot("record-accepted")
            p.press(T("sales.actions.accept"))
            self.confirm_it_is_me(ENGINEER)
            time.sleep(2)
        assert status() == "accepted"
        p.go(screen)
        time.sleep(2)
        self.shot("accepted")
        o = self.state()["opportunity"]
        if self.ask(ENGINEER, "GET", f"/opportunities/{o}")["stage"]["outcome"] != "won":
            p.go(f"/crm/opportunities/{o}/move")
            time.sleep(2)
            p.press(self.say("Won", "فوز"))
            time.sleep(1)
            self.shot("won")
            p.press(T("crm.opportunities.move"))
            time.sleep(3)
        p.go(screen)
        time.sleep(2)
        self.shot("no-contract-offer")
        self.out()

    def convert(self):
        """A6: the sales manager makes it into a contract, which they manage (PERMISSIONS §6.3)."""
        p = self.p
        self.sign_in(MANAGER)
        if not self.mine(MANAGER, "/contracts"):
            p.go(f"/sales/{self.state()['quotation']}")
            time.sleep(2)
            self.shot("contract-offer")
            p.press(T("contracts.actions.make"))
            time.sleep(2.5)
            p.type(F("contracts.fields.title"), self.say("Synthetic clinic BMS contract", "عقد نظام إدارة المبنى التجريبي للعيادة"))
            self.choose("contracts.fields.owner", self.say("Synthetic Sales Manager", "مدير مبيعات تجريبي"))
            self.day("contracts.fields.startsOn", self.today)
            self.day("contracts.fields.endsOn", self.today + timedelta(days=365))
            self.shot("make-contract")
            p.press(T("actions.save"))
            time.sleep(4)
        [contract] = self.mine(MANAGER, "/contracts")
        self.keep(contract=contract["id"])
        c = f"/contracts/{contract['id']}"
        if not self.ask(MANAGER, "GET", c)["milestones"]:
            for title, amount in ((self.say("Synthetic delivery", "توريد تجريبي"), "6000"),
                                  (self.say("Synthetic handover", "تسليم تجريبي"), "9000")):
                p.go(f"{c}/milestones/new")
                time.sleep(1.5)
                p.type(F("contracts.milestones.fields.title"), title)
                p.type({"starts": self.text("contracts.milestones.fields.amountIn").split("{")[0]}, amount)
                if amount == "9000":
                    self.shot("milestone")
                p.press(T("actions.save"))
                time.sleep(3)
        if self.ask(MANAGER, "GET", c)["status"] == "draft":
            p.go(c)
            time.sleep(2)
            self.shot("contract")
            p.scroll()
            self.shot("contract-milestones")
            p.scroll(0)
            p.press(T("approvals.records.send"))
            time.sleep(4)
            self.shot("contract-in-review")
        assert self.ask(MANAGER, "GET", c)["status"] == "in_review"
        self.out()

    def contract(self):
        """A7: approved by the general manager, the sales manager's direct manager."""
        self.sign_in(GM)
        c = f"/contracts/{self.state()['contract']}"
        if self.ask(GM, "GET", c)["status"] == "in_review":
            self.decide("contracts.contract", GM)
        assert self.ask(GM, "GET", c)["status"] == "approved"
        self.out()

    def signed(self):
        """A7: signed, as the sales manager records it; then what the engineer sees."""
        p = self.p
        self.sign_in(MANAGER)
        c = f"/contracts/{self.state()['contract']}"
        if self.ask(MANAGER, "GET", c)["status"] == "approved":
            p.go(c)
            time.sleep(2)
            p.press(T("contracts.actions.sign"))
            time.sleep(2)
            self.shot("sign")
            p.press(T("contracts.actions.sign"))
            self.confirm_it_is_me(MANAGER)
            time.sleep(2)
        assert self.ask(MANAGER, "GET", c)["status"] == "active"
        p.go(c)
        time.sleep(2)
        self.shot("signed")
        p.go("/contracts")
        time.sleep(2)
        self.shot("contracts")
        self.out()
        self.retake()

    def retake(self):
        """The engineer's Home, and the contract they aren't in charge of (also after a fix)."""
        p = self.p
        self.sign_in(ENGINEER)
        p.go(f"/contracts/{self.state()['contract']}")
        time.sleep(2)
        self.shot("engineer-sees-contract")
        p.go("/home")
        time.sleep(2)
        p.scroll(480)
        self.shot("home-after")
        self.out()

    def import_file(self, name, rows):
        text = "\r\n".join(",".join(row) for row in [HEADS, *rows])
        self.p.file(name, text.encode("utf-8-sig"))
        self.p.press(T("files.addTo", label=self.text("imports.file")))
        time.sleep(4)
        self.p.idle()

    def importer(self):
        """P4-11: customers and their contacts from a file, first with problems."""
        p = self.p
        self.sign_in(MANAGER)
        tag = f"{self.name}-{int(time.time()) % 10000}"
        p.go("/crm/customers/import")
        time.sleep(2)
        self.shot("import")
        rows = [
            [f"C1-{tag}", "company", f"Synthetic Imported Plant {tag[-4:]}", "", "Synthetic industry",
             "Cairo", "Synthetic Buyer One", "Buyer", f"one.{tag}@plant.example"],
            [f"C1-{tag}", "", "", "", "", "", "Synthetic Buyer Two", "Engineer", f"two.{tag}@plant.example"],
            [f"C2-{tag}", "company", "", f"مصنع مستورد تجريبي {tag[-4:]}", "Synthetic buildings",
             "Giza", "مشتري تجريبي", "", f"three.{tag}@plant.example"],
        ]
        wrong = [list(row) for row in rows]
        wrong[0][4], wrong[1][5], wrong[2][3] = "Synthetic nowhere", "Alexandria", ""
        self.import_file("synthetic-customers.csv", wrong)
        p.scroll()
        self.shot("import-problems")
        p.press(T("files.remove", name="synthetic-customers.csv"))
        time.sleep(1.5)
        self.import_file("synthetic-customers.csv", rows)
        p.scroll()
        self.shot("import-ready")
        p.press(T("imports.run"))
        time.sleep(5)
        self.shot("imported")
        self.out()


if __name__ == "__main__":
    pilot, parts = Pilot(), os.environ.get("PARTS")
    for which in sys.argv[1:]:
        Gate(pilot, *which.split("-")).run(*([parts.split(",")] if parts else []))
