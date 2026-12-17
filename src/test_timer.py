import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import timer as t

now = 1797518600


def sample(used=0, weekly=26, end=now + 18000, allowed=True):
    return {"used": used, "weekly": weekly, "end": end, "allowed": allowed}


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for key, val in [
            ("ROOT", root),
            ("send", unittest.mock.Mock(return_value=True)),
            ("alert", unittest.mock.Mock()),
            ("log", lambda *x: None),
        ]:
            p = patch.object(t, key, val)
            p.start()
            self.addCleanup(p.stop)
        self.state = {}

    def run_step(self, data, at=now):
        t.step(self.state, data, at)

    def test_active_and_reset(self):
        self.run_step(sample(18, end=now + 600))
        t.send.assert_not_called()
        self.run_step(sample(0, end=None), now + 601)
        t.send.assert_called_once()

    def test_rounded_and_restart(self):
        self.run_step(sample())
        self.state = t.read("state.json")
        for k in range(1, 300):
            self.run_step(sample(end=now + 18000 + k * 60), now + k * 60)
        t.send.assert_called_once()
        self.run_step(sample(end=None), now + 18060)
        self.assertEqual(t.send.call_count, 2)

    def test_weekly_or_denied(self):
        self.run_step(sample(weekly=100))
        self.run_step(sample(allowed=False))
        t.send.assert_not_called()

    def test_manual_start(self):
        self.run_step(sample(used=2))
        self.run_step(sample(used=0), now + 60)
        t.send.assert_not_called()

    def test_pause(self):
        (t.ROOT / "paused").touch()
        self.run_step(sample())
        t.send.assert_not_called()

    def test_one_alert(self):
        for i in [0, 60, 120, 180, 240]:
            self.run_step(sample(80, end=now + 610), now + i)
        t.alert.assert_called_once()

    def test_uncertain_send(self):
        t.send.side_effect = TimeoutError
        self.run_step(sample())
        self.state = t.read("state.json")
        self.run_step(sample(), now + 60)
        t.send.assert_called_once()

    def test_muted(self):
        (t.ROOT / "muted").touch()
        self.run_step(sample(18, end=now + 510))
        t.alert.assert_not_called()

    def test_bad_data(self):
        for data in [
            {},
            {"accountId": "wrong"},
            {"accountId": "x", "rateLimits": {"limitId": "codex"}},
        ]:
            with self.assertRaises(PermissionError):
                t.decode(data, "invalid")

    def test_request_is_recorded_before_launch(self):
        def interrupted():
            self.assertEqual(t.read("state.json")["attempt"], now)
            raise KeyboardInterrupt()

        t.send.side_effect = interrupted
        with self.assertRaises(KeyboardInterrupt):
            self.run_step(sample())
        self.state = t.read("state.json")
        self.run_step(sample(), now + 60)
        t.send.assert_called_once()

    def test_notification_error_is_nonfatal(self):
        t.alert.side_effect = FileNotFoundError()
        self.run_step(sample(used=7, end=now + 500))
        self.assertEqual(self.state["status"], "Waiting for reset")
        t.send.assert_not_called()

    def test_after_sleep(self):
        self.run_step(sample(used=30, end=now + 600))
        self.run_step(sample(end=None), now + 86400)
        t.send.assert_called_once()

    def test_no_request_when_offline(self):
        with patch.object(t, "server") as mock:
            mock.start.side_effect = ConnectionError()
            with self.assertRaises(ConnectionError):
                t.sample("offline", fresh=True)
        t.send.assert_not_called()


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.data = {
            "accountId": "fixture",
            "ordinaryUsageAllowed": True,
            "rateLimitsByLimitId": {
                "codex": {
                    "limitId": "codex",
                    "planType": "plus",
                    "primary": {"windowDurationMins": 10080, "usedPercent": 26},
                    "secondary": {
                        "windowDurationMins": 300,
                        "usedPercent": 17,
                        "resetsAt": now + 1200,
                    },
                }
            },
        }
        self.key = t.identity(self.data)
        self.bucket = self.data["rateLimitsByLimitId"]["codex"]

    def test_windows_identified_by_duration(self):
        self.assertEqual(t.decode(self.data, self.key), sample(17, end=now + 1200))

    def test_invalid_usage(self):
        for invalid in (-1, 101, True, None, "0", float("nan")):
            self.bucket["secondary"]["usedPercent"] = invalid
            with self.assertRaises(ValueError):
                t.decode(self.data, self.key)

    def test_missing_window(self):
        self.bucket["primary"] = None
        with self.assertRaises(ValueError):
            t.decode(self.data, self.key)

    def test_usage_permission_required(self):
        self.data.pop("ordinaryUsageAllowed")
        self.assertFalse(t.decode(self.data, self.key)["allowed"])

    def test_wrong_account(self):
        self.data["accountId"] = "other"
        with self.assertRaises(PermissionError):
            t.decode(self.data, self.key)

    def test_missing_active_reset(self):
        self.bucket["secondary"]["resetsAt"] = None
        with self.assertRaises(ValueError):
            t.decode(self.data, self.key)


if __name__ == "__main__":
    unittest.main()
