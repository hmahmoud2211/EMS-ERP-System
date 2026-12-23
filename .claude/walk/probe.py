"""Sends commands to the app's driver and prints what it says: probe.py '<command json>'...

Such as probe.py '{"action": "labels"}' '{"action": "go", "href": "/contracts"}'."""

import json
import sys
import time

from pilot import Pilot

pilot = Pilot()
for argument in sys.argv[1:]:
    command = json.loads(argument)
    action = command.pop("action")
    said = pilot.send(action, check=False, timeout=30, **command) or ""
    print(action, "->", said[:3000], flush=True)
    time.sleep(1.5)
