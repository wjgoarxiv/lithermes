"""B-GUARD-FULL: plain-looking read commands (docker ps/images, ps, find -newermt) pass the guard.

Dogfood 2026-12-13: a bench run's guard refused `docker ps`, `ps aux | grep` and
`find -newermt`, three commands that only look, and each refusal took a slot in
the held/parked list the user then had to answer.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

import autopilot_shell as sh  # noqa: E402


class PlainReadsCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(os.path.realpath(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def passes(self, command):
        kind = sh.classify(command, self.ws, self.ws).kind
        self.assertEqual(kind, "allow", f"should pass but got {kind!r}: {command}")

    def refused(self, command):
        kind = sh.classify(command, self.ws, self.ws).kind
        self.assertNotEqual(kind, "allow", f"should not pass but got {kind!r}: {command}")


class DockerListCommands(PlainReadsCase):
    """docker ps and docker images with listing flags pass; other verbs and operands are refused."""

    def test_docker_ps_bare(self):
        self.passes("docker ps")

    def test_docker_ps_all_flag(self):
        self.passes("docker ps -a")

    def test_docker_ps_format_flag(self):
        self.passes('docker ps --format "{{.Names}} {{.Status}}"')

    def test_docker_ps_filter_and_flags(self):
        self.passes("docker ps -a --filter name=bench --no-trunc")

    def test_docker_images_quiet(self):
        self.passes("docker images -q")

    def test_docker_run_refused(self):
        self.refused("docker run alpine")

    def test_docker_rm_refused(self):
        self.refused("docker rm bench")

    def test_docker_exec_refused(self):
        self.refused("docker exec bench sh")

    def test_docker_logs_refused(self):
        self.refused("docker logs bench")

    def test_docker_inspect_refused(self):
        self.refused("docker inspect bench")

    def test_docker_ps_with_operand_refused(self):
        self.refused("docker ps bench")


class PsListCommands(PlainReadsCase):
    """ps word forms pass; BSD e / -e / -E (env-printing) forms are refused."""

    def test_ps_aux(self):
        self.passes("ps aux")

    def test_ps_ax(self):
        self.passes("ps ax")

    def test_ps_ax_with_o_flag(self):
        self.passes("ps -ax -o pid,command")

    def test_ps_pid_flag(self):
        self.passes("ps -p 123,456")

    def test_ps_pipe_grep(self):
        self.passes('ps aux | grep -c "[h]arbor"')

    def test_ps_auxe_refused(self):
        self.refused("ps auxe")

    def test_ps_dash_e_refused(self):
        self.refused("ps -e")

    def test_ps_dash_capital_e_refused(self):
        self.refused("ps -E")

    def test_ps_eww_refused(self):
        self.refused("ps eww")

    def test_ps_o_pid_dash_e_refused(self):
        self.refused("ps -o pid -e")


class FindNewerTimestamp(PlainReadsCase):
    """find -newerXt with a safe timestamp passes; with a command substitution or action is refused."""

    def test_find_newermt_quoted_datetime(self):
        self.passes('find .lithermes/bench -newermt "2026-12-13 15:58" -type f')

    def test_find_newerct_bare_date(self):
        self.passes("find . -newerct 2026-12-13 -name x")

    def test_find_newermm_file_ref(self):
        self.passes("find src -newermm ref.txt")

    def test_find_newermt_command_sub_refused(self):
        self.refused('find . -newermt "$(date)"')

    def test_find_newermm_with_delete_refused(self):
        self.refused("find . -newermm -delete")


if __name__ == "__main__":
    unittest.main()
