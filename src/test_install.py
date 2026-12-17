"""Verify the login job files without installing a service or contacting Codex."""

import plistlib
import runpy
import unittest
from pathlib import Path

installer = runpy.run_path(str(Path(__file__).resolve().parents[1] / "install.py"))
ARGS = ["/usr/bin/python3", "-I", "/Users/Test User/CodexTimer5h/timer.py"]


class InstallerTests(unittest.TestCase):
    def test_launch_agent(self):
        agent = plistlib.loads(installer["launch_agent"](ARGS, "/usr/bin"))
        self.assertEqual(agent["ProgramArguments"], ARGS)
        self.assertTrue(agent["RunAtLoad"])
        self.assertEqual(agent["EnvironmentVariables"], {"PATH": "/usr/bin"})

    def test_systemd(self):
        unit = installer["systemd_unit"](ARGS, "/usr/bin:/opt/100%")
        self.assertIn('"/Users/Test User/CodexTimer5h/timer.py"', unit)
        self.assertIn("100%%", unit)
        self.assertIn("WantedBy=graphical-session.target", unit)

    def test_invalid_path(self):
        with self.assertRaises(ValueError):
            installer["systemd_unit"](ARGS, "/usr/bin\nmore")
