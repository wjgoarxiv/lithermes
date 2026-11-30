"""A one-shot line is delivered to exactly one of several processes that ask for it at the same moment.

``goal_pipeline.take_result_line`` hands the last turn-end check result to the next turn, once. Two sessions in one
workspace can ask together. A claim made by deleting the file lets both win: macOS lets several callers read and delete
the same name, and a bare read followed by a delete never looked at who got there first. The claim has to be one
rename to a name only the caller knows.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

try:
    from .natural_routing_test_support import _ASSET_DIR
except ImportError:
    from natural_routing_test_support import _ASSET_DIR

import goal_pipeline as gp  # noqa: E402

PROCESSES = 3
ROUNDS = 40

CHILD = r"""
import json, sys, time
from pathlib import Path
asset_dir, workspace, name, rounds = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
sys.path.insert(0, asset_dir)
import goal_pipeline as gp
control = Path(workspace) / "control"
log = control / ("out-" + name + ".log")
for number in range(rounds):
    ready = control / ("ready-" + str(number))
    deadline = time.time() + 30
    while not ready.exists():
        if time.time() > deadline:
            sys.exit(3)
    line = gp.take_result_line(Path(workspace))
    with open(log, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(line) + "\n")
"""


class ClaimRace(unittest.TestCase):
    def test_one_process_wins_each_round(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            control = workspace / "control"
            control.mkdir()
            children = [
                subprocess.Popen(
                    [sys.executable, "-c", CHILD, str(_ASSET_DIR), str(workspace), f"c{index}", str(ROUNDS)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                )
                for index in range(PROCESSES)
            ]
            double, none = [], []
            try:
                for number in range(ROUNDS):
                    gp._write_json(gp.goal_dir(workspace) / "result.json", {"condition": f"round {number}", "check": "npm test", "exit": 1, "met": False})
                    (control / f"ready-{number}").write_text("go", encoding="utf-8")
                    deadline = time.time() + 30
                    while time.time() < deadline:
                        counts = [len((control / f"out-c{index}.log").read_text().splitlines()) if (control / f"out-c{index}.log").exists() else 0 for index in range(PROCESSES)]
                        if min(counts) > number:
                            break
                        time.sleep(0.001)
                    else:
                        self.fail(f"round {number}: a child never answered")
                    lines = [json.loads((control / f"out-c{index}.log").read_text().splitlines()[number]) for index in range(PROCESSES)]
                    winners = [line for line in lines if line]
                    if len(winners) > 1:
                        double.append(number)
                    elif not winners:
                        none.append(number)
            finally:
                for child in children:
                    try:
                        child.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        child.kill()
            errors = [child.stderr.read().decode("utf-8", "replace") for child in children if child.returncode]
            for child in children:
                child.stderr.close()
            self.assertFalse(errors, errors)
            self.assertEqual(double, [], f"rounds where more than one process delivered the line: {double}")
            self.assertEqual(none, [], f"rounds where nobody delivered it: {none}")

    def test_the_line_is_said_once_and_the_file_is_gone(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            path = gp.goal_dir(workspace) / "result.json"
            gp._write_json(path, {"condition": "c", "check": "npm test", "exit": 2, "met": False})
            self.assertEqual(gp.take_result_line(workspace), "Goal condition not met yet: `npm test` exited 2.")
            self.assertEqual(gp.take_result_line(workspace), "")
            self.assertFalse(path.exists())
            self.assertEqual([item.name for item in path.parent.iterdir()], [], "no claimed leftovers")

    def test_an_unreadable_result_is_dropped_and_says_nothing(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            path = gp.goal_dir(workspace) / "result.json"
            path.parent.mkdir(parents=True)
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(gp.take_result_line(workspace), "")
            self.assertEqual([item.name for item in path.parent.iterdir()], [])


if __name__ == "__main__":
    unittest.main()
