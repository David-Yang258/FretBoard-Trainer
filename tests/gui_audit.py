"""Opt-in GUI smoke and screenshot audit for the Tkinter application."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import tempfile
import time
import tkinter as tk
from typing import Callable

from PIL import Image, ImageDraw, ImageGrab


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fretboard_trainer.app import (  # noqa: E402
    CHORD_QUALITIES,
    TheoryTrainingView,
    TrainerApplication,
    TrainingSessionView,
    _enable_high_dpi,
)
from fretboard_trainer.storage import ProfileStore  # noqa: E402


SIZES = ((980, 680), (1180, 780), (1440, 900))
MINIMUM_PAGES = (
    ("dashboard", "首页", "show_dashboard"),
    ("settings", "全局设置", "show_global_settings"),
    ("stats", "训练数据", "show_stats"),
    ("details", "作答明细", "show_attempt_details"),
    ("manual", "学习手册", "show_manual"),
    ("theory", "理论首页", "show_theory"),
)


def _walk(widget: tk.Misc) -> list[tk.Misc]:
    descendants: list[tk.Misc] = []
    for child in widget.winfo_children():
        descendants.append(child)
        descendants.extend(_walk(child))
    return descendants


def _scroll_canvas_ancestor(widget: tk.Misc) -> tk.Canvas | None:
    ancestor = widget.master
    while ancestor is not None:
        if isinstance(ancestor, tk.Canvas):
            return ancestor
        ancestor = getattr(ancestor, "master", None)
    return None


def _layout_issues(root: tk.Tk) -> list[str]:
    root_x, root_y = root.winfo_rootx(), root.winfo_rooty()
    root_width, root_height = root.winfo_width(), root.winfo_height()
    issues: list[str] = []
    text_controls = (tk.Button, tk.Menubutton, tk.Entry, tk.Spinbox, tk.Label)
    for widget in _walk(root):
        if not widget.winfo_viewable() or widget.winfo_width() <= 1 or widget.winfo_height() <= 1:
            continue
        x = widget.winfo_rootx() - root_x
        y = widget.winfo_rooty() - root_y
        width, height = widget.winfo_width(), widget.winfo_height()
        scroll_canvas = _scroll_canvas_ancestor(widget)
        if scroll_canvas is not None:
            canvas_x = scroll_canvas.winfo_rootx() - root_x
            canvas_y = scroll_canvas.winfo_rooty() - root_y
            canvas_right = canvas_x + scroll_canvas.winfo_width()
            canvas_bottom = canvas_y + scroll_canvas.winfo_height()
            if x + width <= canvas_x or x >= canvas_right or y + height <= canvas_y or y >= canvas_bottom:
                continue
        elif x < -1 or y < -1 or x + width > root_width + 1 or y + height > root_height + 1:
            issues.append(f"outside {widget.winfo_class()} at {x},{y} {width}x{height}")
        if isinstance(widget, text_controls) and widget.winfo_reqwidth() > width + 3:
            if isinstance(widget, tk.Label) and int(widget.cget("wraplength") or 0) > 0:
                continue
            text = str(widget.cget("text")) if "text" in widget.keys() else ""
            issues.append(
                f"compressed {widget.winfo_class()} {text[:28]!r}: "
                f"needs {widget.winfo_reqwidth()}px, has {width}px"
            )
    return issues


def _missing_visible_buttons(root: tk.Tk, expected: tuple[str, ...]) -> list[str]:
    root_x, root_y = root.winfo_rootx(), root.winfo_rooty()
    root_width, root_height = root.winfo_width(), root.winfo_height()
    visible: set[str] = set()
    for widget in _walk(root):
        if not isinstance(widget, tk.Button) or not widget.winfo_viewable():
            continue
        x = widget.winfo_rootx() - root_x
        y = widget.winfo_rooty() - root_y
        if 0 <= x and 0 <= y and x + widget.winfo_width() <= root_width and y + widget.winfo_height() <= root_height:
            visible.add(str(widget.cget("text")))
    return [label for label in expected if label not in visible]


def _capture(root: tk.Tk, destination: Path) -> Image.Image:
    root.update_idletasks()
    root.update()
    time.sleep(0.08)
    root.update()
    left, top = root.winfo_rootx(), root.winfo_rooty()
    right = left + root.winfo_width()
    bottom = top + root.winfo_height()
    image = ImageGrab.grab((left, top, right, bottom), all_screens=True)
    image.save(destination)
    return image


def _open_manual_interval(app: TrainerApplication) -> None:
    app.show_manual()
    for widget in _walk(app.root):
        if isinstance(widget, tk.Button) and str(widget.cget("text")).startswith("02"):
            widget.invoke()
            return
    raise RuntimeError("manual interval tab was not found")


def _scroll_to_bottom(app: TrainerApplication) -> None:
    app.root.update_idletasks()
    if app._scroll_canvas is None:
        raise RuntimeError("the current page has no scroll surface")
    app._scroll_canvas.yview_moveto(1.0)
    app.root.update_idletasks()


def _open_manual_interval_bottom(app: TrainerApplication) -> None:
    _open_manual_interval(app)
    _scroll_to_bottom(app)


def _open_manual_sweep(app: TrainerApplication) -> None:
    app.show_manual()
    for widget in _walk(app.root):
        if isinstance(widget, tk.Button) and str(widget.cget("text")).startswith("05"):
            widget.invoke()
            return
    raise RuntimeError("manual sweep tab was not found")


def _open_stats_bottom(app: TrainerApplication) -> None:
    app.show_stats()
    _scroll_to_bottom(app)


def _open_settings_bottom(app: TrainerApplication) -> None:
    app.show_global_settings()
    _scroll_to_bottom(app)


def _open_training_setup_bottom(app: TrainerApplication) -> None:
    app.show_setup("chord")
    _scroll_to_bottom(app)


def _open_theory_setup_bottom(app: TrainerApplication, topic: str) -> None:
    app.show_theory_setup(topic)
    _scroll_to_bottom(app)


def _live_chord(app: TrainerApplication) -> TrainingSessionView:
    config: dict[str, object] = {
        "mode": "chord",
        "strings": list(range(6)),
        "fret_start": 0,
        "fret_end": 12,
        "goal_type": "questions",
        "goal_value": 10.0,
        "accidental_mode": "flat",
        "representation": "note",
        "tonic": 0,
        "scale_name": "自然大调",
        "scale_direction": "root_to_degree",
        "chord_direction": "identify",
        "chord_root": 0,
        "chord_quality": next(iter(CHORD_QUALITIES)),
        "chord_hint": "shape",
        "arpeggio_root": 0,
        "arpeggio_style": "caged",
        "arpeggio_direction": "ascending",
        "adaptive_scope": None,
    }
    session = TrainingSessionView(app, config)
    session.mount()
    return session


def _live_staff(app: TrainerApplication) -> TheoryTrainingView:
    session = TheoryTrainingView(app, "staff", 4, 10)
    session.mount()
    return session


def _live_sweep(app: TrainerApplication) -> TrainingSessionView:
    config: dict[str, object] = {
        "mode": "arpeggio",
        "strings": list(range(6)),
        "fret_start": 0,
        "fret_end": 15,
        "goal_type": "questions",
        "goal_value": 10.0,
        "accidental_mode": "flat",
        "representation": "note",
        "tonic": 0,
        "scale_name": "自然大调",
        "scale_direction": "root_to_degree",
        "chord_direction": "identify",
        "chord_root": 0,
        "chord_quality": "大三和弦",
        "chord_hint": "none",
        "arpeggio_root": 0,
        "arpeggio_style": "sweep",
        "arpeggio_direction": "ascending",
        "adaptive_scope": None,
    }
    session = TrainingSessionView(app, config)
    session.mount()
    return session


def _live_harmony(app: TrainerApplication) -> TheoryTrainingView:
    session = TheoryTrainingView(
        app,
        "harmony",
        1,
        10,
        {
            "scale_name": "自然大调",
            "root": "C",
            "chord_size": "seventh",
            "direction": "chord_to_degree",
        },
    )
    session.mount()
    return session


def _live_harmony_forward(app: TrainerApplication) -> TheoryTrainingView:
    session = TheoryTrainingView(
        app,
        "harmony",
        1,
        10,
        {
            "scale_name": "自然大调",
            "root": "C",
            "chord_size": "seventh",
            "direction": "degree_to_chord",
        },
    )
    session.mount()
    return session


def _live_progression(app: TrainerApplication) -> TheoryTrainingView:
    session = TheoryTrainingView(
        app,
        "progression",
        1,
        10,
        {"root": "C", "direction": "function_to_chords"},
    )
    session.mount()
    return session


def _contact_sheet(snapshots: list[tuple[str, Image.Image]], destination: Path) -> None:
    columns = 3
    thumb_width, thumb_height = 440, 300
    label_height = 28
    rows = (len(snapshots) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * thumb_width, rows * (thumb_height + label_height)), "#130d10")
    draw = ImageDraw.Draw(sheet)
    for index, (label, source) in enumerate(snapshots):
        column, row = index % columns, index // columns
        thumbnail = source.copy()
        thumbnail.thumbnail((thumb_width, thumb_height))
        x = column * thumb_width + (thumb_width - thumbnail.width) // 2
        y = row * (thumb_height + label_height)
        sheet.paste(thumbnail, (x, y))
        draw.text((column * thumb_width + 8, y + thumb_height + 5), label, fill="#f7e8cf")
    sheet.save(destination)


def run_audit(output: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    snapshots: list[tuple[str, Image.Image]] = []
    failures: list[str] = []
    _enable_high_dpi()
    runtime_root = REPO_ROOT / ".tmp_ui_runtime"
    runtime_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="fretboard-ui-audit-", dir=runtime_root) as temporary:
        store = ProfileStore(Path(temporary) / "profiles.json")
        store.ensure_user("UI Audit")
        root = tk.Tk()
        root.geometry("980x680+20+20")
        root.update_idletasks()
        app = TrainerApplication(root, store)
        root.attributes("-topmost", True)

        pages: list[tuple[str, str, Callable[[], object]]] = [
            (key, label, getattr(app, method)) for key, label, method in MINIMUM_PAGES
        ]
        pages.extend(
            [
                ("manual_interval", "手册互动音程", lambda: _open_manual_interval(app)),
                ("manual_interval_bottom", "手册互动音程底部", lambda: _open_manual_interval_bottom(app)),
                ("manual_sweep", "手册扫拨路径", lambda: _open_manual_sweep(app)),
                ("stats_bottom", "训练数据底部", lambda: _open_stats_bottom(app)),
                ("settings_bottom", "全局设置底部", lambda: _open_settings_bottom(app)),
                ("theory_setup", "理论设置", lambda: app.show_theory_setup("interval")),
                ("harmony_setup", "调内和弦设置", lambda: app.show_theory_setup("harmony")),
                ("harmony_setup_bottom", "调内和弦设置底部", lambda: _open_theory_setup_bottom(app, "harmony")),
                ("progression_setup", "和声进行设置", lambda: app.show_theory_setup("progression")),
                ("staff_setup", "五线谱设置", lambda: app.show_theory_setup("staff")),
                ("training_setup", "和弦训练设置", lambda: app.show_setup("chord")),
                ("training_setup_bottom", "和弦训练设置底部", lambda: _open_training_setup_bottom(app)),
            ]
        )
        active_session: TrainingSessionView | TheoryTrainingView | None = None
        try:
            for width, height in SIZES:
                root.geometry(f"{width}x{height}+20+20")
                root.update_idletasks()
                page_set = pages if (width, height) == SIZES[0] else pages[:3]
                for key, label, mount in page_set:
                    mount()
                    root.update_idletasks()
                    issues = _layout_issues(root)
                    if issues:
                        failures.extend(f"{key}@{width}x{height}: {issue}" for issue in issues)
                    if key == "training_setup_bottom":
                        for label in _missing_visible_buttons(root, ("返回", "开始训练")):
                            failures.append(f"{key}@{width}x{height}: button {label!r} is not fully visible")
                    if key == "harmony_setup_bottom":
                        for label in _missing_visible_buttons(root, ("返回理论首页", "开始训练")):
                            failures.append(f"{key}@{width}x{height}: button {label!r} is not fully visible")
                    filename = output / f"{key}-{width}x{height}.png"
                    snapshots.append((f"{label}  {width}x{height}", _capture(root, filename)))

            root.geometry("980x680+20+20")
            active_session = _live_chord(app)
            root.update_idletasks()
            failures.extend(f"live_chord@980x680: {issue}" for issue in _layout_issues(root))
            filename = output / "live-chord-980x680.png"
            snapshots.append(("和弦训练  980x680", _capture(root, filename)))
            active_session.ended = True
            active_session = None

            active_session = _live_sweep(app)
            root.update_idletasks()
            failures.extend(f"live_sweep@980x680: {issue}" for issue in _layout_issues(root))
            filename = output / "live-sweep-980x680.png"
            snapshots.append(("扫拨路径训练  980x680", _capture(root, filename)))
            assert active_session.question is not None
            initial_string = active_session.question.path_positions[active_session.path_index].string
            while (
                active_session.path_index < len(active_session.question.path_positions)
                and active_session.question.path_positions[active_session.path_index].string == initial_string
            ):
                active_session._answer_path(active_session.question.path_positions[active_session.path_index])
            root.update_idletasks()
            if active_session.path_index < len(active_session.question.path_positions):
                expected_string = active_session.question.path_positions[active_session.path_index].string
                if active_session.fretboard is None or active_session.fretboard.highlighted_string != expected_string:
                    failures.append("live_sweep_next_string@980x680: target-string highlight did not advance")
                filename = output / "live-sweep-next-string-980x680.png"
                snapshots.append(("扫拨路径下一弦提示  980x680", _capture(root, filename)))
            active_session.ended = True
            active_session = None

            active_session = _live_harmony(app)
            root.update_idletasks()
            failures.extend(f"live_harmony@980x680: {issue}" for issue in _layout_issues(root))
            filename = output / "live-harmony-980x680.png"
            snapshots.append(("调内和弦训练  980x680", _capture(root, filename)))
            active_session.ended = True
            active_session = None

            active_session = _live_harmony_forward(app)
            root.update_idletasks()
            failures.extend(f"live_harmony_forward@980x680: {issue}" for issue in _layout_issues(root))
            filename = output / "live-harmony-forward-980x680.png"
            snapshots.append(("调内和弦正向训练  980x680", _capture(root, filename)))
            active_session.ended = True
            active_session = None

            active_session = _live_progression(app)
            root.update_idletasks()
            failures.extend(f"live_progression@980x680: {issue}" for issue in _layout_issues(root))
            filename = output / "live-progression-980x680.png"
            snapshots.append(("和声进行训练  980x680", _capture(root, filename)))
            active_session.ended = True
            active_session = None

            active_session = _live_staff(app)
            root.update_idletasks()
            failures.extend(f"live_staff@980x680: {issue}" for issue in _layout_issues(root))
            filename = output / "live-staff-980x680.png"
            snapshots.append(("五线谱训练  980x680", _capture(root, filename)))
            active_session.ended = True
            active_session = None

            app.settings = app.store.update_settings(app.active_user, {"color_theme": "maple_acoustic"})
            app._configure_color_theme("maple_acoustic")
            maple_pages: list[tuple[str, str, Callable[[], object]]] = [
                ("maple_dashboard", "枫木主题首页", app.show_dashboard),
                ("maple_settings", "枫木主题设置", app.show_global_settings),
                ("maple_stats", "枫木主题数据", app.show_stats),
                ("maple_manual", "枫木主题手册", app.show_manual),
                ("maple_training_setup_bottom", "枫木训练设置底部", lambda: _open_training_setup_bottom(app)),
            ]
            for key, label, mount in maple_pages:
                mount()
                root.update_idletasks()
                failures.extend(f"{key}@980x680: {issue}" for issue in _layout_issues(root))
                if key == "maple_training_setup_bottom":
                    for button_label in _missing_visible_buttons(root, ("返回", "开始训练")):
                        failures.append(f"{key}@980x680: button {button_label!r} is not fully visible")
                filename = output / f"{key}-980x680.png"
                snapshots.append((f"{label}  980x680", _capture(root, filename)))

            active_session = _live_chord(app)
            root.update_idletasks()
            failures.extend(f"maple_live_chord@980x680: {issue}" for issue in _layout_issues(root))
            filename = output / "maple-live-chord-980x680.png"
            snapshots.append(("枫木和弦训练  980x680", _capture(root, filename)))
        finally:
            if active_session is not None:
                active_session.ended = True
            root.destroy()

    _contact_sheet(snapshots, output / "contact-sheet.png")
    if failures:
        print("GUI AUDIT FAILED")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"GUI AUDIT PASSED: {len(snapshots)} screenshots")
    print(output / "contact-sheet.png")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=REPO_ROOT / ".tmp_ui_audit")
    arguments = parser.parse_args()
    raise SystemExit(run_audit(arguments.output.resolve()))


if __name__ == "__main__":
    main()
