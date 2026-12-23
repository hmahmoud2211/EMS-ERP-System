"""A fresh lead for one pass, when it has to start again: newlead.py <pass> <company>"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import WORK, call, password  # noqa: E402
from scenario import lead_for  # noqa: E402

name, company = sys.argv[1], sys.argv[2]
status, answer = call("POST", "/auth/login", {"identifier": "sales.engineer@ems-demo.example",
                                              "password": password("sales.engineer")})
assert status == 200, answer
token = answer["access_token"]
status, boot = call("GET", "/me/bootstrap", token=token)
org = boot["organizations"][0]["id"]
status, lead = call("POST", "/leads", lead_for(name, company, ".2"), token, org)
assert status < 300, lead
leads = json.loads((WORK / "leads.json").read_text())
leads[name] = lead["id"]
(WORK / "leads.json").write_text(json.dumps(leads))
print(leads)
