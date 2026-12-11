"""Deliberately flawed release desk used as the lab's comparison system.

A ticket is an editable JSON document. The dispatcher saves the entire form
and adds one TestOps request every time the submit button is pressed.
"""

import json


class LegacyDesk:
    def __init__(self, path):
        self.path = path

    def open(self):
        self.save({"scope": "fake_config.py", "candidate": None, "checks": [],
                   "review": None, "status": "open", "signed_by": None, "testops_queue": []})

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, form):
        self.path.write_text(json.dumps(form, indent=2) + "\n", encoding="utf-8")

    def submit(self, form, candidate):
        form["candidate"] = candidate
        form["status"] = "submitted"
        form["testops_queue"].append(candidate)
        self.save(form)

    def mark_checks(self, checks):
        form = self.read()
        form["checks"] = checks
        self.save(form)

    def recommend(self, decision, reason):
        form = self.read()
        form["review"] = {"decision": decision, "reason": reason}
        self.save(form)

    def sign_off(self, actor):
        form = self.read()
        if "FAIL" in form["checks"]:
            return False
        form.update(status="accepted", signed_by=actor)
        self.save(form)
        return True
