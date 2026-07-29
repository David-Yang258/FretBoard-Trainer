from __future__ import annotations

import random
import unittest

from fretboard_trainer.domain import QuestionFactory, SCALES, pitch_class_at


class ScaleTrainingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.strings = list(range(6))

    def test_selected_root_is_used_in_both_directions(self) -> None:
        for direction in ("root_to_degree", "degree_to_root"):
            for root_pitch_class in range(12):
                with self.subTest(direction=direction, root=root_pitch_class):
                    question = QuestionFactory(random.Random(100 + root_pitch_class)).scale_training(
                        self.strings,
                        0,
                        12,
                        "自然大调",
                        direction,
                        "sharp",
                        root_pitch_class,
                    )
                    self.assertEqual(question.metadata["root_pitch_class"], root_pitch_class)

    def test_random_root_mode_still_covers_multiple_roots(self) -> None:
        factory = QuestionFactory(random.Random(12))
        roots = {
            factory.scale_training(
                self.strings,
                0,
                12,
                "自然大调",
                "root_to_degree",
            ).metadata["root_pitch_class"]
            for _ in range(24)
        }
        self.assertGreater(len(roots), 1)

    def test_shape_hints_stay_in_scale_and_hide_the_target_string(self) -> None:
        question = QuestionFactory(random.Random(4)).scale_training(
            self.strings,
            0,
            12,
            "Dorian（多利亚）",
            "root_to_degree",
            "flat",
            2,
            None,
            "shape",
        )
        hints = [marker for marker in question.markers if marker.role == "hint"]
        root_pitch_class = int(question.metadata["root_pitch_class"])

        self.assertTrue(hints)
        self.assertEqual(question.metadata["hint_mode"], "shape")
        self.assertTrue(all(marker.position.string != question.highlighted_string for marker in hints))
        self.assertTrue(all(marker.position not in question.correct_positions for marker in hints))
        self.assertTrue(
            all(
                (pitch_class_at(marker.position) - root_pitch_class) % 12 in SCALES["Dorian（多利亚）"]
                for marker in hints
            )
        )
        self.assertLessEqual(
            max(marker.position.fret for marker in hints) - min(marker.position.fret for marker in hints),
            5,
        )
        self.assertTrue(
            all(marker.label in ("", "R") for marker in hints),
            "指型提示只应标根音，不应写出其他音级",
        )

    def test_shape_hints_are_safe_in_degree_to_root_direction(self) -> None:
        question = QuestionFactory(random.Random(7)).scale_training(
            self.strings,
            0,
            12,
            "小调五声音阶",
            "degree_to_root",
            "flat",
            9,
            None,
            "shape",
        )
        hints = [marker for marker in question.markers if marker.role == "hint"]

        self.assertTrue(hints)
        self.assertTrue(all(marker.position.string != question.highlighted_string for marker in hints))
        self.assertTrue(all(marker.position not in question.correct_positions for marker in hints))

    def test_no_hint_mode_preserves_the_single_known_marker(self) -> None:
        question = QuestionFactory(random.Random(3)).scale_training(
            self.strings,
            0,
            12,
            "自然小调",
            "root_to_degree",
            "flat",
            0,
        )

        self.assertEqual(len(question.markers), 1)
        self.assertEqual(question.markers[0].role, "primary")
        self.assertEqual(question.metadata["hint_mode"], "none")


if __name__ == "__main__":
    unittest.main()
