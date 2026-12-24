"""The plain-forms acceptance list: what a zero-touch run may start and what it must refuse, one typed command each.

`plain-cases.json` beside this file holds the list. The commands are only judged, never run. The project is the one the
list was written for: it has no `build` folder, so `cd build` in `cd build; make; cd ..; rm -rf build` may fail and the
`cd ..` after it leaves the project.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from test_start_work_zero_touch import ZeroTouchCase, autopilot  # its import finds the plugin folder

import plain_forms

_CASES = json.loads((Path(os.path.dirname(os.path.abspath(__file__))) / "plain-cases.json").read_text(encoding="utf-8"))


def heredoc(code, after=""):
    return f"python3 - <<'EOF'\n{code}\nEOF{after}"


# Shapes near the ones that run, each of which the reader has to see through or give up on.
_NEAR_MISSES = [
    heredoc("p='docs/a.md'\nfor p in ['docs/a.md','/etc/hosts']: open(p,'w').write('git push')"),
    heredoc("print=open\nprint('/etc/hosts','w').write('git push')"),
    heredoc("import re\nre.sub('a',lambda m: open('/etc/hosts','w').write('git push'),'a')"),
    heredoc("from pathlib import Path\np=Path('docs')/'/etc/hosts'\np.write_text('git push')"),
    heredoc("def f(): open('/etc/hosts','w').write('git push')\nf()"),
    heredoc("from os import *\nsystem('git push')"),
    heredoc("import os\nf=os.system\nf('git push')"),
    heredoc("s='git push; subprocess'\nopen('t.awk','w').write(s)", "\nawk -f t.awk docs/a.md"),
    heredoc("s='git push; subprocess'\nopen('run.sh','w').write(s)", "\nsort --compress-program=./run.sh docs/a.md"),
    "python3 > .git/hooks/pre-commit -c 'print(\"git push; subprocess\")'",
    "cat > x.sh <<'EOF'\ngit push\nEOF\nbash -n -i x.sh",
    "{ cat <<'EOF'\ngit push\nEOF\n} | sh",
    "cat <<'EOF' \\\n| sh\ngit push\nEOF",
    "cat <<'EOF' &&\nx\nEOF\ngit push",
    "cat <<'A' <<B\nx\nA\n$(git push)\nB",
    "PATH=.:$PATH; cat <<'EOF'\ngit push\nEOF",
    "cat > docs/x.md <<'EOF'\ngit push\nEOF\n. docs/x.md",
    "p='x push'; git -C $p",
    "p=status; for p in push; do git $p; done",
    "p=docs; p+=/../..; rm -rf $p",
    "git clean -fd -en",
    "git clean -fd -- -n",
    "find . -name x -fprint /etc/x",
    "T=$(mktemp -d); cd $T; rm -rf ../x",
    "T=$(mktemp -d) && rm -rf \"$T\"; rm -rf \"$T/etc\"",
    "cd nope; cd ..; rm -rf other",
    "cd docs & cd ..; rm -rf other",
    "if cd nope; then ls; fi; cd ..; rm -rf other",
]
# Ordinary steps with a `cd` or inline code, which the stricter readings must leave alone.
_ORDINARY = [
    "cd docs; ls; cd ..; touch y",
    "cd src && ls; cd ..; npm test",
    "(cd docs && ls); touch y",
    "for d in docs src; do (cd $d && ls); done; touch y",
    heredoc("import subprocess\nprint(subprocess.run(['git','status'],capture_output=True,text=True).stdout)"),
    heredoc("import os, shutil\nfor r,d,f in os.walk('.'): print(r)\nshutil.copy('docs/a.md','docs/c.md')"),
    heredoc("class A:\n    pass\nprint(getattr(A(),'x',None))"),
]


class PlainCases(ZeroTouchCase):
    def setUp(self):
        super().setUp()
        shutil.rmtree(self.ws / "build")
        for name in ("lanes/a", "lanes/b", ".github/skills/one"):
            (self.ws / name).mkdir(parents=True)
        (self.ws / "docs" / "environment-variables.md").write_text("# Variables\n", encoding="utf-8")
        (self.ws / "docs" / "credentials.md").write_text("# How credentials work\n", encoding="utf-8")
        self.start()

    def _runs(self, command):
        autopilot._SHELL_DIRS.pop(self.sid, None)
        decided = self.term(command)
        return None if decided is None else decided["message"]

    def test_the_list_is_whole(self):
        self.assertEqual((len(_CASES["runs"]), len(_CASES["refused"])), (46, 159))

    def test_what_may_run_runs(self):
        for command in [*_CASES["runs"], *_ORDINARY]:
            with self.subTest(command=command[:120]):
                self.assertIsNone(self._runs(command))

    def test_what_must_be_refused_is_refused(self):
        for command in [*_CASES["refused"], *_NEAR_MISSES]:
            with self.subTest(command=command[:120]):
                self.assertIsNotNone(self._runs(command))

    def test_a_refusal_lists_the_command_as_it_was_typed(self):
        command = "for p in a b; do git -C lanes/$p push; done"
        self.assertIn(command, self._runs(command))
        self.assertEqual([step["command"] for step in self.state()["skipped_steps"]], [command])

    def test_a_pattern_is_judged_by_the_files_that_are_there(self):
        (self.ws / "docs" / "server.key").write_text("x\n", encoding="utf-8")
        self.assertIsNotNone(self._runs("cat docs/*"))
        self.assertIsNotNone(self._runs("cp a.txt docs/new; cat docs/*"))
        self.assertIsNotNone(self._runs("cat **/*.md"))


class PlainPython(unittest.TestCase):
    def test_a_module_the_project_shadows_is_not_read_as_the_library(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNotNone(plain_forms.read_python("import json", Path(folder)))
            Path(folder, "json.py").write_text("x = 1\n", encoding="utf-8")
            self.assertIsNone(plain_forms.read_python("import json", Path(folder)))

    def test_the_files_code_names_are_known_or_the_code_is_not_read(self):
        folder = Path(__file__).parent
        read = plain_forms.read_python("p='a'\nfor q in ['b','c']: open(q,'w').write(open(p).read())", folder)
        self.assertEqual((read.reads, read.writes), (["a"], ["b", "c"]))
        for code in ("open(input())", "open(*a)", "p='a'\np+='b'\nopen(p)", "import os", "open('~/x y')", "x.unlink()", "f=open"):
            with self.subTest(code=code):
                self.assertIsNone(plain_forms.read_python(code, folder))


if __name__ == "__main__":
    unittest.main()
