"""Pictures of any screens, for looking at a design: look.py <lang-theme> <who|-> step...

A step is name=/href (opens it and takes a picture), press:<label> (press:~<start> for a label that
starts so), scroll:<y|end>, type:<label>|<text>, shot:<name>, nav:/href, back, relaunch, labels.
`who` signs that seeded account in first; `-` keeps whoever is signed in."""

import sys
import time

from pilot import Pilot
from walk import Walk

if __name__ == "__main__":
    which, who, *steps = sys.argv[1:]
    p = Pilot()
    w = Walk(p, *which.split("-"))
    if who != "-":
        w.start(who)
        w.sign_in(who)
    for step in steps:
        kind, _, rest = step.partition(":")
        if kind == "press":
            p.press({"starts": rest[1:]} if rest.startswith("~") else rest)
            time.sleep(1.2)
        elif kind == "scroll":
            p.scroll(rest)
            time.sleep(0.8)
        elif kind == "shot":
            w.shot(rest, 0.8)
        elif kind == "back":
            p.send("back")
            time.sleep(1)
        elif kind == "type":
            label, text = rest.split("|")
            p.type(label, text)
        elif kind == "relaunch":
            p.relaunch(10)
        elif kind == "labels":
            print(p.labels())
        elif kind == "nav":
            p.send("go", href=rest)
            time.sleep(1.5)
        else:
            name, _, href = step.partition("=")
            p.go(href)
            w.shot(name, 1)
    print(*w.files, sep="\n")
