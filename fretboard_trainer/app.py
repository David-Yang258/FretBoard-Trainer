"""Tkinter desktop interface for Fretboard Trainer."""

from __future__ import annotations

from bisect import bisect_right
import ctypes
from dataclasses import replace
from datetime import datetime, timedelta
import io
import math
import random
import struct
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, simpledialog, ttk
from typing import Callable
import uuid
import wave

from .domain import (
    Marker,
    CHORD_QUALITIES,
    INTERVAL_NAMES,
    OPEN_STRING_NAMES,
    Position,
    Question,
    QuestionFactory,
    SCALES,
    STRING_NUMBERS,
    TONIC_LABELS,
    caged_major_shapes,
    midi_at,
    note_name,
    pitch_class_at,
)
from .fret_notes import PRACTICE_NOTES
from .storage import ProfileStore
from .theory import (
    CHROMATIC_SOLFEGE,
    ROOT_SPELLINGS,
    THEORY_CHORD_FORMULAS,
    THEORY_CHORD_QUALITIES,
    THEORY_DIFFICULTIES,
    THEORY_SCALE_FORMULAS,
    THEORY_SCALES,
    TRIAD_QUALITY_OPTIONS,
    SEVENTH_KIND_OPTIONS,
    TheoryQuestion,
    TheoryQuestionFactory,
    chord_tones,
    chromatic_interval,
    parse_staff_note,
    parse_spelled_note,
    scale_tones,
    spelled_interval_semitones,
    theoretical_interval,
)


COLOR_THEMES = {
    "vintage_sunset": {
        "bg": "#1b1216",
        "header": "#28191d",
        "panel": "#302126",
        "panel_2": "#3b292e",
        "panel_hover": "#4a3138",
        "panel_active": "#5a3940",
        "fretboard": "#a76f45",
        "fretboard_dark": "#5b3931",
        "text": "#f7e8cf",
        "muted": "#cdbdad",
        "muted_dark": "#917e78",
        "primary": "#e76f51",
        "primary_hover": "#f18b69",
        "primary_dark": "#994939",
        "accent": "#f2b66d",
        "accent_hover": "#ffd08a",
        "accent_dark": "#704038",
        "blue": "#6fa7a0",
        "good": "#7eaa8e",
        "bad": "#e07162",
        "warning": "#d99355",
        "line": "#594047",
        "line_bright": "#80605f",
        "focus": "#f0c58d",
        "brass": "#d7a85d",
        "paper": "#f1d9b5",
        "plain_string": "#d3d8dd",
        "shadow": "#120c0f",
        "groove": "#211519",
        "chart_fill": "#42282e",
        "wood_grain": "#76483a",
    },
    "maple_acoustic": {
        "bg": "#1d1813",
        "header": "#2b221a",
        "panel": "#342a20",
        "panel_2": "#403326",
        "panel_hover": "#51412f",
        "panel_active": "#614d38",
        "fretboard": "#c79658",
        "fretboard_dark": "#74513a",
        "text": "#fff0d2",
        "muted": "#d5c2a1",
        "muted_dark": "#9f896d",
        "primary": "#d2a15d",
        "primary_hover": "#e2b977",
        "primary_dark": "#8a6037",
        "accent": "#f0c77e",
        "accent_hover": "#ffdfa0",
        "accent_dark": "#76513c",
        "blue": "#5f9c92",
        "good": "#7faa83",
        "bad": "#d36c54",
        "warning": "#c8823b",
        "line": "#5f4a39",
        "line_bright": "#8c6e50",
        "focus": "#f4d49a",
        "brass": "#c9974e",
        "paper": "#f7e4bc",
        "plain_string": "#ded9cc",
        "shadow": "#100d0a",
        "groove": "#17120e",
        "chart_fill": "#4b3927",
        "wood_grain": "#8e613f",
    },
}

THEME_LABELS = {
    "vintage_sunset": "日落复古",
    "maple_acoustic": "枫木原声",
}
CURRENT_COLOR_THEME = "vintage_sunset"
COLORS = dict(COLOR_THEMES[CURRENT_COLOR_THEME])

FONT = "Noto Sans SC"
DISPLAY = "Noto Serif SC"
VINTAGE = "Bookman Old Style"
MONO = "Cascadia Mono"
ANIMATIONS_ENABLED = True

SPACING = {
    "xs": 4,
    "sm": 8,
    "md": 16,
    "lg": 24,
    "xl": 32,
}

MODULE_COLORS = [
    COLORS["primary"],
    COLORS["accent"],
    COLORS["blue"],
    COLORS["brass"],
]


def _apply_color_theme(theme_name: str) -> str:
    """Update shared color roles before rebuilding the current page."""
    global CURRENT_COLOR_THEME
    selected = theme_name if theme_name in COLOR_THEMES else "vintage_sunset"
    CURRENT_COLOR_THEME = selected
    COLORS.clear()
    COLORS.update(COLOR_THEMES[selected])
    MODULE_COLORS[:] = [COLORS["primary"], COLORS["accent"], COLORS["blue"], COLORS["brass"]]
    return selected


def _theme_brand(compact: bool = False) -> str:
    collection = "MAPLE" if CURRENT_COLOR_THEME == "maple_acoustic" else "SUNSET"
    suffix = "CO." if compact else "PRACTICE CO."
    return f"FRETBOARD  /  {collection} {suffix}"

MODE_DETAILS = {
    "note_selection": ("找位置", "从音名或唱名出发，在指定琴弦上找到位置。", "音 → 位置"),
    "note_identification": ("认音", "看到指板标记后，识别音名或相对主音的音级。", "位置 → 音"),
    "interval": ("认音程", "比较两个实际音高，识别一度到八度内的音程。", "位置 → 音程"),
    "scale": ("音阶定位", "在一个手型内练习根音与音阶音的双向定位。", "根音 ↔ 音级"),
    "chord": ("和弦内音", "识别或定位常见和弦的根音、三音、五音与七音。", "和弦 ↔ 内音"),
    "arpeggio": ("琶音路径", "从给定起点按音高顺序走完整和弦路径，并记录逐音停顿。", "起点 → 路径"),
    "adaptive": ("自适应复习", "根据历史失误、重复错误和反应时间，动态安排薄弱目标。", "数据 → 复习"),
}
THEORY_MODE_NAMES = ["理论·音程", "理论·和弦", "理论·音阶", "理论·调内和弦", "理论·和声进行", "理论·五线谱"]
THEORY_TOPIC_LABELS = {
    "interval": "音程拼写识别",
    "chord": "和弦构成音",
    "scale": "音阶构成",
    "harmony": "调内和弦功能",
    "progression": "常见和声进行",
    "staff": "吉他五线谱",
}
THEORY_TOPIC_MODES = {
    "interval": "理论·音程",
    "chord": "理论·和弦",
    "scale": "理论·音阶",
    "harmony": "理论·调内和弦",
    "progression": "理论·和声进行",
    "staff": "理论·五线谱",
}
STATS_TIME_FILTERS = ("近 1 小时", "近 6 小时", "近 12 小时", "今天", "近 3 天", "近 7 天", "近 14 天", "近 30 天", "全部记录")


def _stats_time_scope(label: str, now: datetime | None = None) -> tuple[datetime | None, int]:
    current = now or datetime.now().astimezone()
    if current.tzinfo is None:
        current = current.astimezone()
    if label == "全部记录":
        return None, 30
    if label == "今天":
        return current.replace(hour=0, minute=0, second=0, microsecond=0), 1
    hours = {"近 1 小时": 1, "近 6 小时": 6, "近 12 小时": 12}
    if label in hours:
        return current - timedelta(hours=hours[label]), 1
    days = {"近 3 天": 3, "近 7 天": 7, "近 14 天": 14, "近 30 天": 30}
    selected_days = days.get(label, 7)
    first_day = (current - timedelta(days=selected_days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return first_day, selected_days


def _theory_session_label(topic: str, difficulty: int, options: dict[str, object] | None = None) -> str:
    settings = options or {}
    if topic == "harmony":
        root = str(settings.get("root") or "随机主音")
        scale = str(settings.get("scale_name", "自然大调"))
        size = "七和弦" if settings.get("chord_size") == "seventh" else "三和弦"
        direction = "和弦 → 功能级" if settings.get("direction") == "chord_to_degree" else "功能级 → 和弦"
        return f"{root} · {scale} · {size} · {direction}"
    if topic == "progression":
        root = str(settings.get("root") or "随机主音")
        direction = "和弦 → 功能级" if settings.get("direction") == "chords_to_function" else "功能级 → 和弦"
        return f"{root} · 自然大调 · {direction}"
    return THEORY_DIFFICULTIES[topic][difficulty]

try:
    import winsound
except ImportError:  # pragma: no cover - only relevant outside Windows
    winsound = None

try:
    from PIL import Image, ImageDraw, ImageTk
    HAVE_PIL = True
    # BOX is an exact 2x2 area average when downscaling 2x->1x: no ringing or
    # overshoot on high-contrast edges, unlike LANCZOS/BICUBIC sinc filters.
    # _DOWNSAMPLE = Image.Resampling.BOX if hasattr(Image, "Resampling") else Image.BOX
    _DOWNSAMPLE = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
except ImportError:  # pragma: no cover - optional dependency; falls back to aliased Tk drawing
    HAVE_PIL = False
    _DOWNSAMPLE = None


def _configure_native_fonts(root: tk.Misc) -> None:
    """Use skill-recommended fonts when present, with Windows-safe fallbacks."""
    global DISPLAY, FONT, MONO, VINTAGE
    families = set(tkfont.families(root))
    FONT = next(
        (name for name in ("Noto Sans SC", "Microsoft YaHei UI", "Segoe UI") if name in families),
        "TkDefaultFont",
    )
    MONO = next(
        (name for name in ("Cascadia Mono", "Fira Code", "Consolas") if name in families),
        "TkFixedFont",
    )
    DISPLAY = next(
        (name for name in ("Noto Serif SC", "STZhongsong", "Georgia") if name in families),
        FONT,
    )
    VINTAGE = next(
        (name for name in ("Bookman Old Style", "Georgia", "Rockwell") if name in families),
        DISPLAY,
    )


def _enable_high_dpi() -> None:
    """Let Windows size the Tk client area in physical pixels on scaled displays."""
    if sys.platform != "win32":
        return
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0:
            return
    except (AttributeError, OSError):
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


def _system_animations_enabled() -> bool:
    """Respect Windows' client-area animation accessibility preference."""
    if sys.platform != "win32":
        return True
    enabled = ctypes.c_int(1)
    try:
        success = ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)
        return bool(enabled.value) if success else True
    except (AttributeError, OSError):
        return True


def _hex_channels(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))  # type: ignore[return-value]


def _blend_color(start: str, end: str, amount: float) -> str:
    start_rgb, end_rgb = _hex_channels(start), _hex_channels(end)
    channels = tuple(round(a + (b - a) * amount) for a, b in zip(start_rgb, end_rgb))
    return "#" + "".join(f"{channel:02x}" for channel in channels)


def _animate_background(widget: tk.Widget, start: str, end: str) -> None:
    """Short color-only transition; never moves or resizes the widget."""
    previous_job = getattr(widget, "_color_job", None)
    if previous_job:
        try:
            widget.after_cancel(previous_job)
        except tk.TclError:
            pass
    if not ANIMATIONS_ENABLED:
        widget.configure(bg=end)
        return
    steps = 6

    def apply(step: int) -> None:
        try:
            if not widget.winfo_exists():
                return
            widget.configure(bg=_blend_color(start, end, step / steps))
            if step < steps:
                widget._color_job = widget.after(24, apply, step + 1)  # type: ignore[attr-defined]
        except tk.TclError:
            return

    apply(1)


class SunsetRule(tk.Canvas):
    """Thin three-tone rule used as the recurring sunset horizon motif."""

    def __init__(self, parent: tk.Misc, height: int = 3, **kwargs: object) -> None:
        super().__init__(parent, height=height, bg=COLORS["header"], highlightthickness=0, bd=0, **kwargs)
        self.bind("<Configure>", lambda _event: self.redraw())

    def redraw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), 1)
        height = max(self.winfo_height(), 1)
        stops = (
            (0.0, 0.54, COLORS["primary"]),
            (0.54, 0.82, COLORS["accent"]),
            (0.82, 1.0, COLORS["blue"]),
        )
        for start, end, color in stops:
            self.create_rectangle(width * start, 0, width * end, height, fill=color, outline="")


class GuitarPickMark(tk.Canvas):
    """Small guitar-pick brand mark drawn with native Canvas primitives."""

    def __init__(self, parent: tk.Misc, **kwargs: object) -> None:
        super().__init__(parent, width=40, height=40, bg=COLORS["header"], highlightthickness=0, bd=0, **kwargs)
        self.create_polygon(
            20,
            3,
            34,
            10,
            35,
            22,
            28,
            35,
            20,
            38,
            12,
            35,
            5,
            22,
            6,
            10,
            fill=COLORS["primary_dark"],
            outline=COLORS["accent"],
            width=2,
            smooth=True,
        )
        self.create_oval(14, 12, 26, 24, fill=COLORS["groove"], outline=COLORS["paper"], width=1)
        for offset in (-3, 0, 3):
            self.create_line(10, 29 + offset, 30, 29 + offset, fill=COLORS["paper"], width=1)


class SunsetFretMotif(tk.Canvas):
    """Low-cost analog sunset and guitar-neck illustration for the profile screen."""

    def __init__(self, parent: tk.Misc, **kwargs: object) -> None:
        super().__init__(parent, height=150, bg=COLORS["header"], highlightthickness=0, bd=0, **kwargs)
        self.bind("<Configure>", lambda _event: self.redraw())

    def redraw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), 360)
        height = max(self.winfo_height(), 140)
        sun_x, sun_y = width * 0.73, height * 0.46
        for radius, color in ((54, COLORS["primary_dark"]), (43, COLORS["primary"]), (30, COLORS["accent"])):
            self.create_oval(sun_x - radius, sun_y - radius, sun_x + radius, sun_y + radius, fill=color, outline="")

        neck_left, neck_right = 20, width - 20
        neck_top, neck_bottom = height * 0.48, height * 0.88
        self.create_rectangle(neck_left, neck_top, neck_right, neck_bottom, fill=COLORS["fretboard_dark"], outline=COLORS["brass"], width=2)
        for band in range(7):
            y1 = neck_top + (neck_bottom - neck_top) * band / 7
            y2 = neck_top + (neck_bottom - neck_top) * (band + 1) / 7
            self.create_rectangle(neck_left + 2, y1, neck_right - 2, y2, fill=_blend_color(COLORS["fretboard_dark"], COLORS["wood_grain"], band / 18), outline="")
        for fret in range(1, 10):
            x = neck_left + (neck_right - neck_left) * fret / 10
            self.create_line(x, neck_top, x, neck_bottom, fill=COLORS["brass"], width=2)
        for string in range(6):
            y = neck_top + (neck_bottom - neck_top) * (string + 0.5) / 6
            self.create_line(neck_left, y, neck_right, y, fill=COLORS["paper"], width=1)
        for fret in (3, 5, 7):
            x = neck_left + (neck_right - neck_left) * (fret + 0.5) / 10
            self.create_oval(x - 3, (neck_top + neck_bottom) / 2 - 3, x + 3, (neck_top + neck_bottom) / 2 + 3, fill=COLORS["accent"], outline="")


class AudioPlayer:
    """Non-blocking plucked-string pitch preview generated in memory."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._lock = threading.Lock()
        self._wav_cache: dict[tuple[int, int], bytes] = {}

    def play(self, midi_notes: list[int], duration_ms: int = 620) -> None:
        if not self.enabled or not midi_notes or winsound is None:
            return
        if not self._lock.acquire(blocking=False):
            return

        def worker() -> None:
            try:
                try:
                    for index, midi_note in enumerate(midi_notes):
                        duration = max(duration_ms, 520)
                        cache_key = (midi_note, duration)
                        audio = self._wav_cache.get(cache_key)
                        if audio is None:
                            audio = self._pluck_wav(midi_note, duration)
                            self._wav_cache[cache_key] = audio
                        winsound.PlaySound(audio, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
                        if index < len(midi_notes) - 1:
                            time.sleep(0.09)
                except (OSError, RuntimeError):
                    # Some Windows audio configurations do not expose Beep.
                    # Audio is optional, so training must continue silently.
                    pass
            finally:
                self._lock.release()

        threading.Thread(target=worker, daemon=True).start()

    @staticmethod
    def _pluck_wav(midi_note: int, duration_ms: int) -> bytes:
        """Synthesize a deterministic Karplus–Strong plucked-string tone."""
        sample_rate = 22_050
        frequency = 440 * 2 ** ((midi_note - 69) / 12)
        period = max(2, round(sample_rate / frequency))
        rng = random.Random(midi_note * 10_000 + duration_ms)
        ring = [rng.uniform(-1.0, 1.0) for _ in range(period)]
        sample_count = round(sample_rate * duration_ms / 1000)
        pcm: list[bytes] = []
        for sample_index in range(sample_count):
            ring_index = sample_index % period
            value = ring[ring_index]
            ring[ring_index] = 0.996 * 0.5 * (value + ring[(ring_index + 1) % period])
            attack = min(sample_index / max(sample_rate * 0.008, 1), 1.0)
            remaining = sample_count - sample_index
            release = min(remaining / max(sample_rate * 0.08, 1), 1.0)
            amplitude = max(-1.0, min(value * attack * release * 0.58, 1.0))
            pcm.append(struct.pack("<h", round(amplitude * 32_767)))
        output = io.BytesIO()
        with wave.open(output, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(b"".join(pcm))
        return output.getvalue()


def styled_button(
    parent: tk.Misc,
    text: str,
    command: Callable[[], None],
    *,
    primary: bool = False,
    width: int | None = None,
    compact: bool = False,
    selected: bool = False,
    danger: bool = False,
) -> tk.Button:
    if danger:
        background = COLORS["panel_2"]
        foreground = COLORS["bad"]
        active_background = COLORS["accent_dark"]
        hover_background = COLORS["panel_hover"]
    elif selected:
        background = COLORS["primary_dark"]
        foreground = COLORS["text"]
        active_background = COLORS["primary"]
        hover_background = COLORS["primary"]
    elif primary:
        background = COLORS["accent"]
        foreground = COLORS["bg"]
        active_background = COLORS["warning"]
        hover_background = COLORS["accent_hover"]
    else:
        background = COLORS["panel_2"]
        foreground = COLORS["text"]
        active_background = COLORS["panel_active"]
        hover_background = COLORS["panel_hover"]
    options: dict[str, object] = {
        "text": text,
        "command": command,
        "font": (FONT, 9 if compact else 10, "bold"),
        "bg": background,
        "fg": foreground,
        "activebackground": active_background,
        "activeforeground": foreground,
        "relief": "sunken" if selected else "raised",
        "overrelief": "ridge",
        "bd": 1,
        "cursor": "hand2",
        "padx": 11 if compact else 18,
        "pady": 7 if compact else 9,
        "highlightbackground": COLORS["line_bright"],
        "highlightcolor": COLORS["focus"],
        "highlightthickness": 1,
        "disabledforeground": COLORS["muted"],
        "takefocus": True,
    }
    if width is not None:
        options["width"] = width
    widget = tk.Button(parent, **options)

    def hover(background_value: str) -> None:
        if str(widget.cget("state")) != "disabled":
            _animate_background(widget, str(widget.cget("bg")), background_value)

    widget.bind("<Enter>", lambda _event: hover(hover_background), add="+")
    widget.bind("<Leave>", lambda _event: hover(background), add="+")
    widget.bind("<FocusIn>", lambda _event: widget.configure(highlightbackground=COLORS["focus"]), add="+")
    widget.bind("<FocusOut>", lambda _event: widget.configure(highlightbackground=COLORS["line_bright"]), add="+")
    return widget


def panel(
    parent: tk.Misc,
    padding: int = 18,
    *,
    background: str | None = None,
    border_color: str | None = None,
) -> tk.Frame:
    fill = background or COLORS["panel"]
    frame = tk.Frame(
        parent,
        bg=fill,
        padx=padding,
        pady=padding,
        highlightbackground=border_color or COLORS["line"],
        highlightthickness=1,
    )
    return frame


def make_metric_grid(
    parent: tk.Misc,
    values: list[tuple[str, str]],
    *,
    value_size: int = 19,
    padding: int = 16,
) -> tk.Frame:
    """Render consistent, shape-separated metric cards for results and reports."""
    background = str(parent.cget("bg"))
    host = tk.Frame(parent, bg=background)
    for index, (label, value) in enumerate(values):
        host.grid_columnconfigure(index, weight=1, uniform="metric")
        color = MODULE_COLORS[index % len(MODULE_COLORS)]
        card = panel(host, padding, border_color=COLORS["line"])
        card.grid(
            row=0,
            column=index,
            sticky="nsew",
            padx=(0 if index == 0 else 5, 0 if index == len(values) - 1 else 5),
        )
        tk.Frame(card, bg=color, width=4).pack(side="left", fill="y", padx=(0, 10))
        content = tk.Frame(card, bg=COLORS["panel"])
        content.pack(side="left", fill="both", expand=True)
        tk.Label(content, text=label.upper(), bg=COLORS["panel"], fg=COLORS["muted"], font=(MONO, 8, "bold")).pack(anchor="w")
        tk.Label(content, text=value, bg=COLORS["panel"], fg=COLORS["text"], font=(VINTAGE, value_size, "bold")).pack(anchor="w", pady=(6, 0))
    return host


def make_badge(
    parent: tk.Misc,
    text: str,
    tone: str = "info",
) -> tk.Label:
    palettes = {
        "info": (_blend_color(COLORS["panel"], COLORS["blue"], 0.22), COLORS["blue"]),
        "success": (_blend_color(COLORS["panel"], COLORS["good"], 0.22), COLORS["good"]),
        "warning": (_blend_color(COLORS["panel"], COLORS["accent"], 0.20), COLORS["accent"]),
        "primary": (_blend_color(COLORS["panel"], COLORS["primary"], 0.22), COLORS["primary_hover"]),
        "danger": (_blend_color(COLORS["panel"], COLORS["bad"], 0.20), COLORS["bad"]),
        "neutral": (COLORS["panel_2"], COLORS["muted"]),
    }
    background, foreground = palettes.get(tone, palettes["info"])
    return tk.Label(
        parent,
        text=text,
        bg=background,
        fg=foreground,
        font=(MONO, 8, "bold"),
        padx=9,
        pady=4,
    )


def bind_clickable_card(frame: tk.Frame, command: Callable[[], None]) -> None:
    """Make a dashboard card mouse/keyboard accessible without layout motion."""
    base_background = str(frame.cget("bg"))
    base_border = str(frame.cget("highlightbackground"))
    frame.configure(cursor="hand2", takefocus=True)
    hover_job: str | None = None

    def descendants(widget: tk.Misc) -> list[tk.Widget]:
        result: list[tk.Widget] = []
        for child in widget.winfo_children():
            if isinstance(child, tk.Button):
                continue
            result.append(child)
            result.extend(descendants(child))
        return result

    targets = [frame, *descendants(frame)]
    original_backgrounds = {
        target: str(target.cget("bg"))
        for target in targets
        if "background" in target.configure()
    }

    def set_hover(active: bool) -> None:
        frame.configure(
            highlightbackground=COLORS["primary"] if active else base_border,
        )
        for target in targets:
            try:
                target.configure(cursor="hand2")
                original = original_backgrounds.get(target)
                if original is not None:
                    target.configure(
                        bg=COLORS["panel_hover"]
                        if active and original == base_background
                        else original
                    )
            except tk.TclError:
                continue

    def pointer_is_inside() -> bool:
        try:
            target = frame.winfo_containing(frame.winfo_pointerx(), frame.winfo_pointery())
            while target is not None:
                if target == frame:
                    return True
                target = target.master
        except tk.TclError:
            return False
        return False

    def enter(_event: tk.Event[tk.Misc]) -> None:
        nonlocal hover_job
        if hover_job is not None:
            try:
                frame.after_cancel(hover_job)
            except tk.TclError:
                pass
            hover_job = None
        set_hover(True)

    def leave(_event: tk.Event[tk.Misc]) -> None:
        nonlocal hover_job

        def settle() -> None:
            nonlocal hover_job
            hover_job = None
            if not pointer_is_inside():
                set_hover(False)

        if hover_job is not None:
            try:
                frame.after_cancel(hover_job)
            except tk.TclError:
                pass
        hover_job = frame.after(20, settle)

    for target in targets:
        target.bind("<Enter>", enter, add="+")
        target.bind("<Leave>", leave, add="+")
        target.bind("<Button-1>", lambda _event: command(), add="+")
    frame.bind("<Return>", lambda _event: command(), add="+")
    frame.bind("<space>", lambda _event: command(), add="+")
    frame.bind("<FocusIn>", lambda _event: set_hover(True), add="+")
    frame.bind("<FocusOut>", lambda _event: set_hover(False), add="+")


def make_option(
    parent: tk.Misc,
    variable: tk.StringVar,
    values: list[str],
    width: int = 18,
    command: Callable[[str], None] | None = None,
) -> tk.Menubutton:
    widget = tk.Menubutton(parent, textvariable=variable)
    menu = tk.Menu(
        widget,
        tearoff=False,
        bg=COLORS["panel_2"],
        fg=COLORS["text"],
        activebackground=COLORS["primary_dark"],
        activeforeground=COLORS["text"],
        bd=0,
        font=(FONT, 10),
    )
    for value in values:
        def select(selected: str = value) -> None:
            variable.set(selected)
            if command is not None:
                command(selected)

        menu.add_command(label=value, command=select)
    widget.configure(
        menu=menu,
        font=(FONT, 10),
        bg=COLORS["panel_2"],
        fg=COLORS["text"],
        activebackground=COLORS["panel_hover"],
        activeforeground=COLORS["text"],
        highlightbackground=COLORS["line_bright"],
        highlightcolor=COLORS["focus"],
        highlightthickness=1,
        bd=1,
        width=width,
        anchor="w",
        indicatoron=True,
        relief="raised",
        cursor="hand2",
        padx=10,
        pady=7,
        takefocus=True,
    )
    widget.bind("<Enter>", lambda _event: _animate_background(widget, str(widget.cget("bg")), COLORS["panel_hover"]), add="+")
    widget.bind("<Leave>", lambda _event: _animate_background(widget, str(widget.cget("bg")), COLORS["panel_2"]), add="+")
    widget.bind("<FocusIn>", lambda _event: widget.configure(highlightbackground=COLORS["focus"]), add="+")
    widget.bind("<FocusOut>", lambda _event: widget.configure(highlightbackground=COLORS["line_bright"]), add="+")
    return widget


def make_entry(parent: tk.Misc, variable: tk.StringVar, width: int = 12) -> tk.Entry:
    return tk.Entry(
        parent,
        textvariable=variable,
        width=width,
        font=(FONT, 10),
        bg=COLORS["panel_2"],
        fg=COLORS["text"],
        insertbackground=COLORS["accent"],
        selectbackground=COLORS["accent_dark"],
        selectforeground=COLORS["text"],
        relief="sunken",
        bd=1,
        highlightbackground=COLORS["line_bright"],
        highlightcolor=COLORS["focus"],
        highlightthickness=1,
    )


def make_spinbox(
    parent: tk.Misc,
    variable: tk.StringVar,
    from_value: int = 0,
    to_value: int = 24,
    width: int = 5,
) -> tk.Spinbox:
    return tk.Spinbox(
        parent,
        from_=from_value,
        to=to_value,
        width=width,
        textvariable=variable,
        font=(FONT, 10),
        bg=COLORS["panel_2"],
        fg=COLORS["text"],
        insertbackground=COLORS["accent"],
        buttonbackground=COLORS["line"],
        relief="sunken",
        bd=1,
        highlightbackground=COLORS["line_bright"],
        highlightcolor=COLORS["focus"],
        highlightthickness=1,
    )


def make_checkbutton(
    parent: tk.Misc,
    text: str,
    variable: tk.BooleanVar,
    *,
    background: str | None = None,
) -> tk.Checkbutton:
    fill = background or COLORS["panel"]
    return tk.Checkbutton(
        parent,
        text=text,
        variable=variable,
        bg=fill,
        fg=COLORS["text"],
        activebackground=fill,
        activeforeground=COLORS["text"],
        selectcolor=COLORS["primary_dark"],
        font=(FONT, 9),
        cursor="hand2",
        relief="flat",
        bd=0,
        highlightbackground=fill,
        highlightcolor=COLORS["focus"],
        highlightthickness=1,
        takefocus=True,
        padx=3,
        pady=3,
    )


def make_radiobutton(
    parent: tk.Misc,
    text: str,
    variable: tk.Variable,
    value: object,
    *,
    background: str | None = None,
) -> tk.Radiobutton:
    fill = background or COLORS["panel"]
    return tk.Radiobutton(
        parent,
        text=text,
        variable=variable,
        value=value,
        bg=fill,
        fg=COLORS["text"],
        activebackground=fill,
        activeforeground=COLORS["text"],
        selectcolor=COLORS["primary_dark"],
        font=(FONT, 9),
        cursor="hand2",
        relief="flat",
        bd=0,
        highlightbackground=fill,
        highlightcolor=COLORS["focus"],
        highlightthickness=1,
        takefocus=True,
        padx=3,
        pady=3,
    )


def _visible_canvas_extent(actual: int, fallback: int) -> int:
    """Use the real allocated size once Tk has mapped the Canvas."""
    return fallback if actual <= 1 else actual


def _fretboard_vertical_geometry(canvas_height: int, reference_height: int | None) -> tuple[float, float]:
    """Return top and board height, optionally locking the vertical playing scale."""
    height = _visible_canvas_extent(canvas_height, 240)
    drawing_height = height if reference_height is None else min(height, max(reference_height, 240))
    offset = max((height - drawing_height) / 2, 0.0)
    return offset + 44.0, max(drawing_height - 82.0, 1.0)


def _fret_from_boundaries(boundaries: list[float], x: float, fret_start: int) -> int:
    """Map every visible cell, including open string and octave, to its fret."""
    column = bisect_right(boundaries, x) - 1
    column = min(max(column, 0), len(boundaries) - 2)
    return fret_start + column


# Visual tuning for FretboardCanvas (edit freely).
NECK_BODY_STRING_SPAN = 0.94  # string span as a fraction of local neck height
NECK_NUT_WIDTH_RATIO = 0.86   # neck width at the nut/headstock end vs the body end
NECK_EDGE_PADDING = 18        # neck extends this many px above/below the string span
# Physical string diameters (mm) for a standard electric set, index 0=6弦 ... 5=1弦.
STRING_DIAMETERS_MM = (1.07, 0.81, 0.61, 0.41, 0.28, 0.23)
STRING_WIDTH_SCALE = 1 / 0.23  # px per mm, so the 1st string renders at ~1px
BOARD_AA_SCALE = 5            # supersample factor for the PIL-rendered board layer
THIN_STRING_LIMIT = 0       # strings thinner than this (half-width sum) render as clean 1x lines


class _BoardPainter:
    """Draws the fretboard's board layer onto one of two backends.

    Tk mode paints straight onto the canvas: zero-dependency, but GDI gives
    every diagonal (the slanted strings, the tapered neck) jagged edges.
    PIL mode paints into a Pillow image supersampled at BOARD_AA_SCALE, which
    the caller LANCZOS-downscales, so the same shapes come out anti-aliased.
    Coordinates are always 1x canvas pixels; the PIL painter scales internally.
    Text/markers are never drawn here — they stay crisp Tk items.
    """

    def __init__(
        self,
        canvas: tk.Canvas,
        draw: ImageDraw.ImageDraw | None = None,
        scale: float = 1.0,
    ) -> None:
        self._canvas = canvas
        self._draw = draw
        self.scale = scale

    def polygon(
        self,
        points: list[tuple[float, float]],
        fill: str,
        outline: str = "",
        outline_width: int = 1,
    ) -> None:
        if self._draw is None:
            self._canvas.create_polygon(
                *[coord for point in points for coord in point],
                fill=fill,
                outline=outline,
                width=outline_width,
            )
            return
        scaled = [(x * self.scale, y * self.scale) for x, y in points]
        self._draw.polygon(scaled, fill=fill)
        if outline:
            self._draw.line(scaled + [scaled[0]], fill=outline, width=max(1, int(outline_width * self.scale)))

    def line(self, x1: float, y1: float, x2: float, y2: float, fill: str, width: int) -> None:
        if self._draw is None:
            self._canvas.create_line(x1, y1, x2, y2, fill=fill, width=width)
            return
        s = self.scale
        self._draw.line([(x1 * s, y1 * s), (x2 * s, y2 * s)], fill=fill, width=max(1, int(width * s)))

    def oval(self, cx: float, cy: float, radius: float, fill: str) -> None:
        if self._draw is None:
            self._canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=fill, outline="")
            return
        s = self.scale
        r = radius * s
        self._draw.ellipse([cx * s - r, cy * s - r, cx * s + r, cy * s + r], fill=fill)

    def string_band(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        half_w1: float,
        half_w2: float,
        color: str,
        background: str,
    ) -> None:
        """One tapered string. Under PIL a single polygon is enough — the final
        downscale anti-aliases it. Under Tk the long edges are feathered with
        color-blended rims as a cheap substitute. Thin strings never reach
        here; they are drawn as clean 1x lines in ``_draw_thin_strings``."""
        self.polygon(
            [(x1, y1 - half_w1), (x2, y2 - half_w2), (x2, y2 + half_w2), (x1, y1 + half_w1)],
            fill=color,
        )
        if self._draw is not None:
            return
        rim = max(0.3, min(0.7, (half_w1 + half_w2) * 0.2))
        for step, amount in ((2, 0.30), (1, 0.62)):
            self.polygon(
                [
                    (x1, y1 - half_w1 - step * rim),
                    (x2, y2 - half_w2 - step * rim),
                    (x2, y2 - half_w2 - (step - 1) * rim),
                    (x1, y1 - half_w1 - (step - 1) * rim),
                ],
                fill=_blend_color(background, color, amount),
            )
        for step, amount in ((0, 0.62), (1, 0.30)):
            self.polygon(
                [
                    (x1, y1 + half_w1 + step * rim),
                    (x2, y2 + half_w2 + step * rim),
                    (x2, y2 + half_w2 + (step + 1) * rim),
                    (x1, y1 + half_w1 + (step + 1) * rim),
                ],
                fill=_blend_color(background, color, amount),
            )


class FretboardCanvas(tk.Canvas):
    """Width-responsive fretboard with optional fixed vertical playing scale."""

    def __init__(
        self,
        parent: tk.Misc,
        theme: str = "acoustic",
        fret_spacing: str = "realistic",
        neck_width: str = "realistic",
        fixed_vertical_scale: bool = False,
        **kwargs: object,
    ) -> None:
        requested_height = int(kwargs.get("height", 330))
        super().__init__(
            parent,
            bg=COLORS["panel"],
            highlightbackground=COLORS["line"],
            highlightcolor=COLORS["focus"],
            highlightthickness=1,
            bd=0,
            takefocus=True,
            **kwargs,
        )
        self.fret_start = 0
        self.fret_end = 12
        self.markers: tuple[Marker, ...] = ()
        self.highlighted_string: int | None = None
        self.click_handler: Callable[[Position], None] | None = None
        self.theme = theme
        self.fret_spacing = fret_spacing
        self.neck_nut_ratio = 1.0 if neck_width == "equal" else NECK_NUT_WIDTH_RATIO
        self._vertical_reference_height = requested_height if fixed_vertical_scale else None
        self.keyboard_position: Position | None = None
        self._geometry = (78.0, 44.0, 1.0, 1.0)
        self._x_boundaries: list[float] = [78.0, 79.0]
        self._board_photo: tk.PhotoImage | None = None
        self._board_key: tuple[object, ...] | None = None
        self.bind("<Configure>", lambda _event: self.redraw())
        self.bind("<Button-1>", self._on_click)
        self.bind("<FocusIn>", lambda _event: self.redraw())
        self.bind("<FocusOut>", lambda _event: self.redraw())
        self.bind("<Left>", self._on_key)
        self.bind("<Right>", self._on_key)
        self.bind("<Up>", self._on_key)
        self.bind("<Down>", self._on_key)
        self.bind("<Return>", self._on_key)
        self.bind("<space>", self._on_key)

    def set_theme(self, theme: str) -> None:
        self.theme = theme if theme in ("acoustic", "electric") else "acoustic"
        self.redraw()

    def set_fret_spacing(self, fret_spacing: str) -> None:
        self.fret_spacing = fret_spacing if fret_spacing in ("realistic", "equal") else "realistic"
        self.redraw()

    def set_neck_width(self, neck_width: str) -> None:
        self.neck_nut_ratio = 1.0 if neck_width == "equal" else NECK_NUT_WIDTH_RATIO
        self.redraw()

    def show_question(
        self,
        fret_start: int,
        fret_end: int,
        markers: tuple[Marker, ...],
        highlighted_string: int | None,
        click_handler: Callable[[Position], None] | None,
    ) -> None:
        self.fret_start = fret_start
        self.fret_end = fret_end
        self.markers = markers
        self.highlighted_string = highlighted_string
        self.click_handler = click_handler
        self.configure(cursor="hand2" if click_handler else "arrow")
        if click_handler is not None:
            self.focus_set()
        self.keyboard_position = None
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        self._compute_layout()
        width, height = self._canvas_size()
        colors = self._board_colors()
        if HAVE_PIL and self.neck_nut_ratio < 1.0:
            self.create_image(0, 0, anchor="nw", image=self._board_image(width, height, colors))
        else:
            self._draw_board_shapes(_BoardPainter(self), colors)
            self._draw_thin_strings(_BoardPainter(self))
        self._draw_overlays()

    def _canvas_size(self) -> tuple[int, int]:
        return (
            _visible_canvas_extent(self.winfo_width(), 500),
            _visible_canvas_extent(self.winfo_height(), 240),
        )

    def _compute_layout(self) -> None:
        width, height = self._canvas_size()
        left, right = 78.0, 26.0
        top, board_height = _fretboard_vertical_geometry(height, self._vertical_reference_height)
        board_width = width - left - right
        weights = []
        for fret in range(self.fret_start, self.fret_end + 1):
            if self.fret_spacing == "equal":
                weights.append(1.0)
            elif fret == 0:
                weights.append((1 - 2 ** (-1 / 12)) * 0.72)
            else:
                weights.append(2 ** (-(fret - 1) / 12) - 2 ** (-fret / 12))
        total_weight = sum(weights) or 1.0
        self._x_boundaries = [left]
        for weight in weights:
            self._x_boundaries.append(self._x_boundaries[-1] + board_width * weight / total_weight)
        self._geometry = (left, top, board_width, board_height)

    def _board_colors(self) -> tuple[str, ...]:
        if self.theme == "electric":
            return ("#34252a", COLORS["shadow"], COLORS["brass"], COLORS["blue"], "#d3ccb3", COLORS["panel_active"])
        return (COLORS["fretboard_dark"], COLORS["shadow"], COLORS["brass"], COLORS["accent"], "#bfad6f", COLORS["wood_grain"])

    def _board_image(self, width: int, height: int, colors: tuple[str, ...]) -> tk.PhotoImage:
        """Render (or reuse) the anti-aliased board layer as a cached photo.

        The key covers geometry plus every resolved color that reaches the
        image, so a palette change or resize can never leave a stale board on
        screen. Within one question only the 1x overlay items change, so
        per-click redraws stay cheap.
        """
        key = (
            int(width), int(height), self.fret_start, self.fret_end, self.highlighted_string, self.fret_spacing,
        ) + colors + (COLORS["paper"], COLORS["plain_string"], COLORS["panel"])
        if key == self._board_key and self._board_photo is not None:
            return self._board_photo
        scale = BOARD_AA_SCALE
        image = Image.new("RGB", (int(width * scale), int(height * scale)), COLORS["panel"])
        painter = _BoardPainter(self, draw=ImageDraw.Draw(image), scale=scale)
        self._draw_board_shapes(painter, colors)
        image = image.resize((int(width), int(height)), _DOWNSAMPLE)
        # Thin strings are drawn here at 1x, after the downscale: a sub-2px
        # polygon in the supersampled image wobbles in thickness (see
        # _draw_thin_strings), so they get a clean uniform-width line instead.
        self._draw_thin_strings(_BoardPainter(self, draw=ImageDraw.Draw(image), scale=1.0))
        self._board_photo = ImageTk.PhotoImage(image)
        self._board_key = key
        return self._board_photo

    def _draw_board_shapes(self, painter: _BoardPainter, colors: tuple[str, ...]) -> None:
        board_fill, board_edge, fret_color, dot_color, wound_string, grain_target = colors
        left, top, board_width, board_height = self._geometry
        center_y = top + board_height / 2
        neck_left_half = self._neck_half(left)
        neck_right_half = self._neck_half(left + board_width)
        highlight_fill = "#3f625d"

        painter.polygon(
            [
                (left, center_y - neck_left_half),
                (left + board_width, center_y - neck_right_half),
                (left + board_width, center_y + neck_right_half),
                (left, center_y + neck_left_half),
            ],
            fill=board_fill,
            outline=board_edge,
            outline_width=3,
        )
        band_count = 9
        inset = 3
        for band in range(band_count):
            start_fraction = band / band_count
            end_fraction = (band + 1) / band_count
            amount = 0.10 + (band % 3) * 0.035
            painter.polygon(
                [
                    (left + inset, center_y - neck_left_half + 2 * neck_left_half * start_fraction),
                    (left + board_width - inset, center_y - neck_right_half + 2 * neck_right_half * start_fraction),
                    (left + board_width - inset, center_y - neck_right_half + 2 * neck_right_half * end_fraction),
                    (left + inset, center_y - neck_left_half + 2 * neck_left_half * end_fraction),
                ],
                fill=_blend_color(board_fill, grain_target, amount),
            )

        if self.highlighted_string is not None:
            y_left = self._string_y(self.highlighted_string, left)
            y_right = self._string_y(self.highlighted_string, left + board_width)
            left_gap = self._string_gap(left)
            right_gap = self._string_gap(left + board_width)
            painter.polygon(
                [
                    (left, y_left - left_gap * 0.38),
                    (left + board_width, y_right - right_gap * 0.38),
                    (left + board_width, y_right + right_gap * 0.38),
                    (left, y_left + left_gap * 0.38),
                ],
                fill=highlight_fill,
            )

        for column, x in enumerate(self._x_boundaries):
            line_width = 2
            color = fret_color
            if self.fret_start == 0 and column == 1:
                line_width = 6
                color = COLORS["paper"]
            half = self._neck_half(x)
            painter.line(x, center_y - half, x, center_y + half, fill=color, width=line_width)

        for index, fret in enumerate(range(self.fret_start, self.fret_end + 1)):
            x = (self._x_boundaries[index] + self._x_boundaries[index + 1]) / 2
            if fret in (3, 5, 7, 9, 12, 15, 17, 19, 21, 24):
                radius = 8
                if fret in (12, 24):
                    # Double inlays align with the B string (2弦) and A string (5弦).
                    painter.oval(x, self._string_y(4, x), radius, dot_color)
                    painter.oval(x, self._string_y(1, x), radius, dot_color)
                else:
                    painter.oval(x, center_y, radius, dot_color)

        for visual_row in range(6):
            string_index = 5 - visual_row
            y_left = self._string_y(string_index, left)
            y_right = self._string_y(string_index, left + board_width)
            half_l = self._string_width(string_index) * self._neck_scale(left) / 2
            half_r = self._string_width(string_index) * self._neck_scale(left + board_width) / 2
            if half_l + half_r <= THIN_STRING_LIMIT:
                continue  # drawn as a clean 1x line in _draw_thin_strings
            current_string_color = wound_string if string_index <= 3 else COLORS["plain_string"]
            string_bg = highlight_fill if string_index == self.highlighted_string else board_fill
            painter.string_band(
                left, y_left, left + board_width, y_right,
                half_l, half_r, current_string_color, string_bg,
            )

    def _draw_thin_strings(self, painter: _BoardPainter) -> None:
        """Draw the near-1px strings as uniform-width lines at the final 1x
        resolution. A sub-2px polygon in the supersampled image fills an
        uneven number of scanline rows per column, which survives the downscale
        as visible thickness wobble; a 1px line is exactly one pixel everywhere.
        Only plain strings are thin enough to reach here, so the wound color is
        never needed."""
        left, _, board_width, _ = self._geometry
        for visual_row in range(6):
            string_index = 5 - visual_row
            half_l = self._string_width(string_index) * self._neck_scale(left) / 2
            half_r = self._string_width(string_index) * self._neck_scale(left + board_width) / 2
            if half_l + half_r > THIN_STRING_LIMIT:
                continue
            painter.line(
                left, self._string_y(string_index, left),
                left + board_width, self._string_y(string_index, left + board_width),
                fill=COLORS["plain_string"],
                width=max(1, int(round(half_l + half_r))),
            )

    def _draw_overlays(self) -> None:
        """Crisp 1x items on top of the board layer: numbers, labels, markers,
        keyboard focus. These change every click/answer, so they are never
        rasterized into the cached board image."""
        left, top, *_ = self._geometry

        for index, fret in enumerate(range(self.fret_start, self.fret_end + 1)):
            x = (self._x_boundaries[index] + self._x_boundaries[index + 1]) / 2
            self.create_text(x, top - 27, text=str(fret), fill=COLORS["muted"], font=(FONT, 9))

        for visual_row in range(6):
            string_index = 5 - visual_row
            y_left = self._string_y(string_index, left)
            label = f"{STRING_NUMBERS[string_index]}弦 {OPEN_STRING_NAMES[string_index]}"
            self.create_text(
                left - 10,
                y_left,
                text=label,
                anchor="e",
                fill=COLORS["focus"] if string_index == self.highlighted_string else COLORS["text"],
                font=(FONT, 9, "bold" if string_index == self.highlighted_string else "normal"),
            )

        for marker in self.markers:
            x, y = self._position_center(marker.position)
            if marker.role == "primary":
                fill = COLORS["accent"]
            elif marker.role == "hint":
                fill = COLORS["paper"]
            else:
                fill = COLORS["blue"]
            cell_width = self._x_boundaries[marker.position.fret - self.fret_start + 1] - self._x_boundaries[marker.position.fret - self.fret_start]
            radius = min(17, max(11 if marker.role == "hint" else 12, cell_width * 0.25))
            self.create_oval(x - radius, y - radius, x + radius, y + radius, fill=fill, outline=COLORS["bg"], width=2)
            self.create_text(x, y, text=marker.label, fill=COLORS["bg"], font=(FONT, 9 if marker.role == "hint" else 10, "bold"))

        if self.click_handler is not None and self.keyboard_position is not None and self.focus_get() == self:
            x, y = self._position_center(self.keyboard_position)
            column = self.keyboard_position.fret - self.fret_start
            x1 = self._x_boundaries[column] + 3
            x2 = self._x_boundaries[column + 1] - 3
            half_gap = self._string_gap(x) * 0.36
            self.create_rectangle(
                x1,
                y - half_gap,
                x2,
                y + half_gap,
                outline=COLORS["focus"],
                width=2,
                dash=(4, 3),
            )

    def _position_center(self, position: Position) -> tuple[float, float]:
        column = position.fret - self.fret_start
        x = (self._x_boundaries[column] + self._x_boundaries[column + 1]) / 2
        return x, self._string_y(position.string, x)

    def _neck_half(self, x: float) -> float:
        """Local half-height of the tapered neck; narrower near the nut (left)."""
        left, _top, board_width, board_height = self._geometry
        body_half = (board_height + 2 * NECK_EDGE_PADDING) * 0.5
        progress = (x - left) / max(board_width, 1.0)
        return body_half * (self.neck_nut_ratio + progress * (1 - self.neck_nut_ratio))

    def _string_gap(self, x: float) -> float:
        return 2 * self._neck_half(x) * NECK_BODY_STRING_SPAN / 5

    def _string_width(self, string_index: int) -> float:
        return max(1.0, STRING_DIAMETERS_MM[string_index] * STRING_WIDTH_SCALE)

    def _string_y(self, string: int, x: float) -> float:
        left, top, board_width, board_height = self._geometry
        center = top + board_height / 2
        visual_offset = (5 - string) - 2.5
        return center + visual_offset * self._string_gap(x)

    def _neck_scale(self, x: float) -> float:
        """Local neck width as a fraction of the body-end width (1.0 at the body end)."""
        left, _top, board_width, _board_height = self._geometry
        progress = (x - left) / max(board_width, 1.0)
        return self.neck_nut_ratio + progress * (1 - self.neck_nut_ratio)

    def _on_click(self, event: tk.Event) -> None:
        if self.click_handler is None:
            return
        self.focus_set()
        left, top, board_width, board_height = self._geometry
        if not (left <= event.x <= left + board_width and top - 18 <= event.y <= top + board_height + 18):
            return
        string = min(range(6), key=lambda index: abs(self._string_y(index, event.x) - event.y))
        position = Position(string, _fret_from_boundaries(self._x_boundaries, event.x, self.fret_start))
        self.keyboard_position = position
        self.redraw()
        self.click_handler(position)

    def _on_key(self, event: tk.Event) -> str:
        if self.click_handler is None:
            return "break"
        if self.keyboard_position is None:
            self.keyboard_position = Position(self.highlighted_string or 0, self.fret_start)
        string, fret = self.keyboard_position.string, self.keyboard_position.fret
        if event.keysym == "Left":
            fret = max(self.fret_start, fret - 1)
        elif event.keysym == "Right":
            fret = min(self.fret_end, fret + 1)
        elif event.keysym == "Up":
            string = min(5, string + 1)
        elif event.keysym == "Down":
            string = max(0, string - 1)
        elif event.keysym in ("Return", "space"):
            self.click_handler(self.keyboard_position)
            return "break"
        self.keyboard_position = Position(string, fret)
        self.redraw()
        return "break"


def _heat_color(risk: float) -> str:
    """Blend oxidized teal to sunset coral; cells also carry numeric labels."""
    value = min(max(risk, 0.0), 1.0)
    low = (48, 100, 94)
    high = (181, 76, 54)
    rgb = tuple(round(start + (end - start) * value) for start, end in zip(low, high))
    return "#" + "".join(f"{channel:02x}" for channel in rgb)


def _heatmap_columns(width: int, item_count: int) -> int:
    """Keep six heatmap targets in two readable rows at supported window widths."""
    if item_count <= 1:
        return 1
    return min(3 if width >= 360 else 2, item_count)


def _uses_compact_header(width: int) -> bool:
    return width < 1050


def _guided_path_string(question: Question, path_index: int) -> int | None:
    """Return the next string hint for sweep paths without revealing a fret."""
    if (
        question.task == "path"
        and question.metadata.get("path_style") == "sweep"
        and 0 <= path_index < len(question.path_positions)
    ):
        return question.path_positions[path_index].string
    return question.highlighted_string


class ActivityChart(tk.Canvas):
    def __init__(self, parent: tk.Misc, activity: list[tuple[str, int]], scope_label: str = "近 7 天", **kwargs: object) -> None:
        super().__init__(parent, bg=COLORS["panel"], highlightbackground=COLORS["line"], highlightthickness=1, **kwargs)
        self.activity = activity
        self.scope_label = scope_label
        self.bind("<Configure>", lambda _event: self.redraw())

    def redraw(self) -> None:
        self.delete("all")
        width = _visible_canvas_extent(self.winfo_width(), 280)
        height = _visible_canvas_extent(self.winfo_height(), 180)
        self.create_text(16, 16, text=f"训练量 · {self.scope_label}", anchor="nw", fill=COLORS["text"], font=(DISPLAY, 12, "bold"))
        date_range = ""
        if self.activity:
            first_day = self.activity[0][0][5:].replace("-", "/")
            last_day = self.activity[-1][0][5:].replace("-", "/")
            date_range = f"  //  {first_day} - {last_day}"
        self.create_text(16, 42, text=f"每日完成题数{date_range}", anchor="nw", fill=COLORS["muted"], font=(FONT, 9))
        left, right, top, bottom = 34, 16, 70, 34
        chart_width, chart_height = width - left - right, height - top - bottom
        maximum = max((count for _day, count in self.activity), default=0)
        maximum = max(maximum, 1)
        count = max(len(self.activity), 1)
        slot = chart_width / count
        for fraction in (0.0, 0.5, 1.0):
            y = top + chart_height * (1 - fraction)
            self.create_line(left, y, width - right, y, fill=COLORS["line"], dash=(2, 5))
        for index, (day, value) in enumerate(self.activity):
            bar_width = max(8, slot * 0.58)
            x = left + slot * index + slot / 2
            bar_height = chart_height * value / maximum
            bar_top = top + chart_height - bar_height
            if value:
                self.create_rectangle(x - bar_width / 2 + 2, bar_top + 3, x + bar_width / 2 + 2, top + chart_height + 2, fill=COLORS["shadow"], outline="")
                segment_colors = (COLORS["primary_dark"], COLORS["primary"], COLORS["accent"])
                for segment, color in enumerate(segment_colors):
                    y1 = bar_top + bar_height * segment / 3
                    y2 = bar_top + bar_height * (segment + 1) / 3
                    self.create_rectangle(x - bar_width / 2, y1, x + bar_width / 2, y2, fill=color, outline="")
            else:
                self.create_rectangle(x - bar_width / 2, top + chart_height - 3, x + bar_width / 2, top + chart_height, fill=COLORS["line"], outline="")
            if value:
                self.create_text(x, top + chart_height - bar_height - 9, text=str(value), fill=COLORS["text"], font=(MONO, 8, "bold"))
            label_step = max(1, math.ceil(len(self.activity) / 7))
            if index % label_step == 0 or index == len(self.activity) - 1:
                self.create_text(x, height - 18, text=day[-2:], fill=COLORS["muted"], font=(MONO, 8))
        self.create_line(left, top + chart_height, width - right, top + chart_height, fill=COLORS["line"], width=1)


class ResponseTrendChart(tk.Canvas):
    def __init__(self, parent: tk.Misc, attempts: list[dict[str, object]], **kwargs: object) -> None:
        super().__init__(parent, bg=COLORS["panel"], highlightbackground=COLORS["line"], highlightthickness=1, **kwargs)
        self.attempts = attempts[-30:]
        self._trend_points: list[tuple[float, float]] = []
        self._hover_index: int | None = None
        self.bind("<Configure>", lambda _event: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", lambda _event: self._clear_tooltip())

    def redraw(self) -> None:
        self.delete("all")
        self._trend_points = []
        self._hover_index = None
        width = _visible_canvas_extent(self.winfo_width(), 420)
        height = _visible_canvas_extent(self.winfo_height(), 180)
        self.create_text(16, 16, text="反应时间监测", anchor="nw", fill=COLORS["text"], font=(DISPLAY, 12, "bold"))
        self.create_text(16, 42, text="最近 30 题 · ○ 首答正确 / ◇ 有纠错", anchor="nw", fill=COLORS["muted"], font=(FONT, 9))
        if not self.attempts:
            self.create_text(width / 2, height / 2, text="完成训练后生成趋势线", fill=COLORS["muted"], font=(FONT, 10))
            return
        values = [max(int(item.get("response_ms", 0)) / 1000, 0.0) for item in self.attempts]
        left, right, top, bottom = 48, 18, 70, 28
        chart_width, chart_height = width - left - right, height - top - bottom
        y_max = max(2.0, max(values) * 1.12)
        for fraction in (0.0, 0.5, 1.0):
            y = top + chart_height * (1 - fraction)
            self.create_line(left, y, width - right, y, fill=COLORS["line"], dash=(2, 4))
            self.create_text(left - 7, y, text=f"{y_max * fraction:.1f}s", anchor="e", fill=COLORS["muted"], font=(FONT, 8))
        points: list[tuple[float, float]] = []
        denominator = max(len(values) - 1, 1)
        for index, value in enumerate(values):
            x = left + chart_width * index / denominator
            y = top + chart_height * (1 - value / y_max)
            points.append((x, y))
        if len(points) > 1:
            flat_points = [coordinate for point in points for coordinate in point]
            area_points = [points[0][0], top + chart_height, *flat_points, points[-1][0], top + chart_height]
            self.create_polygon(*area_points, fill=COLORS["chart_fill"], outline="", smooth=True)
            self.create_line(*flat_points, fill=COLORS["accent"], width=3, smooth=True)
        self._trend_points = points
        for index, (point, item) in enumerate(zip(points, self.attempts)):
            color = COLORS["good"] if item.get("first_try_correct") else COLORS["bad"]
            x, y = point
            if item.get("first_try_correct"):
                self.create_oval(x - 5, y - 5, x + 5, y + 5, fill=color, outline=COLORS["paper"], width=1)
            else:
                self.create_polygon(x, y - 6, x + 6, y, x, y + 6, x - 6, y, fill=color, outline=COLORS["paper"], width=1)
        self.create_text(width - right, height - 10, text=f"第 {len(values)} 题", anchor="e", fill=COLORS["muted"], font=(FONT, 8))

    def _on_motion(self, event: tk.Event) -> None:
        """Show one stable tooltip without creating item enter/leave feedback loops."""
        if not self._trend_points:
            return
        nearest = min(
            range(len(self._trend_points)),
            key=lambda index: (self._trend_points[index][0] - event.x) ** 2 + (self._trend_points[index][1] - event.y) ** 2,
        )
        point_x, point_y = self._trend_points[nearest]
        hover_index = nearest if (point_x - event.x) ** 2 + (point_y - event.y) ** 2 <= 144 else None
        if hover_index == self._hover_index:
            return
        self._clear_tooltip()
        if hover_index is not None:
            self._hover_index = hover_index
            self._show_tooltip(hover_index, point_x, point_y)

    def _clear_tooltip(self) -> None:
        self.delete("trend_tooltip")
        self._hover_index = None

    def _show_tooltip(self, index: int, x: float, y: float) -> None:
        item = self.attempts[index]
        target = str(item.get("target_label") or item.get("answer_label") or "未分类")
        target = target if len(target) <= 24 else target[:23] + "…"
        mode = str(item.get("mode") or "未分类")
        response = int(item.get("response_ms", 0)) / 1000
        errors = int(item.get("wrong_count", 0))
        text_value = f"第 {index + 1} 题 · {mode}\n{target}\n{response:.2f}s · {errors} 次错误"
        box_width, box_height = 170, 62
        left = min(max(x - box_width / 2, 8), max(self.winfo_width() - box_width - 8, 8))
        top = y - box_height - 12 if y > 92 else y + 12
        top = min(max(top, 8), max(self.winfo_height() - box_height - 8, 8))
        self.create_rectangle(left + 3, top + 4, left + box_width + 3, top + box_height + 4, fill=COLORS["shadow"], outline="", tags=("trend_tooltip",), state="disabled")
        self.create_rectangle(left, top, left + box_width, top + box_height, fill=COLORS["header"], outline=COLORS["accent"], width=1, tags=("trend_tooltip",), state="disabled")
        self.create_text(left + 8, top + 7, text=text_value, anchor="nw", justify="left", fill=COLORS["text"], font=(FONT, 8), tags=("trend_tooltip",), state="disabled")


class WeakTargetHeatmap(tk.Canvas):
    def __init__(
        self,
        parent: tk.Misc,
        targets: list[tuple[str, dict[str, object]]],
        metric: str,
        **kwargs: object,
    ) -> None:
        super().__init__(parent, bg=COLORS["panel"], highlightbackground=COLORS["line"], highlightthickness=1, **kwargs)
        self.targets = targets
        self.metric = metric
        self.bind("<Configure>", lambda _event: self.redraw())

    def redraw(self) -> None:
        self.delete("all")
        width = _visible_canvas_extent(self.winfo_width(), 600)
        height = _visible_canvas_extent(self.winfo_height(), 220)
        if self.metric == "accuracy":
            title = "正确率热力图"
            subtitle = "按首答失误排序 · 越暖越容易答错"
            ordered = sorted(self.targets, key=lambda item: float(item[1].get("first_try_rate", 0)))[:6]
        else:
            title = "反应时间热力图"
            subtitle = "按平均反应排序 · 越暖思考越久"
            ordered = sorted(self.targets, key=lambda item: float(item[1].get("average_ms", 0)), reverse=True)[:6]
        self.create_text(16, 14, text=title, anchor="nw", fill=COLORS["text"], font=(DISPLAY, 12, "bold"))
        self.create_text(16, 39, text=subtitle, anchor="nw", fill=COLORS["muted"], font=(FONT, 9))
        self.create_rectangle(width - 132, 18, width - 92, 28, fill=_heat_color(0), outline="")
        self.create_rectangle(width - 92, 18, width - 52, 28, fill=_heat_color(1), outline="")
        self.create_text(width - 138, 23, text="熟练", anchor="e", fill=COLORS["muted"], font=(FONT, 8))
        self.create_text(width - 46, 23, text="薄弱", anchor="w", fill=COLORS["muted"], font=(FONT, 8))
        if not ordered:
            self.create_text(width / 2, height / 2, text="暂无足够数据", fill=COLORS["muted"], font=(FONT, 10))
            return
        columns = _heatmap_columns(width, len(ordered))
        rows = (len(ordered) + columns - 1) // columns
        gap, left, right, top, bottom = 8, 16, 16, 66, 14
        cell_width = (width - left - right - gap * (columns - 1)) / columns
        cell_height = (height - top - bottom - gap * (rows - 1)) / max(rows, 1)
        for index, (target, stats) in enumerate(ordered):
            row, column = divmod(index, columns)
            x1 = left + column * (cell_width + gap)
            y1 = top + row * (cell_height + gap)
            x2, y2 = x1 + cell_width, y1 + cell_height
            first_try = float(stats.get("first_try_rate", 0))
            average = float(stats.get("average_ms", 0)) / 1000
            risk = (1 - first_try / 100) if self.metric == "accuracy" else min(average / 10, 1)
            self.create_rectangle(x1, y1, x2, y2, fill=_heat_color(risk), outline=COLORS["line_bright"], width=1)
            display_target = target if len(target) <= 10 else target[:9] + "…"
            self.create_text(x1 + 9, y1 + 9, text=display_target, anchor="nw", fill=COLORS["text"], font=(FONT, 9, "bold"))
            questions = int(stats.get("questions", 0))
            detail = f"首答 {first_try:.0f}% · {questions}题" if self.metric == "accuracy" else f"平均 {average:.1f}s · {questions}题"
            self.create_text(
                x1 + 9,
                y2 - 9,
                text=detail,
                anchor="sw",
                fill=COLORS["paper"],
                font=(MONO, 7),
            )


class CircleOfFifthsCanvas(tk.Canvas):
    """Compact major/minor circle-of-fifths reference."""

    KEYS = (
        ("C", "Am", "0"),
        ("G", "Em", "1#"),
        ("D", "Bm", "2#"),
        ("A", "F#m", "3#"),
        ("E", "C#m", "4#"),
        ("B", "G#m", "5#"),
        ("F#/Gb", "D#m/Ebm", "6#/6b"),
        ("Db", "Bbm", "5b"),
        ("Ab", "Fm", "4b"),
        ("Eb", "Cm", "3b"),
        ("Bb", "Gm", "2b"),
        ("F", "Dm", "1b"),
    )

    def __init__(self, parent: tk.Misc, **kwargs: object) -> None:
        super().__init__(parent, bg=COLORS["panel"], highlightthickness=0, **kwargs)
        self.bind("<Configure>", lambda _event: self.redraw())

    def redraw(self) -> None:
        self.delete("all")
        width, height = max(self.winfo_width(), 700), max(self.winfo_height(), 220)
        center_x, center_y = width / 2, height / 2 + 4
        outer_radius = min(width * 0.34, max((height - 80) / 2, 90))
        inner_radius = outer_radius * 0.62
        compact = outer_radius < 140
        node_half_width = 24 if compact else 29
        node_half_height = 19 if compact else 22
        major_font_size = 7 if compact else 9
        self.create_oval(center_x - outer_radius - 34, center_y - outer_radius - 34, center_x + outer_radius + 34, center_y + outer_radius + 34, outline=COLORS["line"], width=2)
        for index, (major, minor, signature) in enumerate(self.KEYS):
            angle = math.radians(-90 + index * 30)
            outer_x = center_x + math.cos(angle) * outer_radius
            outer_y = center_y + math.sin(angle) * outer_radius
            inner_x = center_x + math.cos(angle) * inner_radius
            inner_y = center_y + math.sin(angle) * inner_radius
            major_label = major.replace("/", "\n") if compact else major
            minor_label = minor.replace("/", "\n") if compact else minor
            major_y = outer_y - 6 if compact and "\n" in major_label else outer_y - 4
            self.create_oval(outer_x - node_half_width, outer_y - node_half_height, outer_x + node_half_width, outer_y + node_half_height, fill=COLORS["panel_2"], outline=COLORS["accent"], width=1)
            self.create_text(outer_x, major_y, text=major_label, fill=COLORS["text"], font=(FONT, major_font_size, "bold"), justify="center")
            self.create_text(outer_x, outer_y + 12, text=signature, fill=COLORS["muted"], font=(FONT, 6 if compact else 7))
            self.create_text(inner_x, inner_y, text=minor_label, fill=COLORS["blue"], font=(FONT, 7 if compact else 8, "bold"), justify="center")
        self.create_text(20, 18, text="顺时针升号增加 · 逆时针降号增加", anchor="nw", fill=COLORS["muted"], font=(FONT, 9))


class StaffNotationCanvas(tk.Canvas):
    """Compact treble-staff renderer for guitar reading drills."""

    def __init__(self, parent: tk.Misc, **kwargs: object) -> None:
        super().__init__(
            parent,
            bg=COLORS["panel_2"],
            highlightbackground=COLORS["line_bright"],
            highlightthickness=1,
            bd=0,
            **kwargs,
        )
        self.note = "C4"
        self.bind("<Configure>", lambda _event: self.redraw())

    def show_note(self, note: str) -> None:
        parse_staff_note(note)
        self.note = note
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        width = _visible_canvas_extent(self.winfo_width(), 760)
        height = _visible_canvas_extent(self.winfo_height(), 150)
        left, right = 92.0, width - 34.0
        gap = min(15.0, max(11.0, (height - 58.0) / 8.0))
        center_y = height / 2 + 2
        top = center_y - gap * 2
        bottom = center_y + gap * 2
        for index in range(5):
            y = top + index * gap
            self.create_line(left, y, right, y, fill=COLORS["paper"], width=1)
        self.create_line(left, top, left, bottom, fill=COLORS["brass"], width=2)
        self.create_text(
            left + 27,
            center_y + 1,
            text="𝄞",
            fill=COLORS["accent"],
            font=("Segoe UI Symbol", max(34, int(gap * 3.7))),
        )

        letter, accidental, octave, _midi = parse_staff_note(self.note)
        e4_index = 4 * 7 + 2
        note_index = octave * 7 + LETTER_INDEX[letter]
        staff_step = note_index - e4_index
        note_y = bottom - staff_step * gap / 2
        note_x = max(left + 126, width * 0.5)
        for ledger_step in range(-2, staff_step - 1, -2):
            ledger_y = bottom - ledger_step * gap / 2
            self.create_line(note_x - 20, ledger_y, note_x + 20, ledger_y, fill=COLORS["paper"], width=1)
        for ledger_step in range(10, staff_step + 1, 2):
            ledger_y = bottom - ledger_step * gap / 2
            self.create_line(note_x - 20, ledger_y, note_x + 20, ledger_y, fill=COLORS["paper"], width=1)
        if accidental:
            self.create_text(note_x - 24, note_y, text=accidental, fill=COLORS["blue"], font=(DISPLAY, 20, "bold"))
        self.create_oval(note_x - 9, note_y - 6, note_x + 9, note_y + 6, fill=COLORS["text"], outline=COLORS["text"])
        stem_up = staff_step < 4
        stem_x = note_x + 8 if stem_up else note_x - 8
        stem_end = note_y - gap * 3 if stem_up else note_y + gap * 3
        self.create_line(stem_x, note_y, stem_x, stem_end, fill=COLORS["text"], width=2)
        self.create_text(
            right,
            height - 12,
            text="TREBLE STAFF  //  GUITAR SOUNDS 8VA BASSA",
            anchor="e",
            fill=COLORS["muted"],
            font=(MONO, 8, "bold"),
        )


LETTER_INDEX = {letter: index for index, letter in enumerate(("C", "D", "E", "F", "G", "A", "B"))}


class TrainerApplication:
    def __init__(self, root: tk.Tk, store: ProfileStore | None = None) -> None:
        global ANIMATIONS_ENABLED
        self.root = root
        self.store = store or ProfileStore()
        _configure_native_fonts(self.root)
        ANIMATIONS_ENABLED = _system_animations_enabled()
        self.active_user = self.store.active_user
        self.settings = self.store.settings(self.active_user) if self.active_user else {
            "color_theme": "vintage_sunset",
            "instrument_style": "acoustic",
            "fret_spacing": "realistic",
            "audio_enabled": True,
            "choice_layout": "compact",
        }
        self.root.title("Fretboard Trainer · 吉他指板训练器")
        self.root.geometry("1180x780")
        self.root.minsize(980, 680)
        self.root.option_add("*Font", (FONT, 10))
        self.root.option_add("*Menu.tearOff", False)
        self._configure_color_theme(str(self.settings.get("color_theme", "vintage_sunset")))
        self.content: tk.Frame | None = None
        self._scroll_canvas: tk.Canvas | None = None
        self._fret_note_index = -1
        self._fret_note_label: tk.Label | None = None
        self.root.bind_all("<MouseWheel>", self._route_mousewheel, add="+")
        self.audio = AudioPlayer(bool(self.settings["audio_enabled"]))

    def _configure_color_theme(self, theme_name: str) -> None:
        selected = _apply_color_theme(theme_name)
        self.settings["color_theme"] = selected
        self.root.configure(bg=COLORS["bg"])
        self.root.option_add("*selectBackground", COLORS["primary_dark"])
        self.root.option_add("*selectForeground", COLORS["text"])
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Trainer.Vertical.TScrollbar",
            background=COLORS["line"],
            troughcolor=COLORS["panel"],
            bordercolor=COLORS["panel"],
            arrowcolor=COLORS["text"],
        )
        style.map(
            "Trainer.Vertical.TScrollbar",
            background=[("active", COLORS["primary"]), ("!active", COLORS["line"])],
        )

    def start(self) -> None:
        if self.active_user:
            self.show_dashboard()
        else:
            self.show_onboarding()

    def _new_page(self) -> tk.Frame:
        self._scroll_canvas = None
        if self.content is not None:
            self.content.destroy()
        self.content = tk.Frame(self.root, bg=COLORS["bg"])
        self.content.pack(fill="both", expand=True)

        footer = tk.Frame(
            self.content,
            bg=COLORS["groove"],
            height=28,
            highlightbackground=COLORS["line_bright"],
            highlightthickness=1,
        )
        footer.pack(side="bottom", fill="x")
        footer.pack_propagate(False)
        tk.Frame(footer, bg=COLORS["accent"], width=3).pack(side="left", fill="y")
        self._fret_note_label = tk.Label(
            footer,
            text="",
            bg=COLORS["groove"],
            fg=COLORS["muted"],
            font=(MONO, 8),
            padx=18,
            anchor="w",
        )
        self._fret_note_label.pack(side="left", fill="both", expand=True)
        self._advance_fret_note()

        page = tk.Frame(self.content, bg=COLORS["bg"])
        page.pack(side="top", fill="both", expand=True)
        return page

    def _advance_fret_note(self) -> None:
        if not PRACTICE_NOTES or self._fret_note_label is None:
            return
        self._fret_note_index = (self._fret_note_index + 1) % len(PRACTICE_NOTES)
        self._fret_note_label.configure(text=f"FRET NOTE  //  {PRACTICE_NOTES[self._fret_note_index]}")

    def _scrollable_surface(self, parent: tk.Misc) -> tuple[tk.Frame, tk.Canvas]:
        shell = tk.Frame(parent, bg=COLORS["bg"])
        shell.pack(fill="both", expand=True)
        canvas = tk.Canvas(
            shell,
            bg=COLORS["bg"],
            highlightthickness=0,
            bd=0,
            takefocus=True,
            yscrollincrement=24,
        )
        scrollbar = ttk.Scrollbar(
            shell,
            orient="vertical",
            command=canvas.yview,
            style="Trainer.Vertical.TScrollbar",
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        viewport = tk.Frame(canvas, bg=COLORS["bg"])
        window_id = canvas.create_window((0, 0), window=viewport, anchor="nw")

        def update_scrollregion(_event: tk.Event | None = None) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def fit_width(event: tk.Event) -> None:
            canvas.itemconfigure(window_id, width=max(event.width, 1))
            viewport.after_idle(update_scrollregion)

        viewport.bind("<Configure>", update_scrollregion)
        canvas.bind("<Configure>", fit_width)
        canvas.bind("<Prior>", lambda _event: canvas.yview_scroll(-1, "pages"))
        canvas.bind("<Next>", lambda _event: canvas.yview_scroll(1, "pages"))
        canvas.bind("<Home>", lambda _event: canvas.yview_moveto(0.0))
        canvas.bind("<End>", lambda _event: canvas.yview_moveto(1.0))
        self._scroll_canvas = canvas
        return viewport, canvas

    def _route_mousewheel(self, event: tk.Event) -> str | None:
        canvas = self._scroll_canvas
        if canvas is None:
            return None
        try:
            if not canvas.winfo_viewable():
                return None
            pointer_x, pointer_y = self.root.winfo_pointerxy()
            left, top = canvas.winfo_rootx(), canvas.winfo_rooty()
            if not (left <= pointer_x < left + canvas.winfo_width() and top <= pointer_y < top + canvas.winfo_height()):
                return None
            delta = int(getattr(event, "delta", 0))
            if not delta:
                return None
            units = max(abs(delta) // 120, 1)
            canvas.yview_scroll(-units if delta > 0 else units, "units")
            return "break"
        except tk.TclError:
            return None

    def _header(self, parent: tk.Misc, title: str, show_navigation: bool = True) -> tk.Frame:
        shell = tk.Frame(parent, bg=COLORS["bg"], padx=20, pady=4)
        shell.pack(fill="x")
        header = tk.Frame(
            shell,
            bg=COLORS["header"],
            padx=14,
            pady=5,
            highlightbackground=COLORS["line"],
            highlightthickness=1,
        )
        header.pack(fill="x")
        bar = tk.Frame(header, bg=COLORS["header"])
        bar.pack(fill="x")
        GuitarPickMark(bar).pack(side="left", padx=(0, 10))
        brand = tk.Frame(bar, bg=COLORS["header"])
        brand.pack(side="left")
        brand_code = tk.Label(brand, text=_theme_brand(), bg=COLORS["header"], fg=COLORS["accent"], font=(VINTAGE, 7, "bold"))
        brand_code.pack(anchor="w")
        tk.Label(brand, text=title, bg=COLORS["header"], fg=COLORS["text"], font=(DISPLAY, 14, "bold")).pack(anchor="w")
        if show_navigation:
            nav = tk.Frame(bar, bg=COLORS["header"])
            nav.pack(side="right")
            if title.startswith(("训练数据", "作答明细")):
                active = "data"
            elif title.startswith("理论"):
                active = "theory"
            elif title == "学习手册":
                active = "manual"
            elif title == "全局设置":
                active = "settings"
            elif title == "练习首页":
                active = "home"
            else:
                active = ""
            items = (
                ("home", "首页", "首页", self.show_dashboard),
                ("data", "训练数据", "数据", self.show_stats),
                ("theory", "理论", "理论", self.show_theory),
                ("manual", "手册", "手册", self.show_manual),
                ("settings", "全局设置", "设置", self.show_global_settings),
            )
            nav_buttons: list[tuple[tk.Button, str, str]] = []
            for key, label, compact_label, command in items:
                button = styled_button(
                    nav,
                    label,
                    command,
                    compact=True,
                    selected=active == key,
                )
                button.pack(side="left", padx=2)
                nav_buttons.append((button, label, compact_label))
            separator = tk.Frame(nav, bg=COLORS["line_bright"], width=1, height=26)
            separator.pack(side="left", padx=7)
            user_button = styled_button(nav, f"用户 · {self.active_user}", self.switch_user, compact=True)
            user_button.pack(side="left", padx=2)

            def update_header_density(event: tk.Event) -> None:
                compact = _uses_compact_header(event.width)
                brand_code.configure(text=_theme_brand(compact))
                for button, full_label, compact_label in nav_buttons:
                    button.configure(text=compact_label if compact else full_label, padx=7 if compact else 11)
                separator.pack_configure(padx=4 if compact else 7)
                user_button.configure(
                    text=self.active_user if compact else f"用户 · {self.active_user}",
                    padx=7 if compact else 11,
                )

            bar.bind("<Configure>", update_header_density, add="+")
        SunsetRule(header, height=3).pack(fill="x", pady=(4, 0))
        return header

    def show_onboarding(self) -> None:
        page = self._new_page()
        shell = tk.Frame(page, bg=COLORS["bg"], padx=34, pady=34)
        shell.pack(fill="both", expand=True)
        center = panel(shell, 0, border_color=COLORS["line_bright"])
        center.place(relx=0.5, rely=0.5, anchor="center", width=900, height=500)

        intro = tk.Frame(center, bg=COLORS["header"], padx=40, pady=38, width=510)
        intro.pack(side="left", fill="both", expand=True)
        intro.pack_propagate(False)
        make_badge(intro, "LOCAL PRACTICE SYSTEM  //  READY", "info").pack(anchor="w")
        tk.Label(
            intro,
            text="把整张指板，\n练成直觉。",
            bg=COLORS["header"],
            fg=COLORS["text"],
            font=(DISPLAY, 29, "bold"),
            justify="left",
        ).pack(anchor="w", pady=(24, 14))
        tk.Label(
            intro,
            text="位置、音程、音阶、和弦与琶音路径，\n在同一套反馈系统里持续积累。",
            bg=COLORS["header"],
            fg=COLORS["muted"],
            font=(FONT, 11),
            justify="left",
        ).pack(anchor="w")
        motif = SunsetFretMotif(intro)
        motif.configure(height=120)
        motif.pack(fill="x", pady=(16, 6))
        feature_row = tk.Frame(intro, bg=COLORS["header"])
        feature_row.pack(anchor="w", pady=(8, 0))
        for index, label in enumerate(("07 训练模块", "本地数据", "自适应复习")):
            make_badge(feature_row, label, ("primary", "warning", "success")[index]).pack(side="left", padx=(0, 8))

        login = tk.Frame(center, bg=COLORS["panel"], padx=38, pady=48, width=390)
        login.pack(side="right", fill="y")
        login.pack_propagate(False)
        tk.Label(login, text="PROFILE // ACCESS", bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 9, "bold")).pack(anchor="w")
        tk.Label(login, text="创建本地训练档案", bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 19, "bold")).pack(anchor="w", pady=(10, 6))
        tk.Label(
            login,
            text="训练记录仅保存在这台电脑，不会上传。",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=(FONT, 9),
        ).pack(anchor="w", pady=(0, 28))
        tk.Label(login, text="用户名", bg=COLORS["panel"], fg=COLORS["text"], font=(FONT, 9, "bold")).pack(anchor="w", pady=(0, 7))
        name_var = tk.StringVar()
        entry = make_entry(login, name_var, width=28)
        entry.configure(font=(FONT, 13))
        entry.pack(fill="x", ipady=10)

        def submit() -> None:
            try:
                self.active_user = self.store.ensure_user(name_var.get())
            except ValueError as error:
                messagebox.showerror("用户名不可用", str(error), parent=self.root)
                return
            self._reload_settings()
            self.show_dashboard()

        styled_button(login, "进入训练系统", submit, primary=True).pack(fill="x", pady=(18, 0))
        tk.Label(login, text="按 Enter 可直接进入", bg=COLORS["panel"], fg=COLORS["muted_dark"], font=(MONO, 8)).pack(anchor="w", pady=(11, 0))
        entry.bind("<Return>", lambda _event: submit())
        entry.focus_set()

    def switch_user(self) -> None:
        value = simpledialog.askstring("切换或新建用户", "输入用户名：", initialvalue=self.active_user, parent=self.root)
        if value is None:
            return
        try:
            self.active_user = self.store.ensure_user(value)
        except ValueError as error:
            messagebox.showerror("用户名不可用", str(error), parent=self.root)
            return
        self._reload_settings()
        self.show_dashboard()

    def _reload_settings(self) -> None:
        self.settings = self.store.settings(self.active_user)
        self._configure_color_theme(str(self.settings["color_theme"]))
        self.audio.enabled = bool(self.settings["audio_enabled"])

    def show_theory(self) -> None:
        page = self._new_page()
        self._header(page, "理论训练")
        viewport, _theory_scroll = self._scrollable_surface(page)
        body = tk.Frame(viewport, bg=COLORS["bg"], padx=34, pady=12)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="纸面知识也需要主动提取", bg=COLORS["bg"], fg=COLORS["text"], font=(DISPLAY, 22, "bold")).pack(anchor="w")
        tk.Label(body, text="六类题库共享拼写感知判定；错误后继续计时，并写入独立的理论训练统计。", bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 10)).pack(anchor="w", pady=(4, 18))
        topics = [
            ("interval", "音程拼写识别", "例：#3 到 7、Gb 到 C 是什么音程？", "同时判断字母级数与半音距离，避免只按等音数半音。"),
            ("chord", "和弦构成音", "例：Fmaj7、Bm7b5 分别由哪些音组成？", "覆盖十二类三/七和弦与正确的升降号拼写。"),
            ("scale", "音阶构成", "例：B 自然大调、D Dorian 包含哪些音？", "覆盖大小调、旋律/和声小调和七种教会调式。"),
            ("harmony", "调内和弦功能", "例：C 自然大调的 IV，或 G7 属于哪一级？", "用功能谱标记练习三和弦、七和弦的正向构成与反向归属。"),
            ("progression", "常见和声进行", "例：C 调 ii–V–I 对应哪些和弦？", "双向练习 251、4536 与常用流行和声骨架。"),
            ("staff", "吉他五线谱", "从谱面识别音名、八度与可演奏的指板位置。", "按线内音、加线、完整一把位和临时记号逐级扩展。"),
        ]
        cards = tk.Frame(body, bg=COLORS["bg"])
        cards.pack(fill="both", expand=True)
        for column in range(3):
            cards.grid_columnconfigure(column, weight=1, uniform="theory")
        for index, (topic_key, title, example, description) in enumerate(topics):
            row, column = divmod(index, 3)
            cards.grid_rowconfigure(row, weight=1, uniform="theory_row")
            topic_color = MODULE_COLORS[index % len(MODULE_COLORS)]
            card = panel(cards, 20, border_color=COLORS["line"])
            card.grid(row=row, column=column, sticky="nsew", padx=7, pady=7)
            tk.Frame(card, bg=topic_color, height=4).pack(fill="x", pady=(0, 10))
            make_badge(card, f"THEORY 0{index + 1}", ("primary", "info", "warning")[index % 3]).pack(anchor="w")
            tk.Label(card, text=title, bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 14, "bold")).pack(anchor="w", pady=(7, 9))
            tk.Label(card, text=example, bg=COLORS["panel_2"], fg=COLORS["blue"], font=(FONT, 9, "bold"), padx=10, pady=9, wraplength=260, justify="left").pack(fill="x")
            tk.Label(card, text=description, bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 9), wraplength=260, justify="left").pack(anchor="w", pady=(10, 0))
            open_theory = lambda selected=topic_key: self.show_theory_setup(selected)
            styled_button(card, "设置并开始", open_theory, primary=True).pack(side="bottom", anchor="e", pady=(12, 0))
            bind_clickable_card(card, open_theory)

    def show_theory_setup(self, topic: str) -> None:
        labels = {
            "interval": "音程拼写识别",
            "chord": "和弦构成音",
            "scale": "音阶构成",
            "harmony": "调内和弦功能",
            "progression": "常见和声进行",
            "staff": "吉他五线谱",
        }
        if topic not in labels:
            raise ValueError("unknown theory topic")
        page = self._new_page()
        self._header(page, f"理论设置 · {labels[topic]}")
        viewport, _theory_setup_scroll = self._scrollable_surface(page)
        body = tk.Frame(viewport, bg=COLORS["bg"], padx=80, pady=24)
        body.pack(fill="both", expand=True)
        card = panel(body, 24, border_color=COLORS["line"])
        card.pack(fill="x")
        card.grid_columnconfigure(1, weight=1)
        SunsetRule(card, height=3).grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 9))
        tk.Label(card, text="THEORY SESSION CONFIG", bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 9, "bold")).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 7))
        row_index = 2

        def form_row(label: str, widget: tk.Widget, note: str = "") -> None:
            nonlocal row_index
            tk.Label(card, text=label, bg=COLORS["panel"], fg=COLORS["text"], font=(FONT, 11, "bold")).grid(row=row_index, column=0, sticky="w", padx=(0, 30), pady=12)
            widget.grid(row=row_index, column=1, columnspan=2, sticky="w", pady=8)
            if note:
                tk.Label(card, text=note, bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 9), wraplength=560, justify="left").grid(row=row_index + 1, column=1, columnspan=2, sticky="w", pady=(0, 5))
                row_index += 2
            else:
                row_index += 1

        levels = THEORY_DIFFICULTIES[topic]
        difficulty_value = tk.StringVar(value=levels[1])
        count_value = tk.StringVar(value="10")
        harmony_scale = tk.StringVar(value="自然大调")
        harmony_root = tk.StringVar(value="C")
        harmony_size = tk.StringVar(value="三和弦")
        harmony_direction = tk.StringVar(value="功能级 → 和弦")
        progression_root = tk.StringVar(value="C")
        progression_direction = tk.StringVar(value="功能级 → 和弦")
        if topic == "harmony":
            form_row("音阶", make_option(card, harmony_scale, list(THEORY_SCALES), width=24), "使用七声音阶逐级三度叠置")
            form_row("训练主音", make_option(card, harmony_root, ["随机主音"] + list(ROOT_SPELLINGS), width=16), "固定一个主音建立调性感，或随机覆盖全部常用调号")
            form_row("和弦规模", make_option(card, harmony_size, ["三和弦", "七和弦"], width=14))
            form_row("训练方向", make_option(card, harmony_direction, ["功能级 → 和弦", "和弦 → 功能级"], width=18), "功能级使用 I、ii、V7、viiø7 等标记")
        elif topic == "progression":
            form_row("训练主音", make_option(card, progression_root, ["随机主音"] + list(ROOT_SPELLINGS), width=16), "首版限定自然大调，先建立清楚的调内功能映射")
            form_row("训练方向", make_option(card, progression_direction, ["功能级 → 和弦", "和弦 → 功能级"], width=18), "覆盖 ii–V–I、IV–V–iii–vi、I–V–vi–IV、I–vi–ii–V")
        else:
            form_row("累计难度", make_option(card, difficulty_value, list(levels.values()), width=30), "高等级包含之前等级的内容")
        form_row("训练题数", make_option(card, count_value, ["5", "10", "20", "30"], width=10))

        guide = tk.Frame(body, bg=COLORS["panel_2"], padx=20, pady=16, highlightbackground=COLORS["line_bright"], highlightthickness=1)
        guide.pack(fill="x", pady=14)
        if topic in ("harmony", "progression"):
            tk.Label(guide, text="训练结构", bg=COLORS["panel_2"], fg=COLORS["accent"], font=(FONT, 10, "bold")).pack(anchor="w")
            guide_text = (
                "正向：依次构建根音、三和弦性质与七音；反向：看到和弦选择功能级。升降号按音阶拼写保留。"
                if topic == "harmony"
                else "先把功能级进行映射为实际和弦，再反向识别和弦序列；所有题目限定在自然大调调内和弦。"
            )
            tk.Label(guide, text=guide_text, bg=COLORS["panel_2"], fg=COLORS["text"], font=(FONT, 9), wraplength=720, justify="left").pack(anchor="w", pady=2)
        else:
            tk.Label(guide, text="学习顺序", bg=COLORS["panel_2"], fg=COLORS["accent"], font=(FONT, 10, "bold")).pack(anchor="w")
            for level, description in levels.items():
                tk.Label(guide, text=f"{level}. {description.split('·', 1)[-1].strip()}", bg=COLORS["panel_2"], fg=COLORS["text"], font=(FONT, 9), justify="left").pack(anchor="w", pady=2)

        actions = tk.Frame(body, bg=COLORS["bg"])
        actions.pack(fill="x", pady=8)
        styled_button(actions, "返回理论首页", self.show_theory).pack(side="right", padx=6)

        def begin() -> None:
            difficulty = 1 if topic in ("harmony", "progression") else next(level for level, label in levels.items() if label == difficulty_value.get())
            session_options: dict[str, object] = {}
            if topic == "harmony":
                session_options = {
                    "scale_name": harmony_scale.get(),
                    "root": None if harmony_root.get() == "随机主音" else harmony_root.get(),
                    "chord_size": "seventh" if harmony_size.get() == "七和弦" else "triad",
                    "direction": "chord_to_degree" if harmony_direction.get().startswith("和弦") else "degree_to_chord",
                }
            elif topic == "progression":
                session_options = {
                    "root": None if progression_root.get() == "随机主音" else progression_root.get(),
                    "direction": "chords_to_function" if progression_direction.get().startswith("和弦") else "function_to_chords",
                }
            self.show_theory_training(topic, difficulty, int(count_value.get()), session_options)

        styled_button(actions, "开始训练", begin, primary=True).pack(side="right", padx=6)

    def show_theory_training(
        self,
        topic: str,
        difficulty: int = 1,
        question_count: int = 10,
        session_options: dict[str, object] | None = None,
    ) -> None:
        TheoryTrainingView(self, topic, difficulty, question_count, session_options).mount()

    def show_manual(self) -> None:
        page = self._new_page()
        self._header(page, "学习手册")
        viewport, manual_scroll = self._scrollable_surface(page)
        body = tk.Frame(viewport, bg=COLORS["bg"], padx=24, pady=5)
        body.pack(fill="both", expand=True)
        hero = tk.Frame(body, bg=COLORS["bg"])
        hero.pack(fill="x", pady=(0, 5))
        tk.Label(hero, text="REFERENCE // CONSOLE", bg=COLORS["bg"], fg=COLORS["blue"], font=(MONO, 9, "bold")).pack(anchor="w")
        tk.Label(hero, text="互动音乐手册", bg=COLORS["bg"], fg=COLORS["text"], font=(DISPLAY, 19, "bold")).pack(side="left")
        tk.Label(hero, text="SELECT  →  COMPUTE  →  VISUALIZE", bg=COLORS["bg"], fg=COLORS["muted"], font=(MONO, 9)).pack(side="right", pady=(9, 0))

        tab_bar = tk.Frame(body, bg=COLORS["panel"], padx=5, pady=5, highlightbackground=COLORS["primary"], highlightthickness=1)
        tab_bar.pack(fill="x")
        content = tk.Frame(body, bg=COLORS["bg"])
        content.pack(fill="both", expand=True, pady=(5, 0))
        tab_buttons: dict[str, tk.Button] = {}

        def clear_content() -> None:
            for child in content.winfo_children():
                child.destroy()

        def section_header(parent: tk.Misc, code: str, title: str, description: str) -> None:
            header = tk.Frame(parent, bg=COLORS["panel"])
            header.pack(fill="x", padx=14, pady=(5, 3))
            tk.Label(header, text=code, bg=COLORS["panel"], fg=COLORS["accent"], font=(MONO, 9, "bold")).pack(anchor="w")
            tk.Label(header, text=title, bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 15, "bold")).pack(side="left")
            tk.Label(header, text=description, bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 9)).pack(side="right", pady=(5, 0))

        def update_option_values(widget: tk.Menubutton, variable: tk.StringVar, values: list[str]) -> None:
            menu = widget.nametowidget(str(widget.cget("menu")))
            menu.delete(0, "end")
            for value in values:
                menu.add_command(label=value, command=tk._setit(variable, value))
            variable.set(values[0])

        def render_circle() -> None:
            clear_content()
            shell = panel(content, 0)
            shell.pack(fill="both", expand=True)
            section_header(shell, "REF.01 / TONAL MAP", "五度圈", "外圈大调 · 内圈关系小调 · 调号监测")
            CircleOfFifthsCanvas(shell).pack(fill="both", expand=True, padx=10, pady=(0, 10))

        def render_interval() -> None:
            clear_content()
            shell = panel(content, 0)
            shell.pack(fill="both", expand=True)
            section_header(shell, "REF.02 / INTERVAL ENGINE", "互动音程关系", "前者视为低音，后者视为高音；同名音视为八度")
            engine = tk.Frame(shell, bg=COLORS["panel"], padx=14, pady=4)
            engine.pack(fill="x")
            controls = tk.Frame(engine, bg=COLORS["panel_2"], padx=12, pady=8, highlightbackground=COLORS["line"], highlightthickness=1)
            controls.pack(side="left", fill="x", expand=True, padx=(0, 10))
            mode_var = tk.StringVar(value="音名（十二音）")
            lower_var = tk.StringVar(value="C")
            upper_var = tk.StringVar(value="G")
            tk.Label(controls, text="INPUT MODE", bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 8, "bold")).grid(row=0, column=0, sticky="w")
            mode_menu = make_option(controls, mode_var, ["音名（十二音）", "唱名（相对音级）"], width=17)
            mode_menu.grid(row=1, column=0, padx=(0, 12), pady=4)
            tk.Label(controls, text="LOW", bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 8, "bold")).grid(row=0, column=1, sticky="w")
            lower_menu = make_option(controls, lower_var, list(ROOT_SPELLINGS), width=10)
            lower_menu.grid(row=1, column=1, padx=(0, 12), pady=4)
            tk.Label(controls, text="HIGH", bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 8, "bold")).grid(row=0, column=2, sticky="w")
            upper_menu = make_option(controls, upper_var, list(ROOT_SPELLINGS), width=10)
            upper_menu.grid(row=1, column=2, pady=4)
            result = tk.Frame(engine, bg=COLORS["panel_active"], padx=16, pady=9, highlightbackground=COLORS["accent"], highlightthickness=1)
            result.pack(side="right", fill="both")
            result_title = tk.Label(result, text="纯五度", bg=COLORS["panel_active"], fg=COLORS["accent"], font=(DISPLAY, 17, "bold"))
            result_title.pack(anchor="w")
            result_detail = tk.Label(result, text="C → G  //  7 半音", bg=COLORS["panel_active"], fg=COLORS["muted"], font=(MONO, 9))
            result_detail.pack(anchor="w", pady=(4, 0))
            changing_mode = False

            def calculate_interval(*_args: object) -> None:
                if changing_mode:
                    return
                if mode_var.get().startswith("音名"):
                    lower_pc = parse_spelled_note(lower_var.get())[2]
                    upper_pc = parse_spelled_note(upper_var.get())[2]
                    if lower_var.get() == upper_var.get():
                        interval_name, semitones = chromatic_interval(lower_pc, upper_pc)
                    else:
                        interval_name = theoretical_interval(lower_var.get(), upper_var.get())
                        semitones = spelled_interval_semitones(lower_var.get(), upper_var.get())
                else:
                    lower_pc, upper_pc = CHROMATIC_SOLFEGE[lower_var.get()], CHROMATIC_SOLFEGE[upper_var.get()]
                    interval_name, semitones = chromatic_interval(lower_pc, upper_pc)
                result_title.configure(text=interval_name)
                result_detail.configure(text=f"{lower_var.get()} → {upper_var.get()}  //  {semitones} 半音")

            def change_mode(*_args: object) -> None:
                nonlocal changing_mode
                values = list(ROOT_SPELLINGS) if mode_var.get().startswith("音名") else list(CHROMATIC_SOLFEGE)
                changing_mode = True
                try:
                    update_option_values(lower_menu, lower_var, values)
                    update_option_values(upper_menu, upper_var, values)
                    upper_var.set("5" if "5" in values else values[min(7, len(values) - 1)])
                finally:
                    changing_mode = False
                calculate_interval()

            mode_var.trace_add("write", change_mode)
            lower_var.trace_add("write", calculate_interval)
            upper_var.trace_add("write", calculate_interval)
            calculate_interval()

            knowledge = tk.Frame(shell, bg=COLORS["panel"], padx=14, pady=4)
            knowledge.pack(fill="both", expand=True)
            tk.Label(knowledge, text="SEMITONE MAP", bg=COLORS["panel"], fg=COLORS["muted"], font=(MONO, 8, "bold")).pack(anchor="w", pady=(0, 4))
            chips = tk.Frame(knowledge, bg=COLORS["panel"])
            chips.pack(fill="x")
            for index, label in enumerate(INTERVAL_NAMES):
                chip = tk.Frame(chips, bg=COLORS["panel_2"], padx=7, pady=4, highlightbackground=COLORS["line"], highlightthickness=1)
                chip.grid(row=index // 7, column=index % 7, sticky="ew", padx=2, pady=2)
                chips.grid_columnconfigure(index % 7, weight=1)
                tk.Label(chip, text=str(index), bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 8, "bold")).pack()
                tk.Label(chip, text=label, bg=COLORS["panel_2"], fg=COLORS["text"], font=(FONT, 8)).pack()
            note = tk.Label(
                knowledge,
                text="音名模式按拼写判断：先数字母度数，再判断大/小/纯/增/减。C–C# 是增一度，C–Db 是小二度；下方半音数另示听觉距离。唱名模式按十二音距离判断。",
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=(FONT, 9),
                wraplength=820,
                justify="left",
            )
            note.pack(anchor="w", pady=(5, 0))

        def render_harmony() -> None:
            clear_content()
            shell = panel(content, 0)
            shell.pack(fill="both", expand=True)
            section_header(shell, "REF.03 / HARMONY BUILDER", "和弦与音阶公式", "选择根音与类型，实时生成标记、公式和正确拼写")
            columns = tk.Frame(shell, bg=COLORS["panel"], padx=18, pady=8)
            columns.pack(fill="both", expand=True)
            chord_card = tk.Frame(columns, bg=COLORS["panel_2"], padx=18, pady=16, highlightbackground=COLORS["line"], highlightthickness=1)
            chord_card.pack(side="left", fill="both", expand=True, padx=(0, 6))
            scale_card = tk.Frame(columns, bg=COLORS["panel_2"], padx=18, pady=16, highlightbackground=COLORS["line"], highlightthickness=1)
            scale_card.pack(side="left", fill="both", expand=True, padx=(6, 0))

            tk.Label(chord_card, text="CHORD BUILDER", bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 9, "bold")).pack(anchor="w")
            chord_controls = tk.Frame(chord_card, bg=COLORS["panel_2"])
            chord_controls.pack(fill="x", pady=10)
            chord_root = tk.StringVar(value="C")
            chord_quality = tk.StringVar(value="大七和弦")
            make_option(chord_controls, chord_root, list(ROOT_SPELLINGS), width=9).pack(side="left", padx=(0, 8))
            make_option(chord_controls, chord_quality, list(THEORY_CHORD_QUALITIES), width=18).pack(side="left")
            chord_symbol = tk.Label(chord_card, text="Cmaj7", bg=COLORS["panel_2"], fg=COLORS["accent"], font=(MONO, 22, "bold"))
            chord_symbol.pack(anchor="w", pady=(8, 2))
            chord_formula = tk.Label(chord_card, text="FORMULA  1 · 3 · 5 · 7", bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 10, "bold"))
            chord_formula.pack(anchor="w")
            chord_notes = tk.Label(chord_card, text="NOTES    C · E · G · B", bg=COLORS["panel_2"], fg=COLORS["text"], font=(FONT, 11, "bold"), wraplength=470, justify="left")
            chord_notes.pack(anchor="w", pady=(8, 0))

            def calculate_chord(*_args: object) -> None:
                quality = THEORY_CHORD_QUALITIES[chord_quality.get()]
                chord_symbol.configure(text=chord_root.get() + quality.symbol_suffix)
                chord_formula.configure(text="FORMULA  " + " · ".join(THEORY_CHORD_FORMULAS[chord_quality.get()]))
                chord_notes.configure(text="NOTES    " + " · ".join(chord_tones(chord_root.get(), chord_quality.get())))

            chord_root.trace_add("write", calculate_chord)
            chord_quality.trace_add("write", calculate_chord)
            calculate_chord()

            tk.Label(scale_card, text="SCALE BUILDER", bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 9, "bold")).pack(anchor="w")
            scale_controls = tk.Frame(scale_card, bg=COLORS["panel_2"])
            scale_controls.pack(fill="x", pady=10)
            scale_root = tk.StringVar(value="D")
            scale_name = tk.StringVar(value="Dorian")
            make_option(scale_controls, scale_root, list(ROOT_SPELLINGS), width=9).pack(side="left", padx=(0, 8))
            make_option(scale_controls, scale_name, list(THEORY_SCALES), width=20).pack(side="left")
            scale_symbol = tk.Label(scale_card, text="D DORIAN", bg=COLORS["panel_2"], fg=COLORS["accent"], font=(MONO, 20, "bold"))
            scale_symbol.pack(anchor="w", pady=(8, 2))
            scale_formula = tk.Label(scale_card, text="FORMULA  1 · 2 · b3 · 4 · 5 · 6 · b7", bg=COLORS["panel_2"], fg=COLORS["blue"], font=(MONO, 9, "bold"), wraplength=470, justify="left")
            scale_formula.pack(anchor="w")
            scale_notes = tk.Label(scale_card, text="NOTES    D · E · F · G · A · B · C", bg=COLORS["panel_2"], fg=COLORS["text"], font=(FONT, 10, "bold"), wraplength=470, justify="left")
            scale_notes.pack(anchor="w", pady=(8, 0))

            def calculate_scale(*_args: object) -> None:
                scale_symbol.configure(text=f"{scale_root.get()} {scale_name.get().upper()}")
                scale_formula.configure(text="FORMULA  " + " · ".join(THEORY_SCALE_FORMULAS[scale_name.get()]))
                scale_notes.configure(text="NOTES    " + " · ".join(scale_tones(scale_root.get(), scale_name.get())))

            scale_root.trace_add("write", calculate_scale)
            scale_name.trace_add("write", calculate_scale)
            calculate_scale()

            footer = tk.Frame(shell, bg=COLORS["panel"], padx=18, pady=8)
            footer.pack(fill="x")
            tk.Label(footer, text="SPELLING SAFE", bg=COLORS["accent_dark"], fg=COLORS["text"], font=(MONO, 8, "bold"), padx=8, pady=4).pack(side="left")
            tk.Label(footer, text="生成器保持三度叠置和逐级字母顺序，例如 Bm7b5 = B · D · F · A。", bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 9)).pack(side="left", padx=10)

        def render_caged() -> None:
            clear_content()
            shell = panel(content, 0)
            shell.pack(fill="both", expand=True)
            section_header(shell, "REF.04 / CAGED VISUALIZER", "CAGED 指板可视化", "选择大三和弦根音与形状；R / 3 / 5 表示和弦功能")
            controls = tk.Frame(shell, bg=COLORS["panel"], padx=18, pady=6)
            controls.pack(fill="x")
            root_var = tk.StringVar(value="C")
            shape_var = tk.StringVar(value="C shape")
            tk.Label(controls, text="ROOT", bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 8, "bold")).pack(side="left", padx=(0, 6))
            make_option(controls, root_var, list(ROOT_SPELLINGS), width=9).pack(side="left", padx=(0, 18))
            tk.Label(controls, text="SHAPE", bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 8, "bold")).pack(side="left", padx=(0, 6))
            make_option(controls, shape_var, ["C shape", "A shape", "G shape", "E shape", "D shape"], width=10).pack(side="left")
            shape_info = tk.Label(controls, text="", bg=COLORS["panel"], fg=COLORS["accent"], font=(MONO, 9, "bold"))
            shape_info.pack(side="right")
            board = FretboardCanvas(
                shell,
                theme=str(self.settings["instrument_style"]),
                fret_spacing=str(self.settings["fret_spacing"]),
                neck_width=str(self.settings["neck_width"]),
                height=370,
            )
            board.pack(fill="both", expand=True, padx=10, pady=(4, 8))

            def draw_shape(*_args: object) -> None:
                root_pc = parse_spelled_note(root_var.get())[2]
                candidates = [item for item in caged_major_shapes(root_pc, 0, 15) if item[0].startswith(shape_var.get())]
                if not candidates:
                    board.show_question(0, 15, (), None, None)
                    shape_info.configure(text="NO COMPLETE SHAPE IN RANGE")
                    return
                shape_name, positions = min(candidates, key=lambda item: max(position.fret for position in item[1]))
                role_labels = {0: "R", 4: "3", 7: "5"}
                markers = tuple(
                    Marker(position, role_labels[(pitch_class_at(position) - root_pc) % 12], "hint")
                    for position in positions
                )
                board.show_question(0, 15, markers, None, None)
                frets = [position.fret for position in positions]
                shape_info.configure(text=f"{root_var.get()} MAJOR  //  {shape_name.upper()}  //  FRETS {min(frets)}–{max(frets)}")

            root_var.trace_add("write", draw_shape)
            shape_var.trace_add("write", draw_shape)
            draw_shape()

        def render_sweep() -> None:
            clear_content()
            shell = panel(content, 0)
            shell.pack(fill="both", expand=True)
            section_header(
                shell,
                "REF.05 / SWEEP ROUTE",
                "常见扫拨琶音路径",
                "选择根音、和弦与根音起点弦；编号按实际音高上行",
            )
            controls = tk.Frame(shell, bg=COLORS["panel"], padx=18, pady=6)
            controls.pack(fill="x")
            root_var = tk.StringVar(value="C")
            quality_var = tk.StringVar(value="大三和弦")
            start_var = tk.StringVar(value="6 弦")
            for label, variable, values, width in (
                ("ROOT", root_var, list(ROOT_SPELLINGS), 9),
                ("CHORD", quality_var, ["大三和弦", "小三和弦", "大七和弦", "属七和弦", "小七和弦"], 16),
                ("ROOT START", start_var, ["6 弦", "5 弦", "4 弦", "3 弦"], 9),
            ):
                tk.Label(controls, text=label, bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 8, "bold")).pack(side="left", padx=(0, 6))
                make_option(controls, variable, values, width=width).pack(side="left", padx=(0, 16))
            route_info = tk.Label(controls, text="", bg=COLORS["panel"], fg=COLORS["accent"], font=(MONO, 9, "bold"))
            route_info.pack(side="right")
            board = FretboardCanvas(
                shell,
                theme=str(self.settings["instrument_style"]),
                fret_spacing=str(self.settings["fret_spacing"]),
                neck_width=str(self.settings["neck_width"]),
                height=370,
            )
            board.pack(fill="both", expand=True, padx=10, pady=(4, 4))
            route_notes = tk.Label(
                shell,
                text="",
                bg=COLORS["panel_2"],
                fg=COLORS["text"],
                font=(FONT, 9, "bold"),
                padx=14,
                pady=7,
                wraplength=850,
                justify="left",
            )
            route_notes.pack(fill="x", padx=10)
            tk.Label(
                shell,
                text="参考路径用于理解音序与换弦位置，并非唯一指法；练习页只提示下一根琴弦，不提示目标品位。",
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=(FONT, 9),
                padx=14,
                pady=6,
                justify="left",
            ).pack(anchor="w")

            def draw_sweep(*_args: object) -> None:
                root_pc = parse_spelled_note(root_var.get())[2]
                start_display = int(start_var.get().split()[0])
                start_internal = STRING_NUMBERS.index(start_display)
                accidental_mode = "flat" if "b" in root_var.get() else "sharp"
                question = QuestionFactory(random.Random(0)).arpeggio_path(
                    list(range(6)),
                    0,
                    15,
                    root_pc,
                    quality_var.get(),
                    "ascending",
                    accidental_mode,
                    "sweep",
                    start_internal,
                )
                path = question.path_positions
                markers = tuple(
                    Marker(position, str(index + 1), "primary" if index == 0 else "secondary")
                    for index, position in enumerate(path)
                )
                board.show_question(0, 15, markers, None, None)
                quality = CHORD_QUALITIES[quality_var.get()]
                tone_names = list(chord_tones(root_var.get(), quality_var.get()))
                played_notes = [tone_names[index % len(tone_names)] for index in range(len(path))]
                route_info.configure(text=f"{root_var.get()}{quality.symbol_suffix}  //  {start_display}→1 弦  //  {len(path)} NOTES")
                route_notes.configure(
                    text=(
                        f"和弦音：{' · '.join(tone_names)}    //    "
                        f"路径：{' → '.join(played_notes)}    //    "
                        f"位置：{' → '.join(position.label() for position in path)}"
                    )
                )

            root_var.trace_add("write", draw_sweep)
            quality_var.trace_add("write", draw_sweep)
            start_var.trace_add("write", draw_sweep)
            draw_sweep()

        renderers = {
            "circle": render_circle,
            "interval": render_interval,
            "harmony": render_harmony,
            "caged": render_caged,
            "sweep": render_sweep,
        }

        def activate(key: str) -> None:
            for tab_key, button in tab_buttons.items():
                selected = tab_key == key
                button.configure(
                    bg=COLORS["accent_dark"] if selected else COLORS["panel"],
                    fg=COLORS["text"] if selected else COLORS["muted"],
                    relief="sunken" if selected else "raised",
                )
            renderers[key]()
            self._advance_fret_note()
            manual_scroll.after_idle(lambda: manual_scroll.yview_moveto(0.0))

        tabs = [
            ("circle", "01  五度圈"),
            ("interval", "02  互动音程"),
            ("harmony", "03  和弦 / 音阶"),
            ("caged", "04  CAGED 指板"),
            ("sweep", "05  扫拨路径"),
        ]
        for key, label in tabs:
            button = tk.Button(
                tab_bar,
                text=label,
                command=lambda selected=key: activate(selected),
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                activebackground=COLORS["accent_dark"],
                activeforeground=COLORS["text"],
                relief="raised",
                overrelief="ridge",
                bd=1,
                padx=20,
                pady=6,
                font=(MONO, 9, "bold"),
                cursor="hand2",
                takefocus=True,
                highlightbackground=COLORS["line"],
                highlightcolor=COLORS["focus"],
                highlightthickness=1,
            )
            button.pack(side="left", padx=2)
            tab_buttons[key] = button
        activate("circle")

    def show_global_settings(self) -> None:
        page = self._new_page()
        self._header(page, "全局设置")
        viewport, _settings_scroll = self._scrollable_surface(page)
        body = tk.Frame(viewport, bg=COLORS["bg"], padx=34, pady=8)
        body.pack(fill="both", expand=True)
        settings_card = panel(body, 18, border_color=COLORS["line"])
        settings_card.pack(fill="x", pady=(0, 12))
        settings_card.grid_columnconfigure(1, weight=1)
        SunsetRule(settings_card, height=3).grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))
        tk.Label(
            settings_card,
            text="APPEARANCE & INTERACTION",
            bg=COLORS["panel"],
            fg=COLORS["blue"],
            font=(MONO, 9, "bold"),
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 6))

        color_theme = tk.StringVar(value=str(self.settings["color_theme"]))
        instrument = tk.StringVar(value=str(self.settings["instrument_style"]))
        fret_spacing = tk.StringVar(value=str(self.settings["fret_spacing"]))
        neck_width = tk.StringVar(value=str(self.settings["neck_width"]))
        audio_enabled = tk.BooleanVar(value=bool(self.settings["audio_enabled"]))
        choice_layout = tk.StringVar(value=str(self.settings["choice_layout"]))

        def radio_group(variable: tk.Variable, items: list[tuple[str, object]]) -> tk.Frame:
            group = tk.Frame(settings_card, bg=COLORS["panel"])
            for text_value, value in items:
                make_radiobutton(group, text_value, variable, value).pack(side="left", padx=(0, 16))
            return group

        def theme_group() -> tk.Frame:
            group = tk.Frame(settings_card, bg=COLORS["panel"])
            for value in ("vintage_sunset", "maple_acoustic"):
                label = THEME_LABELS[value]
                option = tk.Frame(group, bg=COLORS["panel"])
                option.pack(side="left", padx=(0, 16))
                palette = COLOR_THEMES[value]
                swatch = tk.Canvas(
                    option,
                    width=28,
                    height=16,
                    bg=palette["bg"],
                    highlightbackground=palette["line_bright"],
                    highlightthickness=1,
                    bd=0,
                    cursor="hand2",
                )
                swatch.create_rectangle(0, 0, 14, 16, fill=palette["primary"], outline="")
                swatch.create_rectangle(14, 0, 28, 16, fill=palette["blue"], outline="")
                swatch.pack(side="left", padx=(0, 5))
                swatch.bind("<Button-1>", lambda _event, selected=value: color_theme.set(selected))
                make_radiobutton(option, label, color_theme, value).pack(side="left")
            return group

        rows = [
            ("界面主题", theme_group(), "保存后应用到全部页面；不会改变训练判定与数据"),
            ("指板外观", radio_group(instrument, [("木吉他", "acoustic"), ("电吉他", "electric")]), "只改变材质与配色；当前仍为标准调弦"),
            ("品格间距", radio_group(fret_spacing, [("真实比例", "realistic"), ("等间距", "equal")]), "真实比例逐品缩短；等间距更便于快速定位"),
            ("真实琴颈宽度", radio_group(neck_width, [("开启", "realistic"), ("关闭", "equal")]), "开启时琴头端渐窄并启用抗锯齿；关闭后等宽，无斜线锯齿"),
            ("点击音高", radio_group(audio_enabled, [("开启", True), ("关闭", False)]), "位置题点击时发声；认音程可反复播放"),
            ("答案按钮", radio_group(choice_layout, [("紧凑网格", "compact"), ("等宽排列", "even")]), "紧凑布局更集中，等宽布局更便于扫视"),
        ]
        for row, (label, widget, note) in enumerate(rows):
            grid_row = row + 2
            tk.Label(settings_card, text=label, bg=COLORS["panel"], fg=COLORS["text"], font=(FONT, 10, "bold")).grid(row=grid_row, column=0, sticky="w", padx=(0, 28), pady=9)
            widget.grid(row=grid_row, column=1, sticky="w", pady=6)
            tk.Label(settings_card, text=note, bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 9)).grid(row=grid_row, column=2, sticky="w", padx=12)

        preview_card = panel(body, 14, border_color=COLORS["accent"])
        preview_card.pack(fill="x")
        preview_header = tk.Frame(preview_card, bg=COLORS["panel"])
        preview_header.pack(fill="x", pady=(0, 8))
        tk.Label(preview_header, text="指板预览", bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 12, "bold")).pack(side="left")
        make_badge(preview_header, "LIVE PREVIEW", "warning").pack(side="right")
        preview_shell = tk.Frame(preview_card, bg=COLORS["panel"], height=270)
        preview_shell.pack(fill="x")
        preview_shell.pack_propagate(False)
        preview = FretboardCanvas(preview_shell, theme=instrument.get(), fret_spacing=fret_spacing.get(), neck_width=neck_width.get(), height=270)
        preview.pack(fill="both", expand=True)
        preview.show_question(0, 12, (Marker(Position(1, 3), "C"), Marker(Position(4, 3), "D", "secondary")), 3, None)
        instrument.trace_add("write", lambda *_args: preview.set_theme(instrument.get()))
        fret_spacing.trace_add("write", lambda *_args: preview.set_fret_spacing(fret_spacing.get()))
        neck_width.trace_add("write", lambda *_args: preview.set_neck_width(neck_width.get()))

        actions = tk.Frame(body, bg=COLORS["bg"])
        actions.pack(fill="x", pady=(12, 0))

        def save_settings() -> None:
            self.settings = self.store.update_settings(
                self.active_user,
                {
                    "color_theme": color_theme.get(),
                    "instrument_style": instrument.get(),
                    "fret_spacing": fret_spacing.get(),
                    "neck_width": neck_width.get(),
                    "audio_enabled": audio_enabled.get(),
                    "choice_layout": choice_layout.get(),
                },
            )
            self._configure_color_theme(str(self.settings["color_theme"]))
            self.audio.enabled = bool(self.settings["audio_enabled"])
            self.show_dashboard()

        styled_button(actions, "保存设置", save_settings, primary=True).pack(side="right")
        styled_button(actions, "取消", self.show_dashboard).pack(side="right", padx=8)

    def show_dashboard(self) -> None:
        page = self._new_page()
        self._header(page, "练习首页")
        body = tk.Frame(page, bg=COLORS["bg"], padx=34, pady=2)
        body.pack(fill="both", expand=True)
        dashboard_since, dashboard_days = _stats_time_scope("近 7 天")
        summary = self.store.summary(self.active_user, since=dashboard_since, activity_days=dashboard_days)
        review_candidates = self.store.adaptive_review_candidates(self.active_user)

        hero = tk.Frame(body, bg=COLORS["bg"])
        hero.pack(fill="x", pady=(0, 5))
        greeting = tk.Frame(hero, bg=COLORS["bg"])
        greeting.pack(side="left")
        tk.Label(greeting, text=f"你好，{self.active_user}", bg=COLORS["bg"], fg=COLORS["text"], font=(DISPLAY, 18, "bold")).pack(anchor="w")
        tk.Label(greeting, text="今天也从一个准确的音开始。", bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 8)).pack(anchor="w")
        make_badge(
            hero,
            f"SYSTEM READY  //  {len(review_candidates):02d} REVIEW TARGETS",
            "info",
        ).pack(side="right", pady=(7, 0))

        stat_values = [
            ("近 7 天题数", str(summary["total"])),
            ("首答正确率", f"{summary['first_try_rate']:.0f}%"),
            ("平均反应", f"{summary['average_ms'] / 1000:.2f}s" if summary["total"] else "—"),
            ("近 7 天错误", str(summary["wrong_total"])),
        ]
        make_metric_grid(body, stat_values, value_size=15, padding=7).pack(fill="x", pady=(0, 6))

        insight = tk.Frame(body, bg=COLORS["panel_2"], padx=10, pady=5, highlightbackground=COLORS["line"], highlightthickness=1)
        insight.pack(fill="x", pady=(0, 8))
        tk.Frame(insight, bg=COLORS["primary"], width=4).pack(side="left", fill="y", padx=(0, 10))
        weak_text = "暂无历史薄弱目标 · 自适应复习将从均衡探索开始"
        if review_candidates:
            focus = review_candidates[0]
            weak_text = f"优先复习：{focus['source_mode']} · {focus['target_label']}  //  {focus['reason']}"
        activity_counts = [str(count) for _day, count in summary["activity"]]
        tk.Label(insight, text=weak_text, bg=COLORS["panel_2"], fg=COLORS["accent"], font=(FONT, 8, "bold")).pack(side="left")
        tk.Label(insight, text=f"近 7 日完成：{' · '.join(activity_counts)} 题", bg=COLORS["panel_2"], fg=COLORS["muted"], font=(MONO, 8)).pack(side="right")

        tk.Label(body, text="选择训练", bg=COLORS["bg"], fg=COLORS["text"], font=(DISPLAY, 12, "bold")).pack(anchor="w", pady=(0, 4))
        modes = tk.Frame(body, bg=COLORS["bg"])
        modes.pack(fill="both", expand=True)
        dashboard_columns = 4
        for column in range(dashboard_columns):
            modes.grid_columnconfigure(column, weight=1, uniform="mode")
        dashboard_rows = math.ceil(len(MODE_DETAILS) / dashboard_columns)
        for row in range(dashboard_rows):
            modes.grid_rowconfigure(row, weight=1, uniform="mode")
        for index, (key, (name, description, direction)) in enumerate(MODE_DETAILS.items()):
            module_color = MODULE_COLORS[index % len(MODULE_COLORS)]
            card = panel(modes, 8, border_color=COLORS["line"])
            column = index % dashboard_columns
            column_span = 2 if key == "adaptive" else 1
            card.grid(
                row=index // dashboard_columns,
                column=column,
                columnspan=column_span,
                sticky="nsew",
                padx=(0 if column == 0 else 5, 0 if column + column_span == dashboard_columns else 5),
                pady=(0, 9),
            )
            tk.Frame(card, bg=module_color, width=4).pack(side="left", fill="y", padx=(0, 8))
            card_content = tk.Frame(card, bg=COLORS["panel"])
            card_content.pack(side="left", fill="both", expand=True)
            meta = tk.Frame(card_content, bg=COLORS["panel"])
            meta.pack(fill="x")
            tk.Label(meta, text=f"MODULE {index + 1:02d}", bg=COLORS["panel"], fg=module_color, font=(MONO, 7, "bold")).pack(side="left")
            tk.Label(meta, text=f"{direction}  →", bg=COLORS["panel"], fg=COLORS["muted"], font=(MONO, 7, "bold")).pack(side="right")
            tk.Label(card_content, text=name, bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 12, "bold")).pack(anchor="w", pady=(1, 1))
            tk.Label(
                card_content,
                text=description,
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=(FONT, 7),
                wraplength=405 if key == "adaptive" else 190,
                justify="left",
            ).pack(anchor="w")
            open_setup = lambda selected=key: self.show_setup(selected)
            bind_clickable_card(card, open_setup)

    def show_setup(self, mode: str) -> None:
        page = self._new_page()
        mode_name = MODE_DETAILS[mode][0]
        self._header(page, f"训练设置 · {mode_name}")
        viewport, _setup_scroll = self._scrollable_surface(page)
        body = tk.Frame(viewport, bg=COLORS["bg"], padx=34, pady=8)
        body.pack(fill="both", expand=True)
        card = panel(body, 18, border_color=COLORS["line"])
        card.pack(fill="both", expand=True)
        card.grid_columnconfigure(1, weight=1)

        SunsetRule(card, height=3).grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))
        tk.Label(
            card,
            text=f"TRAINING CONFIG  //  {mode_name}",
            bg=COLORS["panel"],
            fg=COLORS["blue"],
            font=(MONO, 9, "bold"),
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 8))
        row_index = 2

        def form_row(label: str, widget: tk.Widget, note: str = "") -> None:
            nonlocal row_index
            tk.Label(card, text=label, bg=COLORS["panel"], fg=COLORS["text"], font=(FONT, 10, "bold")).grid(row=row_index, column=0, sticky="nw", padx=(0, 26), pady=10)
            widget.grid(row=row_index, column=1, sticky="w", pady=7)
            if note:
                tk.Label(
                    card,
                    text=note,
                    bg=COLORS["panel"],
                    fg=COLORS["muted"],
                    font=(FONT, 9),
                    wraplength=380,
                    justify="left",
                ).grid(row=row_index, column=2, sticky="w", padx=14, pady=10)
            row_index += 1

        representation = tk.StringVar(value="音名")
        accidental = tk.StringVar(value="自然音（7 音）")
        tonic = tk.StringVar(value="C")
        scale_name = tk.StringVar(value="自然大调")
        scale_root = tk.StringVar(value="随机主音")
        scale_direction = tk.StringVar(value="根音 → 音级")
        scale_hint = tk.StringVar(value="不显示指型")
        chord_direction = tk.StringVar(value="内音识别")
        chord_root = tk.StringVar(value="C")
        chord_hint = tk.StringVar(value="不显示按法")
        arpeggio_root = tk.StringVar(value="C")
        arpeggio_style = tk.StringVar(value="CAGED 指型")
        arpeggio_direction = tk.StringVar(value="上行")
        adaptive_scope = tk.StringVar(value="全部指板训练")

        if mode in ("note_selection", "note_identification"):
            form_row("表达方式", make_option(card, representation, ["音名", "唱名（相对音级）"]), "唱名模式需指定主音")
            form_row("音符范围", make_option(card, accidental, ["自然音（7 音）", "十二音 · 升号", "十二音 · 降号"]), "也决定界面的等音记法")
            form_row("唱名主音", make_option(card, tonic, list(TONIC_LABELS)), "音名模式忽略此项")
        elif mode == "scale":
            accidental.set("十二音 · 降号")
            form_row("音阶", make_option(card, scale_name, list(SCALES), width=24))
            form_row("音阶主音", make_option(card, scale_root, ["随机主音"] + list(TONIC_LABELS), width=16), "固定一个主音建立调性感，或随机覆盖十二个主音")
            form_row("训练方向", make_option(card, scale_direction, ["根音 → 音级", "音级 → 根音"]), "位置对限制在局部把位内")
            form_row("音阶指型", make_option(card, scale_hint, ["不显示指型", "显示局部指型"], width=16), "显示本题把位内的调内音；目标琴弦不增加提示点，避免直接泄露答案")
            form_row("临时记号", make_option(card, accidental, ["十二音 · 降号", "十二音 · 升号"]), "只影响显示，不影响实际音高")
        elif mode == "chord":
            accidental.set("十二音 · 降号")
            form_row("训练方向", make_option(card, chord_direction, ["内音识别", "内音定位"]), "识别：位置 → 功能；定位：功能 → 位置")
            form_row("和弦根音", make_option(card, chord_root, list(TONIC_LABELS)), "和弦类型在训练页面中选择并可随时切换")
            form_row("参考按法", make_option(card, chord_hint, ["不显示按法", "显示参考按法"]), "按当前和弦类型动态匹配包含目标的完整指型")
        elif mode == "arpeggio":
            accidental.set("十二音 · 降号")
            form_row("和弦根音", make_option(card, arpeggio_root, list(TONIC_LABELS)), "琶音类型进入训练后可随时切换")
            form_row("路径类型", make_option(card, arpeggio_style, ["CAGED 指型", "扫拨路径"]), "扫拨可从所选范围内的 6/5/4/3 弦根音起步，每根弦安排 1–2 个音并走到 1 弦")
            form_row("路径方向", make_option(card, arpeggio_direction, ["上行", "下行", "往返"]), "起点会直接给出，之后按音高顺序逐音点击")
            form_row("临时记号", make_option(card, accidental, ["十二音 · 降号", "十二音 · 升号"]), "只影响根音与和弦标记")
        elif mode == "adaptive":
            adaptive_modes = [
                details[0]
                for key, details in MODE_DETAILS.items()
                if key != "adaptive"
            ]
            form_row(
                "复习范围",
                make_option(card, adaptive_scope, ["全部指板训练"] + adaptive_modes, width=18),
                "有历史记录时优先复习薄弱目标；无记录时自动进行均衡探索",
            )

        string_frame = tk.Frame(card, bg=COLORS["panel"])
        string_vars = [tk.BooleanVar(value=True) for _ in range(6)]
        for index in range(6):
            check = make_checkbutton(
                string_frame,
                f"{STRING_NUMBERS[index]}弦 {OPEN_STRING_NAMES[index]}",
                string_vars[index],
            )
            check.pack(side="left", padx=(0, 12))
        form_row("练习琴弦", string_frame)

        fret_frame = tk.Frame(card, bg=COLORS["panel"])
        fret_start = tk.StringVar(value="0")
        fret_end = tk.StringVar(value="15" if mode == "arpeggio" else "12")
        for text_value, variable in (("起始", fret_start), ("结束", fret_end)):
            tk.Label(fret_frame, text=text_value, bg=COLORS["panel"], fg=COLORS["muted"]).pack(side="left", padx=(0, 6))
            make_spinbox(fret_frame, variable).pack(side="left", padx=(0, 16), ipady=4)
        form_row("品位范围", fret_frame, "0 代表空弦；MVP 支持 0–24 品")

        goal_frame = tk.Frame(card, bg=COLORS["panel"])
        goal_kind = tk.StringVar(value="按题数")
        goal_value = tk.StringVar(value="20")
        make_option(goal_frame, goal_kind, ["按题数", "按分钟"], width=10).pack(side="left", padx=(0, 10))
        make_entry(goal_frame, goal_value, width=8).pack(side="left", ipady=7)
        form_row("训练目标", goal_frame, "限时到达后会先答完当前题")

        tips = {
            "note_selection": "题目给出音名/音级并高亮一根弦。请直接点击品位。",
            "note_identification": "指板上会出现问号标记，请从下方按钮中选择答案。",
            "interval": "A、B 音高差不超过八度，且弦距 ≤ 2、品差 ≤ 5，音程忽略方向。",
            "scale": "可固定主音或随机训练。局部指型用 R 标根音、圆点标调内音，且不在目标琴弦增加提示点。",
            "chord": "设置页只固定根音；和弦类型进入训练后选择，参考圆点不泄露答案。",
            "arpeggio": "CAGED 路径保持完整指型；扫拨按真实音高从多种根音弦起步，并高亮提示下一目标弦，答错不会重置进度。",
            "adaptive": "系统约 88% 选择历史薄弱目标，保留少量探索题，避免只练已经出现过的内容。",
        }
        tip_frame = tk.Frame(card, bg=COLORS["header"], padx=14, pady=10, highlightbackground=COLORS["line_bright"], highlightthickness=1)
        make_badge(tip_frame, "HOW IT WORKS", "primary").pack(side="left", padx=(0, 12))
        tk.Label(
            tip_frame,
            text=tips[mode],
            bg=COLORS["header"],
            fg=COLORS["muted"],
            font=(FONT, 9),
            justify="left",
        ).pack(side="left")
        tip_frame.grid(row=row_index, column=0, columnspan=3, sticky="ew", pady=(13, 10))
        row_index += 1

        actions = tk.Frame(card, bg=COLORS["panel"])
        actions.grid(row=row_index, column=0, columnspan=3, sticky="e", pady=(6, 0))
        styled_button(actions, "返回", self.show_dashboard).pack(side="left", padx=6)

        def begin() -> None:
            strings = [index for index, variable in enumerate(string_vars) if variable.get()]
            try:
                start = int(fret_start.get())
                end = int(fret_end.get())
                if not strings:
                    raise ValueError("请至少选择一根琴弦")
                if not (0 <= start <= end <= 24):
                    raise ValueError("品位范围需满足 0 ≤ 起始 ≤ 结束 ≤ 24")
                value = float(goal_value.get())
                if goal_kind.get() == "按题数":
                    if not value.is_integer() or not 1 <= value <= 500:
                        raise ValueError("题数需为 1–500 的整数")
                    goal_type = "questions"
                else:
                    if not 0.1 <= value <= 180:
                        raise ValueError("时长需为 0.1–180 分钟")
                    goal_type = "minutes"
            except ValueError as error:
                messagebox.showerror("设置不可用", str(error), parent=self.root)
                return

            accidental_map = {
                "自然音（7 音）": "natural",
                "十二音 · 升号": "sharp",
                "十二音 · 降号": "flat",
            }
            config: dict[str, object] = {
                "mode": mode,
                "strings": strings,
                "fret_start": start,
                "fret_end": end,
                "goal_type": goal_type,
                "goal_value": value,
                "accidental_mode": accidental_map.get(accidental.get(), "flat"),
                "representation": "degree" if representation.get().startswith("唱名") else "note",
                "tonic": TONIC_LABELS[tonic.get()],
                "scale_name": scale_name.get(),
                "scale_root": None if scale_root.get() == "随机主音" else TONIC_LABELS[scale_root.get()],
                "scale_direction": "degree_to_root" if scale_direction.get().startswith("音级") else "root_to_degree",
                "scale_hint": "shape" if scale_hint.get() == "显示局部指型" else "none",
                "chord_direction": "identify" if chord_direction.get() == "内音识别" else "locate",
                "chord_root": TONIC_LABELS[chord_root.get()],
                "chord_quality": "大三和弦",
                "chord_hint": {
                    "不显示按法": "none",
                    "显示参考按法": "shape",
                }[chord_hint.get()],
                "arpeggio_root": TONIC_LABELS[arpeggio_root.get()],
                "arpeggio_style": "sweep" if arpeggio_style.get() == "扫拨路径" else "caged",
                "arpeggio_direction": {
                    "上行": "ascending",
                    "下行": "descending",
                    "往返": "round_trip",
                }[arpeggio_direction.get()],
                "adaptive_scope": None if adaptive_scope.get() == "全部指板训练" else adaptive_scope.get(),
            }
            self.show_training(config)

        styled_button(actions, "开始训练", begin, primary=True, width=15).pack(side="left", padx=6)

    def show_training(self, config: dict[str, object]) -> None:
        TrainingSessionView(self, config).mount()

    def show_session_result(self, result: dict[str, float | int], mode: str) -> None:
        page = self._new_page()
        self._header(page, "本次训练完成", show_navigation=False)
        center = panel(page, 30, border_color=COLORS["good"])
        center.place(relx=0.5, rely=0.52, anchor="center", width=850)
        SunsetRule(center, height=4).pack(fill="x", pady=(0, 18))
        hero = tk.Frame(center, bg=COLORS["panel"])
        hero.pack(fill="x")
        title_block = tk.Frame(hero, bg=COLORS["panel"])
        title_block.pack(side="left")
        make_badge(title_block, "SESSION COMPLETE  //  DATA SAVED", "success").pack(anchor="w")
        tk.Label(title_block, text=MODE_DETAILS[mode][0], bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 27, "bold")).pack(anchor="w", pady=(10, 3))
        tk.Label(title_block, text="本次训练记录已写入你的本地档案。", bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 10)).pack(anchor="w")
        tk.Label(hero, text="✓", bg=COLORS["panel"], fg=COLORS["good"], font=(MONO, 32, "bold")).pack(side="right", padx=12)
        values = [
            ("完成题数", str(result["completed"])),
            ("首答正确率", f"{result['first_try_rate']:.0f}%"),
            ("平均反应", f"{result['average_ms'] / 1000:.2f}s" if result["completed"] else "—"),
            ("错误次数", str(result["wrong_total"])),
        ]
        make_metric_grid(center, values).pack(fill="x", pady=(20, 0))
        buttons = tk.Frame(center, bg=COLORS["panel"])
        buttons.pack(fill="x", pady=(24, 0))
        styled_button(buttons, "查看训练数据", lambda: self.show_stats(MODE_DETAILS[mode][0])).pack(side="left")
        styled_button(buttons, "返回首页", self.show_dashboard).pack(side="right", padx=(8, 0))
        styled_button(buttons, "按原项目再练", lambda: self.show_setup(mode), primary=True).pack(side="right")

    def show_stats(self, mode_filter: str | None = None, time_filter: str = "近 7 天") -> None:
        page = self._new_page()
        self._header(page, "训练数据" if mode_filter is None else f"训练数据 · {mode_filter}")
        viewport, _stats_scroll = self._scrollable_surface(page)
        body = tk.Frame(viewport, bg=COLORS["bg"], padx=24, pady=4)
        body.pack(fill="both", expand=True)
        since, activity_days = _stats_time_scope(time_filter)
        summary = self.store.summary(self.active_user, mode_filter, since, activity_days)
        all_recorded_attempts = self.store.attempts(self.active_user)
        all_attempts = self.store.attempts(self.active_user, since)
        attempts = [item for item in all_attempts if item.get("mode") == mode_filter] if mode_filter else all_attempts

        filter_bar = panel(body, 6, background=COLORS["header"], border_color=COLORS["line"])
        filter_bar.pack(fill="x", pady=(0, 6))
        tk.Frame(filter_bar, bg=COLORS["primary"], width=4).pack(side="left", fill="y", padx=(0, 10))
        make_badge(filter_bar, "DATA SCOPE", "primary").pack(side="left", padx=(0, 10))
        filter_value = tk.StringVar(value=mode_filter or "全部训练")
        known_modes = [details[0] for details in MODE_DETAILS.values()]
        recorded_modes = sorted({str(item.get("mode")) for item in all_recorded_attempts if item.get("mode")})
        filter_options = ["全部训练"] + known_modes + THEORY_MODE_NAMES + [
            mode for mode in recorded_modes if mode not in known_modes and mode not in THEORY_MODE_NAMES
        ]
        make_option(
            filter_bar,
            filter_value,
            filter_options,
            width=14,
            command=lambda value: self.show_stats(None if value == "全部训练" else value, time_filter),
        ).pack(side="left")
        time_value = tk.StringVar(value=time_filter)
        make_option(
            filter_bar,
            time_value,
            list(STATS_TIME_FILTERS),
            width=12,
            command=lambda value: self.show_stats(mode_filter, value),
        ).pack(side="left", padx=(10, 0))
        tk.Label(filter_bar, text="指标与图表同步筛选", bg=COLORS["header"], fg=COLORS["muted"], font=(FONT, 9)).pack(side="left", padx=12)
        make_badge(filter_bar, f"{len(attempts):03d} RECORDS", "neutral").pack(side="right")
        values = [
            ("范围内完成", str(summary["total"])),
            ("首答正确率", f"{summary['first_try_rate']:.1f}%"),
            ("平均反应", f"{summary['average_ms'] / 1000:.2f}s" if summary["total"] else "—"),
            ("范围内错误", str(summary["wrong_total"])),
        ]
        make_metric_grid(body, values, value_size=16, padding=8).pack(fill="x", pady=(0, 6))

        toolbar = tk.Frame(body, bg=COLORS["bg"])
        toolbar.pack(fill="x", pady=(0, 5))
        tk.Label(toolbar, text="可视化概览", bg=COLORS["bg"], fg=COLORS["text"], font=(DISPLAY, 13, "bold")).pack(side="left")
        tk.Label(toolbar, text="TREND  /  ACTIVITY  /  WEAK TARGETS", bg=COLORS["bg"], fg=COLORS["muted_dark"], font=(MONO, 8)).pack(side="left", padx=12)
        styled_button(toolbar, "查看作答明细", lambda: self.show_attempt_details(mode_filter, time_filter), compact=True).pack(side="right")

        chart_row = tk.Frame(body, bg=COLORS["bg"], height=185)
        chart_row.pack(fill="x", pady=(0, 7))
        chart_row.pack_propagate(False)
        trend = ResponseTrendChart(chart_row, attempts, height=185)
        trend.pack(side="left", fill="both", expand=True, padx=(0, 10))
        activity_scope = "全部记录 · 日图近 30 天" if time_filter == "全部记录" else time_filter
        activity = ActivityChart(chart_row, summary["activity"], activity_scope, width=330, height=185)
        activity.pack(side="right", fill="y")

        heatmap_row = tk.Frame(body, bg=COLORS["bg"], height=320)
        heatmap_row.pack(fill="x")
        heatmap_row.pack_propagate(False)
        accuracy_heatmap = WeakTargetHeatmap(heatmap_row, summary["target_metrics"], "accuracy", height=320)
        accuracy_heatmap.pack(side="left", fill="both", expand=True, padx=(0, 5))
        speed_heatmap = WeakTargetHeatmap(heatmap_row, summary["target_metrics"], "speed", height=320)
        speed_heatmap.pack(side="left", fill="both", expand=True, padx=(5, 0))

    def show_attempt_details(self, mode_filter: str | None = None, time_filter: str = "近 7 天") -> None:
        page = self._new_page()
        self._header(page, "作答明细" if mode_filter is None else f"作答明细 · {mode_filter}")
        body = tk.Frame(page, bg=COLORS["bg"], padx=34, pady=8)
        body.pack(fill="both", expand=True)
        toolbar = tk.Frame(body, bg=COLORS["bg"])
        toolbar.pack(fill="x", pady=(0, 10))
        tk.Label(toolbar, text=f"{time_filter} · 最多 200 条记录", bg=COLORS["bg"], fg=COLORS["text"], font=(DISPLAY, 13, "bold")).pack(side="left")
        tk.Label(toolbar, text="可用于追溯具体题目；薄弱判断请优先查看可视化概览。", bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 9)).pack(side="left", padx=14)
        styled_button(toolbar, "返回可视化", lambda: self.show_stats(mode_filter, time_filter), primary=True, compact=True).pack(side="right")

        recent = panel(body, 18, border_color=COLORS["line_bright"])
        recent.pack(fill="both", expand=True)
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Trainer.Treeview", background=COLORS["panel_2"], fieldbackground=COLORS["panel_2"], foreground=COLORS["text"], rowheight=29, borderwidth=0, font=(FONT, 9))
        style.configure("Trainer.Treeview.Heading", background=COLORS["line"], foreground=COLORS["text"], relief="flat", font=(FONT, 9, "bold"))
        style.map(
            "Trainer.Treeview",
            background=[("selected", COLORS["primary_dark"])],
            foreground=[("selected", COLORS["text"])],
        )
        style.map(
            "Trainer.Treeview.Heading",
            background=[("active", COLORS["primary_dark"])],
            foreground=[("active", COLORS["text"])],
        )
        tree = ttk.Treeview(recent, columns=("mode", "subtype", "answer", "time", "first", "errors"), show="headings", style="Trainer.Treeview")
        headings = (
            ("mode", "模式", 110),
            ("subtype", "方向", 110),
            ("answer", "目标", 280),
            ("time", "反应", 90),
            ("first", "首答", 70),
            ("errors", "错误", 70),
        )
        for key, label, width in headings:
            tree.heading(key, text=label)
            tree.column(key, width=width, anchor="w", stretch=key == "answer")
        since, _activity_days = _stats_time_scope(time_filter)
        attempts = self.store.attempts(self.active_user, since)
        if mode_filter:
            attempts = [item for item in attempts if item.get("mode") == mode_filter]
        for item in reversed(attempts[-200:]):
            first_try = bool(item.get("first_try_correct"))
            tree.insert(
                "",
                "end",
                values=(
                    item.get("mode", ""),
                    item.get("subtype", ""),
                    item.get("target_label", item.get("answer_label", "")),
                    f"{int(item.get('response_ms', 0)) / 1000:.2f}s",
                    "是" if first_try else "否",
                    item.get("wrong_count", 0),
                ),
                tags=("pass" if first_try else "retry",),
            )
        tree.tag_configure("pass", foreground=COLORS["text"])
        tree.tag_configure("retry", foreground=COLORS["bad"])
        scrollbar = ttk.Scrollbar(recent, orient="vertical", command=tree.yview, style="Trainer.Vertical.TScrollbar")
        tree.configure(yscrollcommand=scrollbar.set)
        tree.bind("<FocusIn>", lambda _event: recent.configure(highlightbackground=COLORS["focus"]), add="+")
        tree.bind("<FocusOut>", lambda _event: recent.configure(highlightbackground=COLORS["line_bright"]), add="+")
        scrollbar.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)


    def show_theory_result(
        self,
        result: dict[str, float | int],
        topic: str,
        difficulty: int,
        question_count: int,
        session_options: dict[str, object] | None = None,
    ) -> None:
        page = self._new_page()
        self._header(page, "理论训练完成", show_navigation=False)
        center = panel(page, 30, border_color=COLORS["blue"])
        center.place(relx=0.5, rely=0.52, anchor="center", width=850)
        SunsetRule(center, height=4).pack(fill="x", pady=(0, 18))
        hero = tk.Frame(center, bg=COLORS["panel"])
        hero.pack(fill="x")
        title_block = tk.Frame(hero, bg=COLORS["panel"])
        title_block.pack(side="left")
        make_badge(title_block, "THEORY COMPLETE  //  DATA SAVED", "info").pack(anchor="w")
        tk.Label(title_block, text=THEORY_TOPIC_LABELS[topic], bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 26, "bold")).pack(anchor="w", pady=(10, 3))
        tk.Label(title_block, text=_theory_session_label(topic, difficulty, session_options), bg=COLORS["panel"], fg=COLORS["muted"], font=(FONT, 10)).pack(anchor="w")
        tk.Label(hero, text="✓", bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 32, "bold")).pack(side="right", padx=12)
        values = [
            ("完成题数", str(result["completed"])),
            ("首答正确率", f"{result['first_try_rate']:.0f}%"),
            ("平均反应", f"{result['average_ms'] / 1000:.2f}s" if result["completed"] else "—"),
            ("错误次数", str(result["wrong_total"])),
        ]
        make_metric_grid(center, values).pack(fill="x", pady=(20, 0))
        actions = tk.Frame(center, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(24, 0))
        styled_button(actions, "查看训练数据", lambda: self.show_stats(THEORY_TOPIC_MODES[topic])).pack(side="left")
        styled_button(actions, "理论首页", self.show_theory).pack(side="right", padx=(8, 0))
        styled_button(actions, "按原设置再练", lambda: self.show_theory_training(topic, difficulty, question_count, session_options), primary=True).pack(side="right")


class TheoryTrainingView:
    TOPIC_LABELS = THEORY_TOPIC_LABELS

    def __init__(
        self,
        app: TrainerApplication,
        topic: str,
        difficulty: int = 1,
        question_count: int = 10,
        session_options: dict[str, object] | None = None,
    ) -> None:
        if topic not in self.TOPIC_LABELS:
            raise ValueError("unknown theory topic")
        self.app = app
        self.topic = topic
        self.difficulty = min(max(difficulty, 1), max(THEORY_DIFFICULTIES[topic]))
        self.question_count = min(max(question_count, 1), 100)
        self.session_options = dict(session_options or {})
        self.factory = TheoryQuestionFactory()
        self.question: TheoryQuestion | None = None
        self.page: tk.Frame | None = None
        self.prompt_label: tk.Label | None = None
        self.status_label: tk.Label | None = None
        self.progress_label: tk.Label | None = None
        self.options_frame: tk.Frame | None = None
        self.notation_canvas: StaffNotationCanvas | None = None
        self.question_started = 0.0
        self.session_id = uuid.uuid4().hex
        self.completed = 0
        self.first_try_correct = 0
        self.wrong_total = 0
        self.response_values: list[int] = []
        self.current_wrong: list[str] = []
        self.harmony_selection: dict[str, str] = {}
        self.locked = False
        self.ended = False

    def mount(self) -> None:
        page = self.app._new_page()
        self.page = page
        header_shell = tk.Frame(page, bg=COLORS["bg"], padx=24, pady=10)
        header_shell.pack(fill="x")
        header = panel(header_shell, 12, background=COLORS["header"], border_color=COLORS["line"])
        header.pack(fill="x")
        left = tk.Frame(header, bg=COLORS["header"])
        left.pack(side="left")
        make_badge(left, "LIVE THEORY SESSION", "primary").pack(side="left", padx=(0, 12))
        title_stack = tk.Frame(left, bg=COLORS["header"])
        title_stack.pack(side="left")
        tk.Label(title_stack, text=self.TOPIC_LABELS[self.topic], bg=COLORS["header"], fg=COLORS["text"], font=(DISPLAY, 16, "bold")).pack(anchor="w")
        self.progress_label = tk.Label(title_stack, text=f"00 / {self.question_count:02d}  //  {_theory_session_label(self.topic, self.difficulty, self.session_options)}", bg=COLORS["header"], fg=COLORS["muted"], font=(MONO, 8))
        self.progress_label.pack(anchor="w")
        styled_button(header, "结束训练", self.request_finish, compact=True, danger=True).pack(side="right")
        SunsetRule(header, height=3).pack(side="bottom", fill="x", pady=(6, 0))

        body = tk.Frame(page, bg=COLORS["bg"], padx=60, pady=18)
        body.pack(fill="both", expand=True)
        question_card = panel(body, 25, border_color=COLORS["line"])
        question_card.pack(fill="x")
        make_badge(question_card, "ACTIVE RECALL  //  SELECT ONE", "info").pack()
        self.prompt_label = tk.Label(question_card, text="", bg=COLORS["panel"], fg=COLORS["text"], font=(DISPLAY, 20, "bold"), wraplength=920, justify="center")
        self.prompt_label.pack(pady=(14, 15))
        if self.topic == "staff":
            self.notation_canvas = StaffNotationCanvas(question_card, height=150)
            self.notation_canvas.pack(fill="x", pady=(0, 12))
        self.status_label = tk.Label(question_card, text="", bg=COLORS["panel_2"], fg=COLORS["muted"], font=(MONO, 9, "bold"), wraplength=850, justify="center", padx=14, pady=8)
        self.status_label.pack(fill="x")
        self.options_frame = tk.Frame(body, bg=COLORS["bg"])
        self.options_frame.pack(fill="both", expand=True, pady=(15, 0))
        self._next_question()

    def _generate(self) -> TheoryQuestion:
        if self.topic == "interval":
            return self.factory.interval_question(self.difficulty)
        if self.topic == "chord":
            return self.factory.chord_question(self.difficulty)
        if self.topic == "scale":
            return self.factory.scale_question(self.difficulty)
        if self.topic == "harmony":
            root_value = self.session_options.get("root")
            return self.factory.harmony_question(
                str(self.session_options.get("scale_name", "自然大调")),
                str(self.session_options.get("chord_size", "triad")),
                str(self.session_options.get("direction", "degree_to_chord")),
                str(root_value) if root_value else None,
            )
        if self.topic == "progression":
            root_value = self.session_options.get("root")
            return self.factory.progression_question(
                str(self.session_options.get("direction", "function_to_chords")),
                str(root_value) if root_value else None,
            )
        return self.factory.staff_question(self.difficulty)

    def _next_question(self) -> None:
        if self.ended:
            return
        if self.completed >= self.question_count:
            self.finish()
            return
        self.question = self._generate()
        self.question_started = time.monotonic()
        self.current_wrong = []
        self.harmony_selection = {}
        self.locked = False
        assert self.prompt_label is not None and self.status_label is not None and self.options_frame is not None
        self.prompt_label.configure(text=self.question.prompt)
        if self.notation_canvas is not None:
            self.notation_canvas.show_note(str(self.question.metadata["staff_note"]))
        self.status_label.configure(text="READY  //  选择正确答案；答错后继续计时", fg=COLORS["muted"])
        if self.progress_label is not None:
            self.progress_label.configure(text=f"{self.completed:02d} / {self.question_count:02d}  //  {_theory_session_label(self.topic, self.difficulty, self.session_options)}")
        for child in self.options_frame.winfo_children():
            child.destroy()
        if self.question.metadata.get("response_mode") == "harmony_builder":
            self._render_harmony_builder()
            return
        columns = 2 if len(self.question.options) <= 4 else 3
        rows = (len(self.question.options) + columns - 1) // columns
        for column in range(columns):
            self.options_frame.grid_columnconfigure(column, weight=1, uniform="theory_option")
        for row in range(rows):
            self.options_frame.grid_rowconfigure(row, weight=1, uniform="theory_option")
        for index, option in enumerate(self.question.options):
            button = styled_button(self.options_frame, option, lambda selected=option: self._answer(selected))
            button.configure(font=(FONT, 10 if columns == 3 else 11, "bold"), wraplength=270 if columns == 3 else 430, justify="center", padx=10, pady=11 if columns == 3 else 13)
            button.grid(row=index // columns, column=index % columns, sticky="nsew", padx=5, pady=5)

    def _render_harmony_builder(self) -> None:
        if self.question is None or self.options_frame is None:
            return
        for child in self.options_frame.winfo_children():
            child.destroy()
        groups: list[tuple[str, str, tuple[str, ...]]] = [
            ("root", "01  根音区", tuple(str(value) for value in self.question.metadata["root_options"])),
            ("triad", "02  三和弦区", TRIAD_QUALITY_OPTIONS),
        ]
        if self.question.metadata.get("chord_size") == "seventh":
            groups.append(("seventh", "03  七音区", SEVENTH_KIND_OPTIONS))
        selected_parts = [self.harmony_selection.get(key, "—") for key, _label, _values in groups]
        display = tk.Label(
            self.options_frame,
            text=f"YOUR CHORD  //  {'  +  '.join(selected_parts)}",
            bg=COLORS["panel_active"],
            fg=COLORS["accent"],
            font=(MONO, 10, "bold"),
            padx=14,
            pady=6,
        )
        display.pack(fill="x", pady=(0, 8))
        group_row = tk.Frame(self.options_frame, bg=COLORS["bg"])
        group_row.pack(fill="both", expand=True)
        for column, (key, label, values) in enumerate(groups):
            group_row.grid_columnconfigure(column, weight=1, uniform="harmony_builder")
            group = panel(group_row, 8, border_color=COLORS["line_bright"])
            group.grid(row=0, column=column, sticky="nsew", padx=5)
            tk.Label(group, text=label, bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 9, "bold")).pack(anchor="w", pady=(0, 4))
            choices = tk.Frame(group, bg=COLORS["panel"])
            choices.pack(fill="both", expand=True)
            for choice_column in range(2):
                choices.grid_columnconfigure(choice_column, weight=1, uniform=f"harmony_{key}")
            for index, value in enumerate(values):
                selected = self.harmony_selection.get(key) == value
                button = styled_button(choices, value, lambda part=key, choice=value: self._select_harmony_part(part, choice), selected=selected, compact=True)
                button.configure(font=(FONT, 8, "bold"), wraplength=100, justify="center", padx=4, pady=2)
                button.grid(row=index // 2, column=index % 2, sticky="nsew", padx=2, pady=1)

    def _select_harmony_part(self, part: str, value: str) -> None:
        if self.locked or self.question is None:
            return
        order = ["root", "triad"]
        if self.question.metadata.get("chord_size") == "seventh":
            order.append("seventh")
        selected_index = order.index(part)
        missing_prior = next((key for key in order[:selected_index] if key not in self.harmony_selection), None)
        if missing_prior is not None:
            labels = {"root": "根音", "triad": "三和弦性质", "seventh": "七音类型"}
            if self.status_label is not None:
                self.status_label.configure(text=f"ORDER  //  请先选择{labels[missing_prior]}", fg=COLORS["accent"])
            return
        self.harmony_selection[part] = value
        for later_part in order[selected_index + 1:]:
            self.harmony_selection.pop(later_part, None)
        if all(key in self.harmony_selection for key in order):
            assembled = " · ".join(self.harmony_selection[key] for key in order)
            self._answer(assembled)
            if not self.locked:
                self.harmony_selection = {}
        self._render_harmony_builder()

    def _answer(self, selected: str) -> None:
        if self.locked or self.question is None or self.status_label is None:
            return
        elapsed_ms = int((time.monotonic() - self.question_started) * 1000)
        if selected != self.question.answer:
            self.current_wrong.append(selected)
            self.wrong_total += 1
            self.status_label.configure(text="RETRY  //  再想想，错误选择已记录", fg=COLORS["bad"])
            return
        self.locked = True
        self.completed += 1
        self.response_values.append(elapsed_ms)
        if not self.current_wrong:
            self.first_try_correct += 1
        self.app.store.add_attempt(
            self.app.active_user,
            {
                "session_id": self.session_id,
                "mode": self.question.topic,
                "subtype": f"{self.TOPIC_LABELS[self.topic]} · {_theory_session_label(self.topic, self.difficulty, self.session_options)}",
                "prompt": self.question.prompt,
                "answer_label": self.question.answer,
                "target_label": self.question.target_label,
                "response_ms": elapsed_ms,
                "first_try_correct": not self.current_wrong,
                "wrong_count": len(self.current_wrong),
                "wrong_answers": list(self.current_wrong),
                "metadata": {
                    **self.question.metadata,
                    "explanation": self.question.explanation,
                    "difficulty": self.difficulty,
                    "session_options": dict(self.session_options),
                },
            },
        )
        self.status_label.configure(text=f"PASS  //  {elapsed_ms / 1000:.2f}s  //  {self.question.explanation}", fg=COLORS["good"])
        if self.progress_label is not None:
            self.progress_label.configure(text=f"{self.completed:02d} / {self.question_count:02d}  //  {_theory_session_label(self.topic, self.difficulty, self.session_options)}")
        if self.page is not None and self.page.winfo_exists():
            self.page.after(1550 if self.topic in ("harmony", "staff") else 1050, self._next_question)

    def request_finish(self) -> None:
        if messagebox.askyesno("提前结束", "结束当前理论训练吗？已完成题目会保留。", parent=self.app.root):
            self.finish()

    def finish(self) -> None:
        if self.ended:
            return
        self.ended = True
        result: dict[str, float | int] = {
            "completed": self.completed,
            "first_try_rate": self.first_try_correct / self.completed * 100 if self.completed else 0.0,
            "average_ms": sum(self.response_values) / len(self.response_values) if self.response_values else 0.0,
            "wrong_total": self.wrong_total,
        }
        self.app.show_theory_result(result, self.topic, self.difficulty, self.question_count, self.session_options)


class TrainingSessionView:
    def __init__(self, app: TrainerApplication, config: dict[str, object]) -> None:
        self.app = app
        self.config = config
        self.page: tk.Frame | None = None
        self.factory = QuestionFactory()
        self.question: Question | None = None
        self.question_started = 0.0
        self.session_started = time.monotonic()
        self.session_id = uuid.uuid4().hex
        self.completed = 0
        self.first_try_correct = 0
        self.wrong_total = 0
        self.response_values: list[int] = []
        self.current_wrong: list[str] = []
        self.locked = False
        self.ended = False
        self.progress_label: tk.Label | None = None
        self.prompt_label: tk.Label | None = None
        self.context_label: tk.Label | None = None
        self.status_label: tk.Label | None = None
        self.choice_frame: tk.Frame | None = None
        self.fretboard: FretboardCanvas | None = None
        self.audio_button: tk.Button | None = None
        self.chord_quality_var: tk.StringVar | None = None
        adaptive_scope = self.config.get("adaptive_scope")
        self.adaptive_candidates = self.app.store.adaptive_review_candidates(
            self.app.active_user,
            str(adaptive_scope) if adaptive_scope else None,
        ) if self.config.get("mode") == "adaptive" else []
        self.adaptive_context = ""
        self.last_adaptive_key = ""
        self.path_index = 0
        self.path_split_ms: list[int] = []
        self.path_last_step = 0.0

    def mount(self) -> None:
        page = self.app._new_page()
        self.page = page
        mode_name = MODE_DETAILS[str(self.config["mode"])][0]
        header_shell = tk.Frame(page, bg=COLORS["bg"], padx=24, pady=5)
        header_shell.pack(fill="x")
        header = panel(header_shell, 7, background=COLORS["header"], border_color=COLORS["line"])
        header.pack(fill="x")
        left = tk.Frame(header, bg=COLORS["header"])
        left.pack(side="left")
        make_badge(left, "LIVE", "primary").pack(side="left", padx=(0, 9))
        title_stack = tk.Frame(left, bg=COLORS["header"])
        title_stack.pack(side="left")
        tk.Label(title_stack, text=mode_name, bg=COLORS["header"], fg=COLORS["text"], font=(DISPLAY, 14, "bold")).pack(anchor="w")
        self.progress_label = tk.Label(title_stack, text="LOADING  //  准备题目…", bg=COLORS["header"], fg=COLORS["muted"], font=(MONO, 8))
        self.progress_label.pack(anchor="w")
        styled_button(header, "结束", self.request_finish, compact=True, danger=True).pack(side="right")
        self.audio_button = styled_button(header, "▶  播放", self.play_question_audio, compact=True)
        self.audio_button.pack(side="right", padx=8)
        if not self.app.settings["audio_enabled"]:
            self.audio_button.configure(state="disabled", cursor="arrow")
        if self.config["mode"] in ("chord", "arpeggio"):
            chord_controls = tk.Frame(header, bg=COLORS["header"])
            chord_controls.pack(side="right", padx=8)
            control_label = "琶音类型" if self.config["mode"] == "arpeggio" else "和弦类型"
            tk.Label(chord_controls, text=control_label, bg=COLORS["header"], fg=COLORS["muted"], font=(FONT, 9, "bold")).pack(side="left", padx=(0, 6))
            self.chord_quality_var = tk.StringVar(value=str(self.config["chord_quality"]))
            make_option(
                chord_controls,
                self.chord_quality_var,
                list(CHORD_QUALITIES),
                width=11,
                command=self._change_chord_quality,
            ).pack(side="left")
        SunsetRule(header, height=2).pack(side="bottom", fill="x", pady=(4, 0))

        main = tk.Frame(page, bg=COLORS["bg"], padx=24, pady=2)
        main.pack(fill="both", expand=True)
        prompt_panel = panel(main, 12, border_color=COLORS["blue"])
        prompt_panel.pack(fill="x", pady=(0, 9))
        self.prompt_label = tk.Label(
            prompt_panel,
            text="",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=(DISPLAY, 17, "bold"),
            wraplength=1020,
            justify="center",
        )
        self.prompt_label.pack()
        self.context_label = tk.Label(prompt_panel, text="", bg=COLORS["panel"], fg=COLORS["blue"], font=(MONO, 8, "bold"))
        self.status_label = tk.Label(prompt_panel, text="READY  //  看清题目后作答，计时已开始", bg=COLORS["panel_2"], fg=COLORS["muted"], font=(MONO, 8, "bold"), padx=12, pady=6)
        self.status_label.pack(fill="x", pady=(7, 0))

        self.fretboard = FretboardCanvas(
            main,
            theme=str(self.app.settings["instrument_style"]),
            fret_spacing=str(self.app.settings["fret_spacing"]),
            neck_width=str(self.app.settings["neck_width"]),
            fixed_vertical_scale=True,
            height=330,
        )
        self.fretboard.pack(fill="both", expand=True)
        self.choice_frame = tk.Frame(main, bg=COLORS["bg"], pady=4)
        self.choice_frame.pack(fill="x")
        self._next_question()
        self._tick()

    def _generate_question(self) -> Question:
        mode = str(self.config["mode"])
        common = (
            list(self.config["strings"]),
            int(self.config["fret_start"]),
            int(self.config["fret_end"]),
        )
        if mode == "adaptive":
            return self._generate_adaptive_question()
        if mode == "note_selection":
            return self.factory.note_selection(
                *common,
                str(self.config["accidental_mode"]),
                str(self.config["representation"]),
                self._optional_int(self.config, "tonic") or 0,
            )
        if mode == "note_identification":
            return self.factory.note_identification(
                *common,
                str(self.config["accidental_mode"]),
                str(self.config["representation"]),
                int(self.config["tonic"]),
            )
        if mode == "interval":
            return self.factory.interval_identification(*common)
        if mode == "scale":
            scale_root_value = self.config.get("scale_root")
            return self.factory.scale_training(
                *common,
                str(self.config["scale_name"]),
                str(self.config["scale_direction"]),
                str(self.config["accidental_mode"]),
                int(scale_root_value) if scale_root_value is not None else None,
                None,
                str(self.config.get("scale_hint", "none")),
            )
        if mode == "chord":
            return self.factory.chord_training(
                *common,
                int(self.config["chord_root"]),
                str(self.config["chord_quality"]),
                str(self.config["chord_direction"]),
                str(self.config["chord_hint"]),
                str(self.config["accidental_mode"]),
            )
        if mode == "arpeggio":
            return self.factory.arpeggio_path(
                *common,
                int(self.config["arpeggio_root"]),
                str(self.config["chord_quality"]),
                str(self.config["arpeggio_direction"]),
                str(self.config["accidental_mode"]),
                str(self.config.get("arpeggio_style", "caged")),
            )
        raise ValueError("unknown training mode")

    @staticmethod
    def _optional_int(metadata: dict[str, object], key: str) -> int | None:
        value = metadata.get(key)
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    def _adaptive_source_keys(self) -> list[str]:
        scope = self.config.get("adaptive_scope")
        available = {
            details[0]: key
            for key, details in MODE_DETAILS.items()
            if key != "adaptive"
        }
        if scope:
            selected = available.get(str(scope))
            return [selected] if selected else []
        return list(available.values())

    def _generate_adaptive_for_source(
        self,
        source_key: str,
        candidate: dict[str, object] | None = None,
    ) -> Question:
        common = (
            list(self.config["strings"]),
            int(self.config["fret_start"]),
            int(self.config["fret_end"]),
        )
        attempt = candidate.get("attempt", {}) if candidate else {}
        attempt = attempt if isinstance(attempt, dict) else {}
        metadata_value = attempt.get("metadata", {})
        metadata: dict[str, object] = metadata_value if isinstance(metadata_value, dict) else {}
        subtype = str(candidate.get("source_subtype", "")) if candidate else ""
        accidental_mode = str(metadata.get("accidental_mode", "flat"))
        if accidental_mode not in ("natural", "sharp", "flat"):
            accidental_mode = "flat"

        if source_key == "note_selection":
            representation = str(metadata.get("representation", "degree" if subtype == "唱名" else "note"))
            tonic = self._optional_int(metadata, "tonic") or 0
            target_string_value = self._optional_int(metadata, "target_string")
            target_string = None
            if target_string_value in STRING_NUMBERS:
                target_string = STRING_NUMBERS.index(target_string_value)
            return self.factory.note_selection(
                *common,
                accidental_mode,
                representation,
                tonic,
                self._optional_int(metadata, "pitch_class") if candidate else None,
                target_string if candidate else None,
            )
        if source_key == "note_identification":
            representation = str(metadata.get("representation", "degree" if subtype == "唱名" else "note"))
            tonic = self._optional_int(metadata, "tonic") or 0
            return self.factory.note_identification(
                *common,
                accidental_mode,
                representation,
                tonic,
                self._optional_int(metadata, "pitch_class") if candidate else None,
            )
        if source_key == "interval":
            return self.factory.interval_identification(
                *common,
                self._optional_int(metadata, "semitones") if candidate else None,
            )
        if source_key == "scale":
            scale_name = str(metadata.get("scale", ""))
            if scale_name not in SCALES:
                scale_name = self.factory.rng.choice(list(SCALES))
            direction = str(metadata.get("direction", ""))
            if direction not in ("root_to_degree", "degree_to_root"):
                direction = "degree_to_root" if subtype.startswith("音级") else "root_to_degree"
            return self.factory.scale_training(
                *common,
                scale_name,
                direction,
                accidental_mode,
                self._optional_int(metadata, "root_pitch_class") if candidate else None,
                self._optional_int(metadata, "degree_offset") if candidate else None,
                str(self.config.get("scale_hint", "none")),
            )
        if source_key == "chord":
            quality_name = str(metadata.get("quality", ""))
            if quality_name not in CHORD_QUALITIES:
                quality_name = self.factory.rng.choice(list(CHORD_QUALITIES))
            root_pitch_class = self._optional_int(metadata, "root_pitch_class")
            if root_pitch_class is None:
                root_pitch_class = self.factory.rng.randrange(12)
            direction = str(metadata.get("direction", ""))
            if direction not in ("identify", "locate"):
                direction = "identify" if "识别" in subtype else "locate"
            return self.factory.chord_training(
                *common,
                root_pitch_class,
                quality_name,
                direction,
                "none",
                accidental_mode,
                self._optional_int(metadata, "role_offset") if candidate else None,
            )
        if source_key == "arpeggio":
            quality_name = str(metadata.get("quality", ""))
            if quality_name not in CHORD_QUALITIES:
                quality_name = self.factory.rng.choice(list(CHORD_QUALITIES))
            root_pitch_class = self._optional_int(metadata, "root_pitch_class")
            if root_pitch_class is None:
                root_pitch_class = self.factory.rng.randrange(12)
            direction = str(metadata.get("direction", ""))
            if direction not in ("ascending", "descending", "round_trip"):
                direction = "descending" if "下行" in subtype else "round_trip" if "往返" in subtype else "ascending"
            path_style = str(metadata.get("path_style", "sweep" if "扫拨" in subtype else "caged"))
            if path_style not in ("caged", "sweep"):
                path_style = "caged"
            return self.factory.arpeggio_path(
                *common,
                root_pitch_class,
                quality_name,
                direction,
                accidental_mode,
                path_style,
            )
        raise ValueError("unsupported adaptive source")

    def _tag_adaptive_question(
        self,
        question: Question,
        candidate: dict[str, object] | None,
    ) -> Question:
        if candidate:
            focus_key = str(candidate.get("key", ""))
            reason = str(candidate.get("reason", "薄弱目标"))
            self.last_adaptive_key = focus_key
            self.adaptive_context = f"ADAPTIVE FOCUS  //  {question.mode} · {question.subtype} · {reason}"
            strategy = "targeted"
        else:
            focus_key = ""
            self.adaptive_context = f"ADAPTIVE EXPLORE  //  {question.mode} · {question.subtype} · 保留新内容覆盖"
            strategy = "exploration"
        return replace(
            question,
            metadata={
                **question.metadata,
                "adaptive_source_mode": question.mode,
                "adaptive_source_subtype": question.subtype,
                "adaptive_focus_key": focus_key,
                "adaptive_strategy": strategy,
            },
        )

    def _generate_adaptive_question(self) -> Question:
        source_keys = self._adaptive_source_keys()
        if not source_keys:
            raise ValueError("没有可用于自适应复习的训练栏目")
        mode_to_key = {
            details[0]: key
            for key, details in MODE_DETAILS.items()
            if key != "adaptive"
        }
        candidates = [
            item
            for item in self.adaptive_candidates
            if mode_to_key.get(str(item.get("source_mode"))) in source_keys
        ]
        if self.last_adaptive_key and len(candidates) > 1:
            alternatives = [item for item in candidates if item.get("key") != self.last_adaptive_key]
            if alternatives:
                candidates = alternatives
        if candidates and self.factory.rng.random() < 0.88:
            candidate = self.factory.rng.choices(
                candidates,
                weights=[float(item.get("weight", 1.0)) for item in candidates],
                k=1,
            )[0]
            source_key = mode_to_key.get(str(candidate.get("source_mode")))
            if source_key:
                try:
                    question = self._generate_adaptive_for_source(source_key, candidate)
                    return self._tag_adaptive_question(question, candidate)
                except ValueError:
                    # A historical target may be outside the newly selected
                    # strings/frets. Fall through to a fresh compatible item.
                    pass

        shuffled = list(source_keys)
        self.factory.rng.shuffle(shuffled)
        errors: list[str] = []
        for source_key in shuffled:
            for _attempt in range(8):
                try:
                    question = self._generate_adaptive_for_source(source_key)
                    return self._tag_adaptive_question(question, None)
                except ValueError as error:
                    errors.append(str(error))
        raise ValueError(errors[0] if errors else "当前设置无法生成自适应题目")

    def _change_chord_quality(self, quality_name: str) -> None:
        previous = str(self.config["chord_quality"])
        self.config["chord_quality"] = quality_name
        if self.ended:
            return
        try:
            if self.config["mode"] == "arpeggio":
                self.factory.arpeggio_path(
                    list(self.config["strings"]),
                    int(self.config["fret_start"]),
                    int(self.config["fret_end"]),
                    int(self.config["arpeggio_root"]),
                    quality_name,
                    str(self.config["arpeggio_direction"]),
                    str(self.config["accidental_mode"]),
                    str(self.config.get("arpeggio_style", "caged")),
                )
            else:
                self.factory.chord_training(
                    list(self.config["strings"]),
                    int(self.config["fret_start"]),
                    int(self.config["fret_end"]),
                    int(self.config["chord_root"]),
                    quality_name,
                    str(self.config["chord_direction"]),
                    str(self.config["chord_hint"]),
                    str(self.config["accidental_mode"]),
                )
        except ValueError as error:
            self.config["chord_quality"] = previous
            if self.chord_quality_var is not None:
                self.chord_quality_var.set(previous)
            messagebox.showerror("当前类型不可用", str(error), parent=self.app.root)
            return
        if self.locked:
            return
        self._next_question()

    def _question_context_text(self) -> str:
        if self.question is None:
            return ""
        parts: list[str] = []
        metadata = self.question.metadata
        if self.question.mode in ("找位置", "认音") and metadata.get("representation") == "degree":
            accidental_mode = str(metadata.get("accidental_mode", "flat"))
            style = "flat" if accidental_mode == "flat" else "sharp"
            tonic = self._optional_int(metadata, "tonic") or 0
            parts.append(f"当前主音：1 = {note_name(tonic, style)}")
        if self.config["mode"] == "adaptive" and self.adaptive_context:
            parts.append(self.adaptive_context)
        return "  //  ".join(parts)

    def _next_question(self) -> None:
        if self.ended or self._goal_reached():
            self.finish()
            return
        try:
            self.question = self._generate_question()
        except ValueError as error:
            messagebox.showerror("无法生成题目", str(error), parent=self.app.root)
            self.ended = True
            self.app.show_setup(str(self.config["mode"]))
            return
        self.current_wrong = []
        self.locked = False
        self.question_started = time.monotonic()
        self.path_index = 1 if self.question.task == "path" else 0
        self.path_split_ms = []
        self.path_last_step = self.question_started
        assert self.prompt_label is not None and self.context_label is not None and self.status_label is not None
        assert self.fretboard is not None and self.choice_frame is not None
        self.prompt_label.configure(text=self.question.prompt)
        context_text = self._question_context_text()
        self.context_label.configure(text=context_text)
        if context_text:
            self.context_label.pack(before=self.status_label, pady=(4, 0))
        else:
            self.context_label.pack_forget()
        self.status_label.configure(text="READY  //  看清题目后作答，计时已开始", fg=COLORS["muted"])
        for child in self.choice_frame.winfo_children():
            child.destroy()
        if self.question.task == "path":
            click_handler = self._answer_path
        elif self.question.task == "position":
            click_handler = self._answer_position
        else:
            click_handler = None
        guided_sweep = self.question.metadata.get("path_style") == "sweep"
        next_path_string = _guided_path_string(self.question, self.path_index)
        self.fretboard.show_question(
            int(self.config["fret_start"]),
            int(self.config["fret_end"]),
            self.question.markers,
            next_path_string,
            click_handler,
        )
        if self.question.task == "choice":
            columns = min(7, len(self.question.options))
            compact = self.app.settings["choice_layout"] == "compact"
            button_host = tk.Frame(self.choice_frame, bg=COLORS["bg"])
            button_host.pack(fill="none" if compact else "x", anchor="center")
            if not compact:
                for column in range(columns):
                    button_host.grid_columnconfigure(column, weight=1)
            for index, option in enumerate(self.question.options):
                compact_width = 12 if self.question.mode == "和弦内音" else 9
                button = styled_button(
                    button_host,
                    option.label,
                    lambda key=option.key, label=option.label: self._answer_choice(key, label),
                    width=compact_width if compact else None,
                    compact=True,
                )
                button.grid(row=index // columns, column=index % columns, padx=4, pady=4, sticky="" if compact else "ew")
        elif self.question.task == "path":
            target_string = self.question.path_positions[self.path_index].display_string
            guidance = (
                f"NEXT STRING  {target_string} 弦  ·  "
                if guided_sweep
                else ""
            )
            tk.Label(
                self.choice_frame,
                text=(
                    f"PATH  01 / {len(self.question.path_positions):02d}  ·  "
                    f"{guidance}起点已给出，请点击第 2 音"
                ),
                bg=COLORS["bg"],
                fg=COLORS["blue"],
                font=(MONO, 9, "bold"),
            ).pack()
        else:
            tk.Label(
                self.choice_frame,
                text="点击指板作答 · 也可用方向键选择位置并按 Enter · 非高亮琴弦会计为错误",
                bg=COLORS["bg"],
                fg=COLORS["muted"],
                font=(FONT, 9),
            ).pack()
        self._update_progress()
        if self.question.mode == "认音程" and self.app.settings["audio_enabled"] and self.page is not None:
            self.page.after(140, self.play_question_audio)

    def _answer_position(self, position: Position) -> None:
        if self.locked or self.question is None:
            return
        self.app.audio.play([midi_at(position)], 190)
        self._submit(position in self.question.correct_positions, position.label())

    def _answer_path(self, position: Position) -> None:
        if self.locked or self.question is None or self.question.task != "path":
            return
        self.app.audio.play([midi_at(position)], 190)
        path = self.question.path_positions
        if self.path_index >= len(path):
            return
        if position != path[self.path_index]:
            self._submit(False, position.label())
            assert self.status_label is not None
            string_hint = (
                f"，目标在 {path[self.path_index].display_string} 弦"
                if self.question.metadata.get("path_style") == "sweep"
                else ""
            )
            self.status_label.configure(
                text=f"RETRY  //  路径未前进，当前应完成第 {self.path_index + 1} 音{string_hint}",
                fg=COLORS["bad"],
            )
            return

        now = time.monotonic()
        self.path_split_ms.append(int((now - self.path_last_step) * 1000))
        self.path_last_step = now
        self.path_index += 1
        if self.path_index >= len(path):
            assert self.fretboard is not None and self.choice_frame is not None
            final_markers = tuple(
                Marker(item, str(index + 1), "primary" if index == 0 else "secondary")
                for index, item in enumerate(path)
            )
            self.fretboard.show_question(
                int(self.config["fret_start"]),
                int(self.config["fret_end"]),
                final_markers,
                None,
                None,
            )
            for child in self.choice_frame.winfo_children():
                child.destroy()
            tk.Label(
                self.choice_frame,
                text=f"PATH COMPLETE  //  {len(path):02d} STEPS",
                bg=COLORS["bg"],
                fg=COLORS["good"],
                font=(MONO, 9, "bold"),
            ).pack()
            self._submit(True, self.question.answer_label)
            return

        assert self.fretboard is not None and self.choice_frame is not None and self.status_label is not None
        completed_markers = tuple(
            Marker(item, str(index + 1), "primary" if index == 0 else "secondary")
            for index, item in enumerate(path[: self.path_index])
        )
        self.fretboard.show_question(
            int(self.config["fret_start"]),
            int(self.config["fret_end"]),
            completed_markers,
            _guided_path_string(self.question, self.path_index),
            self._answer_path,
        )
        for child in self.choice_frame.winfo_children():
            child.destroy()
        guidance = (
            f"NEXT STRING  {path[self.path_index].display_string} 弦  ·  "
            if self.question.metadata.get("path_style") == "sweep"
            else ""
        )
        tk.Label(
            self.choice_frame,
            text=(
                f"PATH  {self.path_index:02d} / {len(path):02d}  ·  "
                f"{guidance}继续点击第 {self.path_index + 1} 音"
            ),
            bg=COLORS["bg"],
            fg=COLORS["blue"],
            font=(MONO, 9, "bold"),
        ).pack()
        self.status_label.configure(
            text=f"STEP OK  //  已完成 {self.path_index:02d} / {len(path):02d}",
            fg=COLORS["good"],
        )

    def _answer_choice(self, key: str, label: str) -> None:
        if self.locked or self.question is None:
            return
        if self.question.mode in ("认音", "和弦内音"):
            self.play_question_audio()
        self._submit(key == self.question.correct_choice_key, label)

    def play_question_audio(self) -> None:
        if self.question is None:
            return
        if self.question.task == "path":
            self.app.audio.play([midi_at(position) for position in self.question.path_positions], 360)
            return
        audible_markers = [marker for marker in self.question.markers if marker.role != "hint"]
        self.app.audio.play([midi_at(marker.position) for marker in audible_markers])

    def _submit(self, correct: bool, selected_label: str) -> None:
        assert self.question is not None and self.status_label is not None
        elapsed_ms = int((time.monotonic() - self.question_started) * 1000)
        if not correct:
            self.current_wrong.append(selected_label)
            self.wrong_total += 1
            self.status_label.configure(text=f"RETRY  //  已记录错误选择：{selected_label}", fg=COLORS["bad"])
            return

        self.locked = True
        self.completed += 1
        self.response_values.append(elapsed_ms)
        if not self.current_wrong:
            self.first_try_correct += 1
        attempt_metadata = dict(self.question.metadata)
        if self.question.task == "path":
            attempt_metadata["path_split_ms"] = list(self.path_split_ms)
            attempt_metadata["path_completed"] = [
                position.label() for position in self.question.path_positions
            ]
        is_adaptive = self.config["mode"] == "adaptive"
        attempt_mode = MODE_DETAILS["adaptive"][0] if is_adaptive else self.question.mode
        attempt_subtype = (
            f"{self.question.mode} · {self.question.subtype}"
            if is_adaptive
            else self.question.subtype
        )
        attempt = {
            "session_id": self.session_id,
            "mode": attempt_mode,
            "subtype": attempt_subtype,
            "prompt": self.question.prompt,
            "answer_label": self.question.answer_label,
            "target_label": self.question.target_label,
            "response_ms": elapsed_ms,
            "first_try_correct": not self.current_wrong,
            "wrong_count": len(self.current_wrong),
            "wrong_answers": list(self.current_wrong),
            "metadata": attempt_metadata,
        }
        self.app.store.add_attempt(self.app.active_user, attempt)
        if is_adaptive:
            adaptive_scope = self.config.get("adaptive_scope")
            self.adaptive_candidates = self.app.store.adaptive_review_candidates(
                self.app.active_user,
                str(adaptive_scope) if adaptive_scope else None,
            )
        self.status_label.configure(text=f"PASS  //  {elapsed_ms / 1000:.2f} 秒", fg=COLORS["good"])
        self._update_progress()
        if self.page is not None and self.page.winfo_exists():
            self.page.after(650, self._next_question)

    def _goal_reached(self) -> bool:
        if self.config["goal_type"] == "questions":
            return self.completed >= int(float(self.config["goal_value"]))
        elapsed_minutes = (time.monotonic() - self.session_started) / 60
        return self.completed > 0 and elapsed_minutes >= float(self.config["goal_value"])

    def _update_progress(self) -> None:
        if self.progress_label is None:
            return
        if self.config["goal_type"] == "questions":
            target = int(float(self.config["goal_value"]))
            text = f"PROGRESS  {self.completed:02d}/{target:02d}  ·  ERR {self.wrong_total:02d}"
        else:
            elapsed = int(time.monotonic() - self.session_started)
            target_seconds = int(float(self.config["goal_value"]) * 60)
            text = f"TIME {elapsed // 60:02d}:{elapsed % 60:02d}/{target_seconds // 60:02d}:{target_seconds % 60:02d}  ·  DONE {self.completed:02d}"
        self.progress_label.configure(text=text)

    def _tick(self) -> None:
        if self.ended or self.page is None or not self.page.winfo_exists():
            return
        self._update_progress()
        self.page.after(250, self._tick)

    def request_finish(self) -> None:
        if messagebox.askyesno("提前结束", "结束当前训练吗？已完成的题目会保留。", parent=self.app.root):
            self.finish()

    def finish(self) -> None:
        if self.ended:
            return
        self.ended = True
        result: dict[str, float | int] = {
            "completed": self.completed,
            "first_try_rate": (self.first_try_correct / self.completed * 100) if self.completed else 0.0,
            "average_ms": (sum(self.response_values) / len(self.response_values)) if self.response_values else 0.0,
            "wrong_total": self.wrong_total,
        }
        self.app.show_session_result(result, str(self.config["mode"]))


def run() -> None:
    _enable_high_dpi()
    root = tk.Tk()
    app = TrainerApplication(root)
    app.start()
    root.mainloop()
