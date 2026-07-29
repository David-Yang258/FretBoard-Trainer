from __future__ import annotations

import random
import unittest

from fretboard_trainer import domain, theory


class ChordToneSpellingTests(unittest.TestCase):
    def test_d_major_uses_f_sharp_even_with_flat_fretboard_labels(self) -> None:
        self.assertEqual(
            domain.chord_tone_names(2, "大三和弦", "flat"),
            ("D", "F#", "A"),
        )

        question = domain.QuestionFactory(random.Random(0)).chord_training(
            list(range(6)),
            0,
            12,
            2,
            "大三和弦",
            "identify",
            "none",
            "flat",
            4,
        )

        self.assertEqual(
            tuple(option.label for option in question.options),
            ("根音 · D", "大三音 · F#", "纯五音 · A"),
        )
        self.assertEqual(question.answer_label, "大三音 · F#")
        self.assertEqual(question.metadata["tone_name"], "F#")

    def test_common_enharmonic_mistakes_are_spelled_as_stacked_thirds(self) -> None:
        examples = (
            (4, "大三和弦", "flat", ("E", "G#", "B")),
            (0, "小三和弦", "sharp", ("C", "Eb", "G")),
            (1, "属七和弦", "flat", ("Db", "F", "Ab", "Cb")),
            (0, "增三和弦", "flat", ("C", "E", "G#")),
            (0, "减七和弦", "flat", ("C", "Eb", "Gb", "Bbb")),
            (1, "大三和弦", "sharp", ("C#", "E#", "G#")),
        )
        for root_pitch_class, quality, style, expected in examples:
            with self.subTest(root=root_pitch_class, quality=quality, style=style):
                self.assertEqual(
                    domain.chord_tone_names(root_pitch_class, quality, style),
                    expected,
                )

    def test_all_fretboard_chords_match_theory_spelling_in_both_styles(self) -> None:
        for style in ("flat", "sharp"):
            for root_pitch_class in range(12):
                root = domain.note_name(root_pitch_class, style)
                for quality_name in domain.CHORD_QUALITIES:
                    with self.subTest(style=style, root=root, quality=quality_name):
                        self.assertEqual(
                            domain.chord_tone_names(root_pitch_class, quality_name, style),
                            theory.chord_tones(root, quality_name),
                        )

    def test_theory_only_augmented_seventh_chords_remain_supported(self) -> None:
        self.assertEqual(
            theory.chord_tones("C", "增大七和弦"),
            ("C", "E", "G#", "B"),
        )
        self.assertEqual(
            theory.chord_tones("C", "增七和弦（增小七）"),
            ("C", "E", "G#", "Bb"),
        )


if __name__ == "__main__":
    unittest.main()
