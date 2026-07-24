from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fretboard_trainer import app as app_module
from fretboard_trainer.fret_notes import FRET_NOTE_ITEMS, SOURCED_FRET_NOTES
from fretboard_trainer.app import (
    COLORS,
    COLOR_THEMES,
    MODULE_COLORS,
    PRACTICE_NOTES,
    ResponseTrendChart,
    TrainingSessionView,
    TrainerApplication,
    _fret_from_boundaries,
    _fretboard_vertical_geometry,
    _heatmap_columns,
    _guided_path_string,
    _apply_color_theme,
    _theme_brand,
    _stats_time_scope,
    _uses_compact_header,
    _visible_canvas_extent,
)


class _HoverHarness:
    def __init__(self) -> None:
        self._trend_points = [(20.0, 20.0), (80.0, 40.0)]
        self._hover_index: int | None = None
        self.clear_count = 0
        self.shown: list[int] = []

    def _clear_tooltip(self) -> None:
        self.clear_count += 1
        self._hover_index = None

    def _show_tooltip(self, index: int, _x: float, _y: float) -> None:
        self.shown.append(index)


class TrendHoverLogicTests(unittest.TestCase):
    def test_repeated_motion_over_one_point_does_not_rebuild_tooltip(self) -> None:
        harness = _HoverHarness()
        event = SimpleNamespace(x=20, y=20)

        for _ in range(600):
            ResponseTrendChart._on_motion(harness, event)  # type: ignore[arg-type]

        self.assertEqual(harness.shown, [0])
        self.assertEqual(harness.clear_count, 1)
        self.assertEqual(harness._hover_index, 0)

    def test_tooltip_changes_only_when_nearest_point_changes(self) -> None:
        harness = _HoverHarness()

        ResponseTrendChart._on_motion(harness, SimpleNamespace(x=20, y=20))  # type: ignore[arg-type]
        ResponseTrendChart._on_motion(harness, SimpleNamespace(x=80, y=40))  # type: ignore[arg-type]
        ResponseTrendChart._on_motion(harness, SimpleNamespace(x=200, y=200))  # type: ignore[arg-type]

        self.assertEqual(harness.shown, [0, 1])
        self.assertEqual(harness.clear_count, 3)
        self.assertIsNone(harness._hover_index)


class LegacyTkCompatibilityTests(unittest.TestCase):
    def test_option_menu_avoids_unsupported_overrelief(self) -> None:
        class LegacyMenubutton:
            def __init__(self) -> None:
                self.options: dict[str, object] = {}

            def configure(self, **kwargs: object) -> None:
                if "overrelief" in kwargs:
                    raise RuntimeError("legacy Tk does not support -overrelief on Menubutton")
                self.options.update(kwargs)

            def bind(self, *_args: object, **_kwargs: object) -> None:
                return None

        class Menu:
            def add_command(self, **_kwargs: object) -> None:
                return None

        widget = LegacyMenubutton()
        menu = Menu()
        with patch.object(app_module.tk, "Menubutton", return_value=widget), patch.object(
            app_module.tk, "Menu", return_value=menu
        ):
            result = app_module.make_option(object(), object(), ["全部训练"])  # type: ignore[arg-type]

        self.assertIs(result, widget)
        self.assertNotIn("overrelief", widget.options)


class ResponsiveGeometryTests(unittest.TestCase):
    def test_mapped_canvas_uses_its_visible_size_instead_of_a_larger_floor(self) -> None:
        self.assertEqual(_visible_canvas_extent(452, 600), 452)
        self.assertEqual(_visible_canvas_extent(1, 600), 600)

    def test_locked_fretboard_keeps_string_span_when_window_gets_taller(self) -> None:
        compact_top, compact_board_height = _fretboard_vertical_geometry(330, 330)
        tall_top, tall_board_height = _fretboard_vertical_geometry(700, 330)

        self.assertEqual(compact_board_height, 248.0)
        self.assertEqual(tall_board_height, compact_board_height)
        self.assertGreater(tall_top, compact_top)

    def test_unlocked_fretboard_still_fills_preview_canvases(self) -> None:
        _compact_top, compact_board_height = _fretboard_vertical_geometry(330, None)
        _tall_top, tall_board_height = _fretboard_vertical_geometry(700, None)

        self.assertGreater(tall_board_height, compact_board_height)

    def test_six_heatmap_targets_use_two_rows_at_supported_widths(self) -> None:
        columns = _heatmap_columns(440, 6)

        self.assertEqual(columns, 3)
        self.assertEqual((6 + columns - 1) // columns, 2)

    def test_header_enters_compact_mode_before_minimum_window_overflows(self) -> None:
        self.assertTrue(_uses_compact_header(930))
        self.assertFalse(_uses_compact_header(1100))

    def test_first_and_last_fret_cells_map_to_open_and_twelfth_fret(self) -> None:
        boundaries = [78.0 + index * 50.0 for index in range(14)]

        self.assertEqual(_fret_from_boundaries(boundaries, 103.0, 0), 0)
        self.assertEqual(_fret_from_boundaries(boundaries, 703.0, 0), 12)

    def test_stats_time_scope_uses_recent_seven_days_by_default(self) -> None:
        from datetime import datetime, timezone

        now = datetime(2026, 7, 24, 12, tzinfo=timezone.utc)
        since, days = _stats_time_scope("近 7 天", now)
        self.assertEqual(since, datetime(2026, 7, 18, tzinfo=timezone.utc))
        self.assertEqual(days, 7)
        self.assertEqual(_stats_time_scope("全部记录", now), (None, 30))


class AdaptivePromptTests(unittest.TestCase):
    def test_review_context_keeps_original_tonic_hint_without_revealing_target(self) -> None:
        question = app_module.Question(
            mode="认音",
            subtype="唱名",
            task="choice",
            prompt="这个位置是主音的几级？",
            answer_label="b3",
            target_label="b3",
            metadata={"representation": "degree", "tonic": 2, "accidental_mode": "flat"},
        )
        view = object.__new__(TrainingSessionView)
        view.last_adaptive_key = ""
        view.adaptive_context = ""
        tagged = view._tag_adaptive_question(
            question,
            {"key": "weak-note", "reason": "首答错误", "source_subtype": "唱名"},
        )
        view.question = tagged
        view.config = {"mode": "adaptive"}

        context = view._question_context_text()

        self.assertIn("当前主音：1 = D", context)
        self.assertIn("认音 · 唱名", context)
        self.assertNotIn("b3", context)


class SweepGuidanceTests(unittest.TestCase):
    def test_sweep_guidance_returns_only_the_next_string(self) -> None:
        path = (app_module.Position(0, 8), app_module.Position(0, 12), app_module.Position(1, 7))
        question = app_module.Question(
            mode="琶音路径",
            subtype="扫拨 · 上行",
            task="path",
            prompt="C 大三和弦",
            answer_label="C sweep",
            path_positions=path,
            metadata={"path_style": "sweep"},
        )

        self.assertEqual(_guided_path_string(question, 1), 0)
        self.assertEqual(_guided_path_string(question, 2), 1)
        self.assertIsNone(_guided_path_string(question, 3))

    def test_caged_path_does_not_receive_step_string_guidance(self) -> None:
        question = app_module.Question(
            mode="琶音路径",
            subtype="CAGED · 上行",
            task="path",
            prompt="C 大三和弦",
            answer_label="C CAGED",
            path_positions=(app_module.Position(0, 8), app_module.Position(1, 7)),
            metadata={"path_style": "caged"},
        )

        self.assertIsNone(_guided_path_string(question, 1))


class ColorThemeTests(unittest.TestCase):
    def tearDown(self) -> None:
        _apply_color_theme("vintage_sunset")

    def test_palettes_share_roles_and_switch_without_replacing_color_mapping(self) -> None:
        color_mapping_id = id(COLORS)
        self.assertEqual(set(COLOR_THEMES["vintage_sunset"]), set(COLOR_THEMES["maple_acoustic"]))

        selected = _apply_color_theme("maple_acoustic")

        self.assertEqual(selected, "maple_acoustic")
        self.assertEqual(id(COLORS), color_mapping_id)
        self.assertEqual(COLORS["primary"], "#d2a15d")
        self.assertEqual(MODULE_COLORS[0], COLORS["primary"])
        self.assertIn("MAPLE", _theme_brand())

    def test_unknown_theme_falls_back_to_vintage_sunset(self) -> None:
        self.assertEqual(_apply_color_theme("not-a-theme"), "vintage_sunset")
        self.assertIn("SUNSET", _theme_brand(compact=True))


class ScrollRoutingTests(unittest.TestCase):
    def test_mousewheel_scrolls_only_when_pointer_is_over_active_surface(self) -> None:
        class Canvas:
            def __init__(self) -> None:
                self.movements: list[tuple[int, str]] = []

            def winfo_viewable(self) -> bool:
                return True

            def winfo_rootx(self) -> int:
                return 100

            def winfo_rooty(self) -> int:
                return 80

            def winfo_width(self) -> int:
                return 500

            def winfo_height(self) -> int:
                return 400

            def yview_scroll(self, amount: int, unit: str) -> None:
                self.movements.append((amount, unit))

        canvas = Canvas()
        root = SimpleNamespace(winfo_pointerxy=lambda: (250, 200))
        harness = SimpleNamespace(_scroll_canvas=canvas, root=root)

        result = TrainerApplication._route_mousewheel(harness, SimpleNamespace(delta=-240))  # type: ignore[arg-type]

        self.assertEqual(result, "break")
        self.assertEqual(canvas.movements, [(2, "units")])

        harness.root = SimpleNamespace(winfo_pointerxy=lambda: (20, 20))
        result = TrainerApplication._route_mousewheel(harness, SimpleNamespace(delta=-120))  # type: ignore[arg-type]
        self.assertIsNone(result)
        self.assertEqual(canvas.movements, [(2, "units")])


class FretNoteRotationTests(unittest.TestCase):
    def test_reviewed_notes_have_unique_copy_and_complete_source_metadata(self) -> None:
        self.assertEqual(len(FRET_NOTE_ITEMS), 32)
        self.assertEqual(len(SOURCED_FRET_NOTES), 14)
        self.assertEqual(len({item.text for item in FRET_NOTE_ITEMS}), len(FRET_NOTE_ITEMS))
        self.assertTrue(all(len(item.text) <= 52 for item in FRET_NOTE_ITEMS))
        self.assertTrue(all(item.source_url.startswith("https://") for item in SOURCED_FRET_NOTES))
        self.assertTrue(all(item.source_title and item.verification for item in SOURCED_FRET_NOTES))

    def test_page_changes_rotate_without_immediate_repetition(self) -> None:
        class Label:
            def __init__(self) -> None:
                self.values: list[str] = []

            def configure(self, **kwargs: object) -> None:
                self.values.append(str(kwargs["text"]))

        label = Label()
        harness = SimpleNamespace(_fret_note_index=-1, _fret_note_label=label)

        for _ in range(len(PRACTICE_NOTES) + 1):
            TrainerApplication._advance_fret_note(harness)  # type: ignore[arg-type]

        self.assertEqual(len(label.values), len(PRACTICE_NOTES) + 1)
        self.assertTrue(all(first != second for first, second in zip(label.values, label.values[1:])))
        self.assertEqual(label.values[0], label.values[-1])


if __name__ == "__main__":
    unittest.main()
