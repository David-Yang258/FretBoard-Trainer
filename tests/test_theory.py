import random
import unittest

from fretboard_trainer.theory import (
    CHORD_LEVELS,
    ROOT_SPELLINGS,
    SCALE_LEVELS,
    THEORY_CHORD_FORMULAS,
    THEORY_CHORD_QUALITIES,
    THEORY_DIFFICULTIES,
    THEORY_SCALE_FORMULAS,
    THEORY_SCALES,
    TheoryQuestionFactory,
    chord_tones,
    chromatic_interval,
    scale_tones,
    theoretical_degree_interval,
    theoretical_interval,
)


class TheoryRuleTests(unittest.TestCase):
    def test_interactive_interval_uses_ascending_chromatic_distance(self) -> None:
        self.assertEqual(chromatic_interval(0, 7), ("纯五度", 7))
        self.assertEqual(chromatic_interval(0, 0), ("纯八度", 12))
        self.assertEqual(chromatic_interval(11, 0), ("小二度", 1))

    def test_manual_formula_tables_cover_every_supported_type(self) -> None:
        self.assertEqual(set(THEORY_CHORD_FORMULAS), set(THEORY_CHORD_QUALITIES))
        self.assertEqual(set(THEORY_SCALE_FORMULAS), set(THEORY_SCALES))

    def test_manual_builders_spell_every_selectable_combination(self) -> None:
        for root in ROOT_SPELLINGS:
            for quality in THEORY_CHORD_QUALITIES:
                self.assertEqual(len(chord_tones(root, quality)), len(THEORY_CHORD_FORMULAS[quality]))
            for scale in THEORY_SCALES:
                self.assertEqual(len(scale_tones(root, scale)), len(THEORY_SCALE_FORMULAS[scale]))

    def test_requested_interval_examples_are_spelling_aware(self) -> None:
        self.assertEqual(theoretical_degree_interval("#3", "7"), "减五度")
        self.assertEqual(theoretical_interval("Gb", "C"), "增四度")

    def test_requested_chord_examples(self) -> None:
        self.assertEqual(chord_tones("F", "大七和弦"), ("F", "A", "C", "E"))
        self.assertEqual(chord_tones("B", "半减七和弦"), ("B", "D", "F", "A"))
        self.assertEqual(chord_tones("A", "小大七和弦"), ("A", "C", "E", "G#"))
        self.assertEqual(chord_tones("C", "增大七和弦"), ("C", "E", "G#", "B"))
        self.assertEqual(chord_tones("C", "增七和弦（增小七）"), ("C", "E", "G#", "Bb"))

    def test_requested_scale_examples(self) -> None:
        self.assertEqual(scale_tones("B", "自然大调"), ("B", "C#", "D#", "E", "F#", "G#", "A#"))
        self.assertEqual(scale_tones("D", "Dorian"), ("D", "E", "F", "G", "A", "B", "C"))

    def test_generated_questions_have_one_of_four_answers(self) -> None:
        factory = TheoryQuestionFactory(random.Random(20260723))
        generators = (factory.interval_question, factory.chord_question, factory.scale_question)
        for generator in generators:
            for _ in range(50):
                question = generator()
                self.assertEqual(len(question.options), 4)
                self.assertEqual(len(set(question.options)), 4)
                self.assertIn(question.answer, question.options)
                self.assertTrue(question.explanation)

    def test_interval_difficulty_content(self) -> None:
        factory = TheoryQuestionFactory(random.Random(42))
        level_1_answers = {"纯一度", "纯八度", "小二度", "大二度", "小三度", "大三度", "纯四度", "纯五度"}
        level_2_answers = level_1_answers | {"小六度", "大六度", "小七度", "大七度"}
        for _ in range(100):
            level_1 = factory.interval_question(1)
            self.assertIn(level_1.answer, level_1_answers)
            self.assertNotIn("#", level_1.prompt)
            self.assertNotIn("b", level_1.prompt)
            self.assertIn(factory.interval_question(2).answer, level_2_answers)
            level_4 = factory.interval_question(4)
            self.assertIn(level_4.answer, level_2_answers | {"增四度", "减五度"})

    def test_chord_and_scale_difficulties_are_cumulative(self) -> None:
        factory = TheoryQuestionFactory(random.Random(99))
        for level, quality_names in CHORD_LEVELS.items():
            for _ in range(30):
                question = factory.chord_question(level)
                self.assertTrue(any(f"（{quality}）" in question.prompt for quality in quality_names))
        for level, scale_names in SCALE_LEVELS.items():
            for _ in range(30):
                question = factory.scale_question(level)
                self.assertTrue(any(name in question.prompt for name in scale_names))

    def test_each_topic_exposes_named_difficulty_levels(self) -> None:
        self.assertEqual(len(THEORY_DIFFICULTIES["interval"]), 5)
        self.assertEqual(len(THEORY_DIFFICULTIES["chord"]), 5)
        self.assertEqual(len(THEORY_DIFFICULTIES["scale"]), 3)


if __name__ == "__main__":
    unittest.main()
