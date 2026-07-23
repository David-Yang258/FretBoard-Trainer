import json
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from fretboard_trainer.storage import (
    ProfileStore,
    build_adaptive_review_candidates,
    validate_username,
)


class ProfileStoreTests(unittest.TestCase):
    def test_adaptive_review_prioritizes_errors_and_understands_review_records(self) -> None:
        attempts = []
        for index in range(3):
            attempts.append(
                {
                    "mode": "认音",
                    "subtype": "音名",
                    "target_label": "C",
                    "response_ms": 8_000,
                    "first_try_correct": False,
                    "wrong_count": 2,
                    "completed_at": f"2026-07-{20 + index:02d}T00:00:00+00:00",
                    "metadata": {"pitch_class": 0},
                }
            )
            attempts.append(
                {
                    "mode": "自适应复习",
                    "subtype": "认音 · 音名",
                    "target_label": "D",
                    "response_ms": 600,
                    "first_try_correct": True,
                    "wrong_count": 0,
                    "completed_at": f"2026-07-{20 + index:02d}T00:00:00+00:00",
                    "metadata": {
                        "pitch_class": 2,
                        "adaptive_source_mode": "认音",
                        "adaptive_source_subtype": "音名",
                    },
                }
            )
        candidates = build_adaptive_review_candidates(
            attempts,
            now=datetime(2026, 7, 23, tzinfo=timezone.utc),
        )
        self.assertEqual([item["target_label"] for item in candidates], ["C", "D"])
        self.assertGreater(candidates[0]["risk"], candidates[1]["risk"])
        self.assertEqual(candidates[1]["source_mode"], "认音")

    def test_profile_attempt_and_summary_survive_reload(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profiles.json"
            store = ProfileStore(path)
            username = store.ensure_user("小明")
            store.add_attempt(
                username,
                {
                    "mode": "找位置",
                    "answer_label": "C",
                    "target_label": "C",
                    "response_ms": 1500,
                    "first_try_correct": False,
                    "wrong_count": 2,
                    "wrong_answers": ["6弦1品", "6弦2品"],
                },
            )
            store.add_attempt(
                username,
                {
                    "mode": "认音",
                    "answer_label": "D",
                    "target_label": "D",
                    "response_ms": 800,
                    "first_try_correct": True,
                    "wrong_count": 0,
                    "wrong_answers": [],
                },
            )
            reloaded = ProfileStore(path)
            summary = reloaded.summary(username)
            self.assertEqual(reloaded.active_user, username)
            self.assertEqual(summary["total"], 2)
            self.assertEqual(summary["first_try_rate"], 50)
            self.assertEqual(summary["average_ms"], 1150)
            self.assertEqual(summary["wrong_total"], 2)
            self.assertEqual(summary["weak_targets"][0][0], "C")
            target, metrics = next(item for item in summary["target_heatmap"] if item[0] == "C")
            self.assertEqual(target, "C")
            self.assertEqual(metrics["first_try_rate"], 0)
            self.assertEqual(metrics["average_ms"], 1500)
            self.assertGreater(metrics["risk"], 0)
            filtered = reloaded.summary(username, "认音")
            self.assertEqual(filtered["total"], 1)
            self.assertEqual(filtered["first_try_rate"], 100)
            self.assertEqual(filtered["target_metrics"][0][0], "D")

    def test_attempt_time_filter_includes_boundary_and_excludes_legacy_records(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profiles.json"
            store = ProfileStore(path)
            username = store.ensure_user("Recent")
            attempts = store.data["users"][username]["attempts"]
            attempts.extend(
                [
                    {"mode": "认音", "completed_at": "2026-07-24T04:00:00+00:00", "response_ms": 900},
                    {"mode": "认音", "completed_at": "2026-07-24T03:59:59+00:00", "response_ms": 1200},
                    {"mode": "认音", "response_ms": 1500},
                ]
            )
            since = datetime(2026, 7, 24, 4, tzinfo=timezone.utc)

            recent = store.attempts(username, since)

            self.assertEqual(len(recent), 1)
            self.assertEqual(recent[0]["response_ms"], 900)
            self.assertEqual(store.summary(username, since=since)["total"], 1)
            self.assertEqual(store.summary(username)["total"], 3)

    def test_json_is_utf8_and_human_readable(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profiles.json"
            ProfileStore(path).ensure_user("吉他手")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("吉他手", data["users"])

    def test_username_validation(self) -> None:
        self.assertEqual(validate_username("  Alice  "), "Alice")
        with self.assertRaises(ValueError):
            validate_username("")
        with self.assertRaises(ValueError):
            validate_username("x" * 25)

    def test_global_settings_have_defaults_and_persist(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profiles.json"
            store = ProfileStore(path)
            username = store.ensure_user("Settings")
            self.assertEqual(store.settings(username)["color_theme"], "vintage_sunset")
            self.assertEqual(store.settings(username)["instrument_style"], "acoustic")
            self.assertEqual(store.settings(username)["fret_spacing"], "realistic")
            store.update_settings(
                username,
                {
                    "color_theme": "maple_acoustic",
                    "instrument_style": "electric",
                    "audio_enabled": False,
                    "unknown": "ignored",
                },
            )
            reloaded = ProfileStore(path)
            self.assertEqual(reloaded.settings(username)["color_theme"], "maple_acoustic")
            self.assertEqual(reloaded.settings(username)["instrument_style"], "electric")
            self.assertFalse(reloaded.settings(username)["audio_enabled"])
            self.assertNotIn("unknown", reloaded.settings(username))


if __name__ == "__main__":
    unittest.main()
