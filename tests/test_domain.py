import random
import unittest

from fretboard_trainer.domain import (
    CHORD_VOICINGS,
    CHORD_QUALITIES,
    caged_major_shapes,
    chord_reference_shapes,
    INTERVAL_NAMES,
    LOCAL_MAX_FRET_SPAN,
    LOCAL_MAX_STRING_SPAN,
    MAJOR_SCALE,
    NATURAL_PITCH_CLASSES,
    Position,
    QuestionFactory,
    midi_at,
    pitch_class_at,
)


class FretboardMathTests(unittest.TestCase):
    def test_standard_tuning_landmarks(self) -> None:
        self.assertEqual(pitch_class_at(Position(0, 0)), 4)   # low E
        self.assertEqual(pitch_class_at(Position(0, 12)), 4)  # octave E
        self.assertEqual(pitch_class_at(Position(1, 3)), 0)   # A string, C
        self.assertEqual(pitch_class_at(Position(5, 0)), 4)   # high E

    def test_position_validation(self) -> None:
        with self.assertRaises(ValueError):
            Position(6, 0)
        with self.assertRaises(ValueError):
            Position(0, -1)


class QuestionFactoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.factory = QuestionFactory(random.Random(20260723))
        self.strings = list(range(6))

    def test_natural_note_selection_has_only_natural_answers(self) -> None:
        for _ in range(100):
            question = self.factory.note_selection(self.strings, 0, 12, "natural", "note")
            self.assertTrue(question.correct_positions)
            self.assertTrue(all(pitch_class_at(position) in NATURAL_PITCH_CLASSES for position in question.correct_positions))
            self.assertTrue(all(position.string == question.highlighted_string for position in question.correct_positions))

    def test_open_string_and_twelfth_fret_are_both_valid_octave_answers(self) -> None:
        for string in self.strings:
            pitch_class = pitch_class_at(Position(string, 0))
            question = self.factory.note_selection(
                self.strings,
                0,
                12,
                "flat",
                "note",
                target_pitch_class=pitch_class,
                target_string=string,
            )
            self.assertIn(Position(string, 0), question.correct_positions)
            self.assertIn(Position(string, 12), question.correct_positions)

            chord_question = self.factory.chord_training(
                [string],
                0,
                12,
                pitch_class,
                "大三和弦",
                "locate",
                "none",
                "flat",
                0,
            )
            self.assertIn(Position(string, 0), chord_question.correct_positions)
            self.assertIn(Position(string, 12), chord_question.correct_positions)

    def test_degree_selection_stays_in_major_scale(self) -> None:
        tonic = 1  # Db/C#
        for _ in range(100):
            question = self.factory.note_selection(self.strings, 0, 12, "natural", "degree", tonic)
            for position in question.correct_positions:
                self.assertIn((pitch_class_at(position) - tonic) % 12, MAJOR_SCALE)

    def test_identification_option_counts(self) -> None:
        natural = self.factory.note_identification(self.strings, 0, 12, "natural", "note")
        chromatic = self.factory.note_identification(self.strings, 0, 12, "flat", "note")
        self.assertEqual(len(natural.options), 7)
        self.assertEqual(len(chromatic.options), 12)
        self.assertIn(natural.correct_choice_key, {choice.key for choice in natural.options})
        self.assertIn(chromatic.correct_choice_key, {choice.key for choice in chromatic.options})

    def test_interval_is_real_pitch_distance_within_octave(self) -> None:
        for _ in range(100):
            question = self.factory.interval_identification(self.strings, 0, 12)
            a, b = (marker.position for marker in question.markers)
            semitones = abs(midi_at(a) - midi_at(b))
            self.assertLessEqual(semitones, 12)
            self.assertLessEqual(abs(a.fret - b.fret), LOCAL_MAX_FRET_SPAN)
            self.assertLessEqual(abs(a.string - b.string), LOCAL_MAX_STRING_SPAN)
            self.assertEqual(question.answer_label, INTERVAL_NAMES[semitones])
            self.assertEqual(question.correct_choice_key, f"semitones:{semitones}")

    def test_scale_questions_respect_hand_shape(self) -> None:
        for direction in ("root_to_degree", "degree_to_root"):
            for _ in range(100):
                question = self.factory.scale_training(
                    self.strings,
                    0,
                    12,
                    "自然大调",
                    direction,
                    "flat",
                )
                self.assertTrue(question.correct_positions)
                shown = question.markers[0].position
                for answer in question.correct_positions:
                    self.assertLessEqual(abs(shown.string - answer.string), LOCAL_MAX_STRING_SPAN)
                    self.assertLessEqual(abs(shown.fret - answer.fret), LOCAL_MAX_FRET_SPAN)
                    self.assertEqual(answer.string, question.highlighted_string)

    def test_impossible_range_reports_clear_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "位置对"):
            self.factory.scale_training([0], 0, 0, "自然大调", "root_to_degree")

    def test_curated_chord_voicings_contain_only_chord_tones(self) -> None:
        for voicing in CHORD_VOICINGS.values():
            self.assertTrue(voicing.positions)
            for position in voicing.positions:
                offset = (pitch_class_at(position) - voicing.root_pitch_class) % 12
                self.assertIn(offset, voicing.intervals, voicing.symbol)

    def test_chord_identification_and_location(self) -> None:
        identify = self.factory.chord_training(
            self.strings, 0, 12, 5, "大三和弦", "identify", "shape", "flat"
        )
        self.assertEqual(identify.task, "choice")
        self.assertIn(identify.correct_choice_key, {choice.key for choice in identify.options})
        self.assertTrue(any(marker.role == "hint" for marker in identify.markers))
        self.assertTrue(all(marker.label == "" for marker in identify.markers if marker.role == "hint"))
        self.assertEqual(identify.markers[-1].label, "?")
        self.assertTrue(identify.metadata["reference_shape"])
        self.assertEqual(
            tuple(choice.label for choice in identify.options),
            ("根音 · F", "大三音 · A", "纯五音 · C"),
        )
        c_major = self.factory.chord_training(
            self.strings, 0, 12, 0, "大三和弦", "identify", "none", "flat"
        )
        self.assertEqual(
            tuple(choice.label for choice in c_major.options),
            ("根音 · C", "大三音 · E", "纯五音 · G"),
        )

        locate = self.factory.chord_training(
            self.strings, 0, 12, 5, "大三和弦", "locate", "shape", "sharp"
        )
        self.assertEqual(locate.task, "position")
        self.assertTrue(locate.correct_positions)
        self.assertTrue(all(position.string == locate.highlighted_string for position in locate.correct_positions))

        self.assertTrue(set(locate.correct_positions) & {marker.position for marker in locate.markers})

        with self.assertRaisesRegex(ValueError, "完整参考按法"):
            self.factory.chord_training(
                self.strings, 0, 0, 5, "大三和弦", "locate", "shape", "sharp"
            )

    def test_caged_major_shapes_are_transposed_chord_tones(self) -> None:
        shapes = caged_major_shapes(5, 0, 12)  # F major
        self.assertGreaterEqual(len(shapes), 3)
        for _name, positions in shapes:
            self.assertTrue(positions)
            for position in positions:
                self.assertIn((pitch_class_at(position) - 5) % 12, (0, 4, 7))

    def test_caged_visualizer_can_show_every_root_and_shape(self) -> None:
        expected = {"C shape", "A shape", "G shape", "E shape", "D shape"}
        for root_pitch_class in range(12):
            shapes = caged_major_shapes(root_pitch_class, 0, 15)
            available = {name.rsplit(" +", 1)[0] for name, _positions in shapes}
            self.assertEqual(available, expected, root_pitch_class)

    def test_arpeggio_paths_cover_chord_and_follow_direction(self) -> None:
        for root_pitch_class in range(12):
            for quality_name, quality in CHORD_QUALITIES.items():
                for direction in ("ascending", "descending", "round_trip"):
                    question = self.factory.arpeggio_path(
                        self.strings,
                        0,
                        15,
                        root_pitch_class,
                        quality_name,
                        direction,
                    )
                    self.assertEqual(question.task, "path")
                    path = question.path_positions
                    self.assertGreaterEqual(len(path), len(quality.intervals))
                    covered = {
                        (pitch_class_at(position) - root_pitch_class) % 12
                        for position in path
                    }
                    self.assertTrue(set(quality.intervals).issubset(covered))
                    pitches = [midi_at(position) for position in path]
                    if direction == "ascending":
                        self.assertEqual(pitches, sorted(pitches))
                    elif direction == "descending":
                        self.assertEqual(pitches, sorted(pitches, reverse=True))
                    else:
                        midpoint = len(pitches) // 2
                        self.assertEqual(pitches[: midpoint + 1], sorted(pitches[: midpoint + 1]))
                        self.assertEqual(pitches[midpoint:], sorted(pitches[midpoint:], reverse=True))
                        self.assertEqual(path[0], path[-1])

    def test_caged_arpeggio_prompt_identifies_shape_and_root_strings(self) -> None:
        labels_by_shape: dict[str, str] = {}
        for _ in range(120):
            question = self.factory.arpeggio_path(
                self.strings, 0, 15, 0, "大三和弦", "ascending", "flat", "caged"
            )
            shape = str(question.metadata["reference_shape_label"])
            root_strings = str(question.metadata["root_strings"])
            labels_by_shape.setdefault(shape, question.target_label)
            self.assertIn(shape, question.prompt)
            self.assertIn(f"根音弦 {root_strings}", question.prompt)
        self.assertGreaterEqual(len(labels_by_shape), 2)
        self.assertEqual(len(set(labels_by_shape.values())), len(labels_by_shape))

    def test_sweep_paths_use_adjacent_strings_and_one_or_two_notes_per_string(self) -> None:
        for root_pitch_class in range(12):
            for quality_name, quality in CHORD_QUALITIES.items():
                question = self.factory.arpeggio_path(
                    self.strings,
                    0,
                    15,
                    root_pitch_class,
                    quality_name,
                    "ascending",
                    "flat",
                    "sweep",
                )
                path = question.path_positions
                pitches = [midi_at(position) for position in path]
                self.assertEqual(pitches, sorted(pitches))
                offsets = [
                    (pitch_class_at(position) - root_pitch_class) % 12
                    for position in path
                ]
                expected_cycle = [
                    quality.intervals[index % len(quality.intervals)]
                    for index in range(len(path))
                ]
                self.assertEqual(offsets, expected_cycle)
                counts = {
                    string: sum(position.string == string for position in path)
                    for string in {position.string for position in path}
                }
                self.assertTrue(all(count in (1, 2) for count in counts.values()))
                self.assertIn(2, counts.values())
                used_strings = sorted(counts)
                self.assertEqual(used_strings, list(range(path[0].string, 6)))
                self.assertIn(path[0].string, (0, 1, 2, 3))
                self.assertEqual(path[-1].string, 5)
                covered = {
                    (pitch_class_at(position) - root_pitch_class) % 12
                    for position in path
                }
                self.assertTrue(set(quality.intervals).issubset(covered))
                self.assertEqual(question.metadata["path_style"], "sweep")
                self.assertEqual(question.metadata["sweep_root_start_string"], path[0].display_string)
                self.assertIn(f"根音起点 {path[0].display_string} 弦", question.prompt)
                self.assertIn(f"首个目标 {path[1].display_string} 弦", question.prompt)

        for direction in ("ascending", "descending", "round_trip"):
            question = self.factory.arpeggio_path(
                self.strings, 0, 15, 0, "大三和弦", direction, "flat", "sweep"
            )
            pitches = [midi_at(position) for position in question.path_positions]
            if direction == "ascending":
                self.assertEqual(pitches, sorted(pitches))
            elif direction == "descending":
                self.assertEqual(pitches, sorted(pitches, reverse=True))
            else:
                midpoint = len(pitches) // 2
                self.assertEqual(pitches[: midpoint + 1], sorted(pitches[: midpoint + 1]))
                self.assertEqual(pitches[midpoint:], sorted(pitches[midpoint:], reverse=True))

        with self.assertRaisesRegex(ValueError, "连续选择到 1 弦"):
            self.factory.arpeggio_path(
                [0, 1, 2, 3, 4], 0, 15, 0, "大三和弦", "ascending", "flat", "sweep"
            )

    def test_sweep_paths_support_each_common_root_start_string(self) -> None:
        for start_string in range(4):
            for root_pitch_class in range(12):
                for quality_name, quality in CHORD_QUALITIES.items():
                    question = self.factory.arpeggio_path(
                        self.strings,
                        0,
                        15,
                        root_pitch_class,
                        quality_name,
                        "ascending",
                        "flat",
                        "sweep",
                        start_string,
                    )
                    path = question.path_positions
                    self.assertEqual(path[0].string, start_string)
                    self.assertEqual(path[-1].string, 5)
                    self.assertEqual(sorted({position.string for position in path}), list(range(start_string, 6)))

    def test_sweep_randomization_balances_available_start_strings(self) -> None:
        starts = {
            self.factory.arpeggio_path(
                self.strings, 0, 15, 0, "大三和弦", "ascending", "flat", "sweep"
            ).path_positions[0].string
            for _ in range(120)
        }
        self.assertEqual(starts, {0, 1, 2, 3})

    def test_c_sweep_from_low_e_eighth_fret_has_both_valid_second_string_routes(self) -> None:
        candidates = self.factory._sweep_arpeggio_candidates(
            set(self.strings), 0, 15, 0, CHORD_QUALITIES["大三和弦"].intervals, 0
        )
        matching_paths = [path for _name, path in candidates if path[0] == Position(0, 8)]

        self.assertEqual({path[1] for path in matching_paths} & {Position(0, 12), Position(1, 7)}, {Position(0, 12), Position(1, 7)})
        self.assertEqual(len(matching_paths), len(set(matching_paths)))

    def test_adaptive_target_filters_generate_requested_concepts(self) -> None:
        selection = self.factory.note_selection(self.strings, 0, 12, "flat", "note", 0, 0, 0)
        self.assertEqual(selection.metadata["pitch_class"], 0)
        self.assertEqual(selection.metadata["target_string"], 6)

        identification = self.factory.note_identification(
            self.strings, 0, 12, "flat", "note", 0, 1
        )
        self.assertEqual(identification.metadata["pitch_class"], 1)
        interval = self.factory.interval_identification(self.strings, 0, 12, 7)
        self.assertEqual(interval.metadata["semitones"], 7)
        scale = self.factory.scale_training(
            self.strings, 0, 12, "自然大调", "root_to_degree", "flat", 0, 4
        )
        self.assertEqual(scale.metadata["root_pitch_class"], 0)
        self.assertEqual(scale.metadata["degree_offset"], 4)
        chord = self.factory.chord_training(
            self.strings,
            0,
            12,
            0,
            "大三和弦",
            "identify",
            "none",
            "flat",
            4,
        )
        self.assertEqual(chord.metadata["role_offset"], 4)

    def test_every_chord_quality_has_valid_reference_shape(self) -> None:
        root = 5
        for quality_name, quality in CHORD_QUALITIES.items():
            shapes = chord_reference_shapes(root, quality_name, 0, 12)
            self.assertTrue(shapes, quality_name)
            for _name, positions in shapes:
                for position in positions:
                    self.assertIn((pitch_class_at(position) - root) % 12, quality.intervals)


if __name__ == "__main__":
    unittest.main()
