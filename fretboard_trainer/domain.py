"""Music-domain rules and deterministic question generation.

The GUI deliberately depends on this module, while this module has no GUI
dependency.  That keeps fretboard math testable without opening a window.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Iterable, Sequence


# Internal string indices go from the lowest-pitched string to the highest.
OPEN_MIDI = (40, 45, 50, 55, 59, 64)
OPEN_PITCH_CLASSES = tuple(note % 12 for note in OPEN_MIDI)
STRING_NUMBERS = (6, 5, 4, 3, 2, 1)
OPEN_STRING_NAMES = ("E", "A", "D", "G", "B", "E")

NOTE_NAMES_SHARP = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
NOTE_NAMES_FLAT = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")
NATURAL_PITCH_CLASSES = (0, 2, 4, 5, 7, 9, 11)
MAJOR_SCALE = (0, 2, 4, 5, 7, 9, 11)
NOTE_LETTERS = ("C", "D", "E", "F", "G", "A", "B")
NATURAL_LETTER_PITCH = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
PITCH_DIFFERENCE_ACCIDENTAL = {0: "", 1: "#", 2: "##", 10: "bb", 11: "b"}

DEGREES_SHARP = ("1", "#1", "2", "#2", "3", "4", "#4", "5", "#5", "6", "#6", "7")
DEGREES_FLAT = ("1", "b2", "2", "b3", "3", "4", "b5", "5", "b6", "6", "b7", "7")

INTERVAL_NAMES = (
    "纯一度",
    "小二度",
    "大二度",
    "小三度",
    "大三度",
    "纯四度",
    "增四度/减五度",
    "纯五度",
    "小六度",
    "大六度",
    "小七度",
    "大七度",
    "纯八度",
)

SCALES: dict[str, tuple[int, ...]] = {
    "自然大调": (0, 2, 4, 5, 7, 9, 11),
    "自然小调": (0, 2, 3, 5, 7, 8, 10),
    "和声小调": (0, 2, 3, 5, 7, 8, 11),
    "旋律小调（上行）": (0, 2, 3, 5, 7, 9, 11),
    "大调五声音阶": (0, 2, 4, 7, 9),
    "小调五声音阶": (0, 3, 5, 7, 10),
    "Ionian（伊奥尼亚）": (0, 2, 4, 5, 7, 9, 11),
    "Dorian（多利亚）": (0, 2, 3, 5, 7, 9, 10),
    "Phrygian（弗里几亚）": (0, 1, 3, 5, 7, 8, 10),
    "Lydian（利底亚）": (0, 2, 4, 6, 7, 9, 11),
    "Mixolydian（混合利底亚）": (0, 2, 4, 5, 7, 9, 10),
    "Aeolian（爱奥尼亚）": (0, 2, 3, 5, 7, 8, 10),
    "Locrian（洛克里亚）": (0, 1, 3, 5, 6, 8, 10),
}

# A localized pair is deliberately narrower than a complete six-string box.
# It keeps two-point questions playable without claiming to describe an entire
# position fingering.
LOCAL_MAX_FRET_SPAN = 5
LOCAL_MAX_STRING_SPAN = 2


@dataclass(frozen=True, order=True)
class Position:
    """A position on a standard six-string guitar."""

    string: int  # 0 = sixth/low E, 5 = first/high E
    fret: int

    def __post_init__(self) -> None:
        if not 0 <= self.string < 6:
            raise ValueError("string must be between 0 and 5")
        if self.fret < 0:
            raise ValueError("fret must not be negative")

    @property
    def display_string(self) -> int:
        return STRING_NUMBERS[self.string]

    def label(self) -> str:
        return f"{self.display_string}弦{self.fret}品"


@dataclass(frozen=True)
class ChordVoicing:
    """A curated, commonly used voicing in standard tuning."""

    symbol: str
    name: str
    root_pitch_class: int
    intervals: tuple[int, ...]
    positions: tuple[Position, ...]


@dataclass(frozen=True)
class ChordQuality:
    name: str
    symbol_suffix: str
    intervals: tuple[int, ...]


def _positions(*items: tuple[int, int]) -> tuple[Position, ...]:
    return tuple(Position(string, fret) for string, fret in items)


# Internal strings are 0=low E ... 5=high E. Muted strings are simply absent.
CHORD_VOICINGS: dict[str, ChordVoicing] = {
    "C 大三和弦 · x32010": ChordVoicing("C", "C 大三和弦", 0, (0, 4, 7), _positions((1, 3), (2, 2), (3, 0), (4, 1), (5, 0))),
    "A 大三和弦 · x02220": ChordVoicing("A", "A 大三和弦", 9, (0, 4, 7), _positions((1, 0), (2, 2), (3, 2), (4, 2), (5, 0))),
    "G 大三和弦 · 320003": ChordVoicing("G", "G 大三和弦", 7, (0, 4, 7), _positions((0, 3), (1, 2), (2, 0), (3, 0), (4, 0), (5, 3))),
    "E 大三和弦 · 022100": ChordVoicing("E", "E 大三和弦", 4, (0, 4, 7), _positions((0, 0), (1, 2), (2, 2), (3, 1), (4, 0), (5, 0))),
    "D 大三和弦 · xx0232": ChordVoicing("D", "D 大三和弦", 2, (0, 4, 7), _positions((2, 0), (3, 2), (4, 3), (5, 2))),
    "F 大三和弦 · 133211": ChordVoicing("F", "F 大三和弦", 5, (0, 4, 7), _positions((0, 1), (1, 3), (2, 3), (3, 2), (4, 1), (5, 1))),
    "C#/Db 大三和弦 · x46664": ChordVoicing("C#/Db", "C#/Db 大三和弦", 1, (0, 4, 7), _positions((1, 4), (2, 6), (3, 6), (4, 6), (5, 4))),
    "D#/Eb 大三和弦 · x68886": ChordVoicing("D#/Eb", "D#/Eb 大三和弦", 3, (0, 4, 7), _positions((1, 6), (2, 8), (3, 8), (4, 8), (5, 6))),
    "F#/Gb 大三和弦 · 244322": ChordVoicing("F#/Gb", "F#/Gb 大三和弦", 6, (0, 4, 7), _positions((0, 2), (1, 4), (2, 4), (3, 3), (4, 2), (5, 2))),
    "G#/Ab 大三和弦 · 466544": ChordVoicing("G#/Ab", "G#/Ab 大三和弦", 8, (0, 4, 7), _positions((0, 4), (1, 6), (2, 6), (3, 5), (4, 4), (5, 4))),
    "A#/Bb 大三和弦 · x13331": ChordVoicing("A#/Bb", "A#/Bb 大三和弦", 10, (0, 4, 7), _positions((1, 1), (2, 3), (3, 3), (4, 3), (5, 1))),
    "B 大三和弦 · x24442": ChordVoicing("B", "B 大三和弦", 11, (0, 4, 7), _positions((1, 2), (2, 4), (3, 4), (4, 4), (5, 2))),
    "Am 小三和弦 · x02210": ChordVoicing("Am", "A 小三和弦", 9, (0, 3, 7), _positions((1, 0), (2, 2), (3, 2), (4, 1), (5, 0))),
    "Em 小三和弦 · 022000": ChordVoicing("Em", "E 小三和弦", 4, (0, 3, 7), _positions((0, 0), (1, 2), (2, 2), (3, 0), (4, 0), (5, 0))),
    "Dm 小三和弦 · xx0231": ChordVoicing("Dm", "D 小三和弦", 2, (0, 3, 7), _positions((2, 0), (3, 2), (4, 3), (5, 1))),
    "A7 属七和弦 · x02020": ChordVoicing("A7", "A 属七和弦", 9, (0, 4, 7, 10), _positions((1, 0), (2, 2), (3, 0), (4, 2), (5, 0))),
    "E7 属七和弦 · 020100": ChordVoicing("E7", "E 属七和弦", 4, (0, 4, 7, 10), _positions((0, 0), (1, 2), (2, 0), (3, 1), (4, 0), (5, 0))),
    "D7 属七和弦 · xx0212": ChordVoicing("D7", "D 属七和弦", 2, (0, 4, 7, 10), _positions((2, 0), (3, 2), (4, 1), (5, 2))),
    "Cmaj7 大七和弦 · x32000": ChordVoicing("Cmaj7", "C 大七和弦", 0, (0, 4, 7, 11), _positions((1, 3), (2, 2), (3, 0), (4, 0), (5, 0))),
    "Fmaj7 大七和弦 · x33210": ChordVoicing("Fmaj7", "F 大七和弦", 5, (0, 4, 7, 11), _positions((1, 3), (2, 3), (3, 2), (4, 1), (5, 0))),
    "Am7 小七和弦 · x02010": ChordVoicing("Am7", "A 小七和弦", 9, (0, 3, 7, 10), _positions((1, 0), (2, 2), (3, 0), (4, 1), (5, 0))),
    "Em7 小七和弦 · 020000": ChordVoicing("Em7", "E 小七和弦", 4, (0, 3, 7, 10), _positions((0, 0), (1, 2), (2, 0), (3, 0), (4, 0), (5, 0))),
    "Dm7 小七和弦 · xx0211": ChordVoicing("Dm7", "D 小七和弦", 2, (0, 3, 7, 10), _positions((2, 0), (3, 2), (4, 1), (5, 1))),
}

CHORD_QUALITIES: dict[str, ChordQuality] = {
    "大三和弦": ChordQuality("大三和弦", "", (0, 4, 7)),
    "小三和弦": ChordQuality("小三和弦", "m", (0, 3, 7)),
    "增三和弦": ChordQuality("增三和弦", "aug", (0, 4, 8)),
    "减三和弦": ChordQuality("减三和弦", "dim", (0, 3, 6)),
    "大七和弦": ChordQuality("大七和弦", "maj7", (0, 4, 7, 11)),
    "属七和弦": ChordQuality("属七和弦", "7", (0, 4, 7, 10)),
    "小七和弦": ChordQuality("小七和弦", "m7", (0, 3, 7, 10)),
    "小大七和弦": ChordQuality("小大七和弦", "mMaj7", (0, 3, 7, 11)),
    "半减七和弦": ChordQuality("半减七和弦", "m7b5", (0, 3, 6, 10)),
    "减七和弦": ChordQuality("减七和弦", "dim7", (0, 3, 6, 9)),
}

CAGED_MAJOR_TEMPLATES: dict[str, tuple[int, tuple[Position, ...]]] = {
    "C shape": (0, CHORD_VOICINGS["C 大三和弦 · x32010"].positions),
    "A shape": (9, CHORD_VOICINGS["A 大三和弦 · x02220"].positions),
    "G shape": (7, CHORD_VOICINGS["G 大三和弦 · 320003"].positions),
    "E shape": (4, CHORD_VOICINGS["E 大三和弦 · 022100"].positions),
    "D shape": (2, CHORD_VOICINGS["D 大三和弦 · xx0232"].positions),
}

QUALITY_REFERENCE_TEMPLATES: dict[str, tuple[tuple[str, int, tuple[Position, ...]], ...]] = {
    "小三和弦": (
        ("A minor shape", 9, CHORD_VOICINGS["Am 小三和弦 · x02210"].positions),
        ("E minor shape", 4, CHORD_VOICINGS["Em 小三和弦 · 022000"].positions),
        ("D minor shape", 2, CHORD_VOICINGS["Dm 小三和弦 · xx0231"].positions),
    ),
    "增三和弦": (("C augmented shape", 0, _positions((1, 3), (2, 2), (3, 1), (4, 1))),),
    "减三和弦": (("B diminished shape", 11, _positions((1, 2), (2, 3), (3, 4), (4, 3))),),
    "大七和弦": (
        ("C maj7 shape", 0, CHORD_VOICINGS["Cmaj7 大七和弦 · x32000"].positions),
        ("F maj7 shape", 5, CHORD_VOICINGS["Fmaj7 大七和弦 · x33210"].positions),
    ),
    "属七和弦": (
        ("A7 shape", 9, CHORD_VOICINGS["A7 属七和弦 · x02020"].positions),
        ("E7 shape", 4, CHORD_VOICINGS["E7 属七和弦 · 020100"].positions),
        ("D7 shape", 2, CHORD_VOICINGS["D7 属七和弦 · xx0212"].positions),
    ),
    "小七和弦": (
        ("Am7 shape", 9, CHORD_VOICINGS["Am7 小七和弦 · x02010"].positions),
        ("Em7 shape", 4, CHORD_VOICINGS["Em7 小七和弦 · 020000"].positions),
        ("Dm7 shape", 2, CHORD_VOICINGS["Dm7 小七和弦 · xx0211"].positions),
    ),
    "小大七和弦": (("AmMaj7 shape", 9, _positions((1, 0), (2, 2), (3, 1), (4, 1), (5, 0))),),
    "半减七和弦": (("Bm7b5 shape", 11, _positions((1, 2), (2, 3), (3, 2), (4, 3))),),
    "减七和弦": (("Bdim7 shape", 11, _positions((1, 2), (2, 3), (3, 1), (4, 3))),),
}


def caged_major_shapes(
    root_pitch_class: int,
    fret_start: int,
    fret_end: int,
) -> list[tuple[str, tuple[Position, ...]]]:
    """Return complete transposed CAGED major shapes inside a fret range."""
    results: list[tuple[str, tuple[Position, ...]]] = []
    for shape_name, (template_root, template_positions) in CAGED_MAJOR_TEMPLATES.items():
        base_shift = (root_pitch_class - template_root) % 12
        for octave in (0, 12):
            shift = base_shift + octave
            positions = tuple(Position(position.string, position.fret + shift) for position in template_positions)
            if all(fret_start <= position.fret <= fret_end for position in positions):
                results.append((f"{shape_name} +{shift}", positions))
    return results


def chord_reference_shapes(
    root_pitch_class: int,
    quality_name: str,
    fret_start: int,
    fret_end: int,
) -> list[tuple[str, tuple[Position, ...]]]:
    """Return complete, validated reference shapes for a chord identity."""
    if quality_name == "大三和弦":
        return caged_major_shapes(root_pitch_class, fret_start, fret_end)
    results: list[tuple[str, tuple[Position, ...]]] = []
    for shape_name, template_root, template_positions in QUALITY_REFERENCE_TEMPLATES.get(quality_name, ()):
        base_shift = (root_pitch_class - template_root) % 12
        for octave in (0, 12):
            shift = base_shift + octave
            positions = tuple(Position(position.string, position.fret + shift) for position in template_positions)
            if all(fret_start <= position.fret <= fret_end for position in positions):
                results.append((f"{shape_name} +{shift}", positions))
    return results

TONIC_LABELS: dict[str, int] = {
    "C": 0,
    "C#/Db": 1,
    "D": 2,
    "D#/Eb": 3,
    "E": 4,
    "F": 5,
    "F#/Gb": 6,
    "G": 7,
    "G#/Ab": 8,
    "A": 9,
    "A#/Bb": 10,
    "B": 11,
}


@dataclass(frozen=True)
class Marker:
    position: Position
    label: str
    role: str = "primary"


@dataclass(frozen=True)
class Choice:
    key: str
    label: str


@dataclass(frozen=True)
class Question:
    mode: str
    subtype: str
    task: str  # "position", "choice", or sequential "path"
    prompt: str
    answer_label: str
    correct_positions: tuple[Position, ...] = ()
    path_positions: tuple[Position, ...] = ()
    correct_choice_key: str | None = None
    options: tuple[Choice, ...] = ()
    markers: tuple[Marker, ...] = ()
    highlighted_string: int | None = None
    target_label: str = ""
    metadata: dict[str, object] = field(default_factory=dict)


def midi_at(position: Position) -> int:
    return OPEN_MIDI[position.string] + position.fret


def pitch_class_at(position: Position) -> int:
    return midi_at(position) % 12


def note_name(pitch_class: int, style: str = "sharp") -> str:
    names = NOTE_NAMES_FLAT if style == "flat" else NOTE_NAMES_SHARP
    return names[pitch_class % 12]


def chord_tone_names(
    root_pitch_class: int,
    quality_name: str,
    style: str = "sharp",
) -> tuple[str, ...]:
    """Spell chord tones as stacked thirds instead of unrelated enharmonics.

    ``style`` chooses the root spelling (for example C# versus Db). The third,
    fifth and seventh then use the required letter names, so D major is
    D-F#-A even when the surrounding fretboard prefers flat note labels.
    """
    if quality_name not in CHORD_QUALITIES:
        raise ValueError("unknown chord quality")
    quality = CHORD_QUALITIES[quality_name]
    root_name = note_name(root_pitch_class, style)
    return spell_stacked_thirds(root_name, root_pitch_class, quality.intervals)


def spell_stacked_thirds(
    root_name: str,
    root_pitch_class: int,
    intervals: Sequence[int],
) -> tuple[str, ...]:
    """Spell a three- or four-note tertian chord from an explicit root name."""
    if len(intervals) not in (3, 4) or intervals[0] != 0:
        raise ValueError("stacked-thirds spelling requires a root-position triad or seventh chord")
    if not root_name or root_name[0] not in NOTE_LETTERS:
        raise ValueError("invalid chord root spelling")
    root_letter_index = NOTE_LETTERS.index(root_name[0])
    letter_steps = (0, 2, 4) if len(intervals) == 3 else (0, 2, 4, 6)
    tones: list[str] = []
    for letter_step, interval in zip(letter_steps, intervals):
        letter = NOTE_LETTERS[(root_letter_index + letter_step) % len(NOTE_LETTERS)]
        pitch_class = (root_pitch_class + interval) % 12
        difference = (pitch_class - NATURAL_LETTER_PITCH[letter]) % 12
        accidental = PITCH_DIFFERENCE_ACCIDENTAL.get(difference)
        if accidental is None:
            raise ValueError("chord tone requires an unsupported accidental")
        tones.append(letter + accidental)
    return tuple(tones)


def degree_name(offset: int, style: str = "flat") -> str:
    names = DEGREES_SHARP if style == "sharp" else DEGREES_FLAT
    return names[offset % 12]


def chord_role_name(offset: int) -> str:
    labels = {
        0: "根音",
        3: "小三音",
        4: "大三音",
        6: "减五音",
        7: "纯五音",
        8: "增五音",
        9: "减七音",
        10: "小七音",
        11: "大七音",
    }
    return labels.get(offset % 12, degree_name(offset, "flat"))


def all_positions(strings: Iterable[int], fret_start: int, fret_end: int) -> list[Position]:
    if fret_start < 0 or fret_end < fret_start:
        raise ValueError("invalid fret range")
    checked_strings = tuple(strings)
    if not checked_strings:
        raise ValueError("at least one string is required")
    return [
        Position(string, fret)
        for string in checked_strings
        for fret in range(fret_start, fret_end + 1)
    ]


def _style_for_labels(accidental_mode: str) -> str:
    return "flat" if accidental_mode == "flat" else "sharp"


def _allowed_offsets(accidental_mode: str) -> tuple[int, ...]:
    return MAJOR_SCALE if accidental_mode == "natural" else tuple(range(12))


class QuestionFactory:
    """Generate valid questions for fretboard and path-training modes."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()

    def note_selection(
        self,
        strings: Sequence[int],
        fret_start: int,
        fret_end: int,
        accidental_mode: str,
        representation: str,
        tonic: int = 0,
        target_pitch_class: int | None = None,
        target_string: int | None = None,
    ) -> Question:
        positions = all_positions(strings, fret_start, fret_end)
        style = _style_for_labels(accidental_mode)
        if representation == "degree":
            allowed = _allowed_offsets(accidental_mode)
            candidates = [p for p in positions if (pitch_class_at(p) - tonic) % 12 in allowed]
        else:
            allowed_pcs = NATURAL_PITCH_CLASSES if accidental_mode == "natural" else tuple(range(12))
            candidates = [p for p in positions if pitch_class_at(p) in allowed_pcs]
        if target_pitch_class is not None:
            candidates = [p for p in candidates if pitch_class_at(p) == target_pitch_class % 12]
        if target_string is not None:
            candidates = [p for p in candidates if p.string == target_string]
        if not candidates:
            raise ValueError("当前设置中没有可出的题，请扩大品位范围")

        seed = self.rng.choice(candidates)
        pitch_class = pitch_class_at(seed)
        target_string = seed.string
        correct = tuple(
            p
            for p in positions
            if p.string == target_string and pitch_class_at(p) == pitch_class
        )
        if representation == "degree":
            target = degree_name((pitch_class - tonic) % 12, style)
            subtype = "唱名"
        else:
            target = note_name(pitch_class, style)
            subtype = "音名"
        prompt = f"请在 {seed.display_string} 弦上找到 {target}"
        return Question(
            mode="找位置",
            subtype=subtype,
            task="position",
            prompt=prompt,
            answer_label=target,
            correct_positions=correct,
            highlighted_string=target_string,
            target_label=target,
            metadata={
                "pitch_class": pitch_class,
                "target_string": seed.display_string,
                "representation": representation,
                "tonic": tonic,
                "accidental_mode": accidental_mode,
            },
        )

    def note_identification(
        self,
        strings: Sequence[int],
        fret_start: int,
        fret_end: int,
        accidental_mode: str,
        representation: str,
        tonic: int = 0,
        target_pitch_class: int | None = None,
    ) -> Question:
        positions = all_positions(strings, fret_start, fret_end)
        style = _style_for_labels(accidental_mode)
        offsets = _allowed_offsets(accidental_mode)
        if representation == "degree":
            candidates = [p for p in positions if (pitch_class_at(p) - tonic) % 12 in offsets]
            if target_pitch_class is not None:
                candidates = [p for p in candidates if pitch_class_at(p) == target_pitch_class % 12]
            seed = self._choice_or_error(candidates)
            answer_offset = (pitch_class_at(seed) - tonic) % 12
            options = tuple(Choice(f"offset:{n}", degree_name(n, style)) for n in offsets)
            answer_key = f"offset:{answer_offset}"
            answer_label = degree_name(answer_offset, style)
            subtype = "唱名"
            prompt = "这个位置是主音的几级？"
        else:
            allowed_pcs = NATURAL_PITCH_CLASSES if accidental_mode == "natural" else tuple(range(12))
            candidates = [p for p in positions if pitch_class_at(p) in allowed_pcs]
            if target_pitch_class is not None:
                candidates = [p for p in candidates if pitch_class_at(p) == target_pitch_class % 12]
            seed = self._choice_or_error(candidates)
            pc = pitch_class_at(seed)
            options = tuple(Choice(f"pc:{n}", note_name(n, style)) for n in allowed_pcs)
            answer_key = f"pc:{pc}"
            answer_label = note_name(pc, style)
            subtype = "音名"
            prompt = "这个位置是什么音？"
        return Question(
            mode="认音",
            subtype=subtype,
            task="choice",
            prompt=prompt,
            answer_label=answer_label,
            correct_choice_key=answer_key,
            options=options,
            markers=(Marker(seed, "?"),),
            target_label=answer_label,
            metadata={
                "position": seed.label(),
                "pitch_class": pitch_class_at(seed),
                "representation": representation,
                "tonic": tonic,
                "accidental_mode": accidental_mode,
            },
        )

    def interval_identification(
        self,
        strings: Sequence[int],
        fret_start: int,
        fret_end: int,
        target_semitones: int | None = None,
    ) -> Question:
        positions = all_positions(strings, fret_start, fret_end)
        pairs = [
            (a, b)
            for index, a in enumerate(positions)
            for b in positions[index + 1 :]
            if abs(midi_at(a) - midi_at(b)) <= 12
            and abs(a.fret - b.fret) <= LOCAL_MAX_FRET_SPAN
            and abs(a.string - b.string) <= LOCAL_MAX_STRING_SPAN
            and (target_semitones is None or abs(midi_at(a) - midi_at(b)) == target_semitones)
        ]
        if not pairs:
            raise ValueError("当前设置中找不到两个可用位置，请扩大范围")
        a, b = self.rng.choice(pairs)
        semitones = abs(midi_at(a) - midi_at(b))
        answer = INTERVAL_NAMES[semitones]
        options = tuple(Choice(f"semitones:{n}", label) for n, label in enumerate(INTERVAL_NAMES))
        return Question(
            mode="认音程",
            subtype="一度内",
            task="choice",
            prompt="A 与 B 两个音相距什么音程？（忽略方向）",
            answer_label=answer,
            correct_choice_key=f"semitones:{semitones}",
            options=options,
            markers=(Marker(a, "A"), Marker(b, "B", "secondary")),
            target_label=answer,
            metadata={"position_a": a.label(), "position_b": b.label(), "semitones": semitones},
        )

    def scale_training(
        self,
        strings: Sequence[int],
        fret_start: int,
        fret_end: int,
        scale_name: str,
        direction: str,
        accidental_mode: str = "flat",
        target_root_pitch_class: int | None = None,
        target_degree_offset: int | None = None,
        hint_mode: str = "none",
    ) -> Question:
        if scale_name not in SCALES:
            raise ValueError("unknown scale")
        positions = all_positions(strings, fret_start, fret_end)
        scale = SCALES[scale_name]
        style = _style_for_labels(accidental_mode)
        pairs: list[tuple[Position, Position, int]] = []
        for root in positions:
            if target_root_pitch_class is not None and pitch_class_at(root) != target_root_pitch_class % 12:
                continue
            for degree_position in positions:
                if root == degree_position:
                    continue
                if abs(root.string - degree_position.string) > LOCAL_MAX_STRING_SPAN:
                    continue
                if abs(root.fret - degree_position.fret) > LOCAL_MAX_FRET_SPAN:
                    continue
                offset = (pitch_class_at(degree_position) - pitch_class_at(root)) % 12
                if (
                    offset in scale
                    and offset != 0
                    and (target_degree_offset is None or offset == target_degree_offset % 12)
                ):
                    pairs.append((root, degree_position, offset))
        if not pairs:
            raise ValueError("当前弦/品范围内没有满足手型限制的音阶位置对")

        root, degree_position, offset = self.rng.choice(pairs)
        root_pc = pitch_class_at(root)
        degree_pc = pitch_class_at(degree_position)
        degree = degree_name(offset, style)

        def scale_shape_markers(target_string: int, known_marker: Marker) -> tuple[Marker, ...]:
            """Show a compact scale box without revealing the target-string answer."""
            if hint_mode != "shape":
                return (known_marker,)

            low_fret = min(root.fret, degree_position.fret)
            high_fret = max(root.fret, degree_position.fret)
            window_start = max(fret_start, low_fret - 1)
            window_end = min(fret_end, window_start + LOCAL_MAX_FRET_SPAN)
            if window_end < high_fret:
                window_end = high_fret
                window_start = max(fret_start, window_end - LOCAL_MAX_FRET_SPAN)

            hints = [
                Marker(position, "R" if pitch_class_at(position) == root_pc else "", "hint")
                for position in positions
                if window_start <= position.fret <= window_end
                and position.string != target_string
                and position != known_marker.position
                and (pitch_class_at(position) - root_pc) % 12 in scale
            ]
            return (known_marker, *hints)

        if direction == "degree_to_root":
            correct = tuple(
                p
                for p in positions
                if p.string == root.string
                and abs(p.fret - degree_position.fret) <= LOCAL_MAX_FRET_SPAN
                and pitch_class_at(p) == root_pc
            )
            return Question(
                mode="音阶定位",
                subtype="音级 → 根音",
                task="position",
                prompt=f"标记音是 {degree}，请在 {root.display_string} 弦找到根音",
                answer_label=note_name(root_pc, style),
                correct_positions=correct,
                markers=scale_shape_markers(root.string, Marker(degree_position, degree)),
                highlighted_string=root.string,
                target_label=f"{scale_name} 根音",
                metadata={
                    "scale": scale_name,
                    "degree": degree,
                    "degree_offset": offset,
                    "root_pitch_class": root_pc,
                    "direction": direction,
                    "accidental_mode": accidental_mode,
                    "hint_mode": hint_mode,
                },
            )

        correct = tuple(
            p
            for p in positions
            if p.string == degree_position.string
            and abs(p.fret - root.fret) <= LOCAL_MAX_FRET_SPAN
            and pitch_class_at(p) == degree_pc
        )
        root_label = note_name(root_pc, style)
        return Question(
            mode="音阶定位",
            subtype="根音 → 音级",
            task="position",
            prompt=f"以 {root_label} 为根音，请在 {degree_position.display_string} 弦找到 {degree}",
            answer_label=degree,
            correct_positions=correct,
            markers=scale_shape_markers(degree_position.string, Marker(root, "R")),
            highlighted_string=degree_position.string,
            target_label=f"{scale_name} {degree}",
            metadata={
                "scale": scale_name,
                "degree": degree,
                "degree_offset": offset,
                "root_pitch_class": root_pc,
                "direction": direction,
                "accidental_mode": accidental_mode,
                "hint_mode": hint_mode,
            },
        )

    def chord_training(
        self,
        strings: Sequence[int],
        fret_start: int,
        fret_end: int,
        root_pitch_class: int,
        quality_name: str,
        direction: str,
        hint_mode: str = "none",
        accidental_mode: str = "flat",
        target_role_offset: int | None = None,
    ) -> Question:
        """Create a chord-tone identification or location question.

        General chord tones are generated across the selected range. Major
        triad hints select a transposed CAGED shape that contains the target;
        other qualities use their curated fixed voicing.
        """
        if quality_name not in CHORD_QUALITIES:
            raise ValueError("unknown chord quality")
        quality = CHORD_QUALITIES[quality_name]
        style = _style_for_labels(accidental_mode)
        tone_names = chord_tone_names(root_pitch_class, quality_name, style)
        tone_name_by_interval = dict(zip(quality.intervals, tone_names))
        symbol = tone_names[0] + quality.symbol_suffix
        positions = all_positions(strings, fret_start, fret_end)
        candidates = [
            position
            for position in positions
            if (pitch_class_at(position) - root_pitch_class) % 12 in quality.intervals
            and (
                target_role_offset is None
                or (pitch_class_at(position) - root_pitch_class) % 12 == target_role_offset % 12
            )
        ]
        if not candidates:
            raise ValueError("当前弦/品范围内没有该和弦的内音")

        hint_markers: list[Marker] = []
        reference_shape = ""
        if hint_mode != "none":
            shapes = chord_reference_shapes(root_pitch_class, quality_name, fret_start, fret_end)
            target_shape_pairs = [
                (candidate, shape_name, shape_positions)
                for shape_name, shape_positions in shapes
                for candidate in candidates
                if candidate in shape_positions
            ]
            if not target_shape_pairs:
                raise ValueError("当前范围没有包含目标位置的完整参考按法，请扩大品位范围或关闭按法提示")
            seed, reference_shape, selected_shape = self.rng.choice(target_shape_pairs)
            hint_markers = [Marker(position, "", "hint") for position in selected_shape]
        else:
            seed = self.rng.choice(candidates)
        offset = (pitch_class_at(seed) - root_pitch_class) % 12
        role = chord_role_name(offset)
        tone_name = tone_name_by_interval[offset]
        metadata = {
            "chord": symbol,
            "root_pitch_class": root_pitch_class,
            "quality": quality_name,
            "role_offset": offset,
            "tone_name": tone_name,
            "hint_mode": hint_mode,
            "reference_shape": reference_shape,
            "direction": direction,
            "accidental_mode": accidental_mode,
        }
        if direction == "identify":
            options = tuple(
                Choice(
                    f"interval:{interval}",
                    f"{chord_role_name(interval)} · {tone_name_by_interval[interval]}",
                )
                for interval in quality.intervals
            )
            return Question(
                mode="和弦内音",
                subtype="内音识别",
                task="choice",
                prompt=f"{symbol}（{quality_name}）：问号位置是什么和弦内音？",
                answer_label=f"{role} · {tone_name}",
                correct_choice_key=f"interval:{offset}",
                options=options,
                markers=tuple(hint_markers) + (Marker(seed, "?"),),
                target_label=f"{symbol} {role} · {tone_name}",
                metadata={**metadata, "position": seed.label()},
            )

        correct = tuple(
            position
            for position in positions
            if position.string == seed.string
            and (pitch_class_at(position) - root_pitch_class) % 12 == offset
        )
        return Question(
            mode="和弦内音",
            subtype="内音定位",
            task="position",
            prompt=f"{symbol}（{quality_name}）：请在 {seed.display_string} 弦找到{role}",
            answer_label=role,
            correct_positions=correct,
            markers=tuple(hint_markers),
            highlighted_string=seed.string,
            target_label=f"{symbol} {role}",
            metadata=metadata,
        )

    def arpeggio_path(
        self,
        strings: Sequence[int],
        fret_start: int,
        fret_end: int,
        root_pitch_class: int,
        quality_name: str,
        direction: str = "ascending",
        accidental_mode: str = "flat",
        path_style: str = "caged",
        sweep_start_string: int | None = None,
    ) -> Question:
        """Create a pitch-ordered CAGED or sweep-oriented arpeggio path."""
        if quality_name not in CHORD_QUALITIES:
            raise ValueError("unknown chord quality")
        if direction not in ("ascending", "descending", "round_trip"):
            raise ValueError("unknown arpeggio direction")
        if path_style not in ("caged", "sweep"):
            raise ValueError("unknown arpeggio path style")
        selected_strings = set(strings)
        if not selected_strings:
            raise ValueError("at least one string is required")
        quality = CHORD_QUALITIES[quality_name]
        candidates: list[tuple[str, tuple[Position, ...]]] = []
        if path_style == "caged":
            for shape_name, shape_positions in chord_reference_shapes(
                root_pitch_class, quality_name, fret_start, fret_end
            ):
                if any(position.string not in selected_strings for position in shape_positions):
                    continue
                ordered = tuple(sorted(shape_positions, key=midi_at))
                covered = {
                    (pitch_class_at(position) - root_pitch_class) % 12
                    for position in ordered
                }
                if set(quality.intervals).issubset(covered):
                    candidates.append((shape_name, ordered))
        else:
            ordered_strings = sorted(selected_strings)
            if (
                len(ordered_strings) < 3
                or ordered_strings[-1] != 5
                or ordered_strings != list(range(ordered_strings[0], 6))
            ):
                raise ValueError("扫拨路径需至少选择连续三根琴弦，并连续选择到 1 弦")
            candidates = self._sweep_arpeggio_candidates(
                selected_strings,
                fret_start,
                fret_end,
                root_pitch_class,
                quality.intervals,
                sweep_start_string,
            )
        if not candidates:
            style_hint = "扫拨路径需从根音起步、连续选择到 1 弦，并保持每弦一至两个音" if path_style == "sweep" else "CAGED 路径需要完整参考指型"
            raise ValueError(f"当前琴弦/品位范围内没有可完整演奏的琶音路径；{style_hint}")

        if path_style == "sweep" and sweep_start_string is None:
            # Pick the starting string first so a six-string practice range
            # does not overwhelmingly produce low-E-root paths merely because
            # that group happens to contain more fret-window variations.
            available_starts = sorted({candidate_path[0].string for _name, candidate_path in candidates})
            chosen_start = self.rng.choice(available_starts)
            candidates = [item for item in candidates if item[1][0].string == chosen_start]
        shape_name, ascending_path = self.rng.choice(candidates)
        path = ascending_path
        if direction == "descending":
            path = tuple(reversed(path))
        elif direction == "round_trip":
            path = path + tuple(reversed(path[:-1]))
        style = _style_for_labels(accidental_mode)
        symbol = note_name(root_pitch_class, style) + quality.symbol_suffix
        direction_labels = {
            "ascending": "上行",
            "descending": "下行",
            "round_trip": "往返",
        }
        direction_label = direction_labels[direction]
        path_style_label = "扫拨" if path_style == "sweep" else "CAGED"
        shape_label = shape_name.split(" +", 1)[0]
        root_strings = "/".join(
            str(string_number)
            for string_number in STRING_NUMBERS
            if any(
                position.display_string == string_number
                and pitch_class_at(position) == root_pitch_class
                for position in ascending_path
            )
        )
        if path_style == "caged":
            path_identity = f"{path_style_label} · {shape_label} · 根音弦 {root_strings}"
        else:
            root_start_string = ascending_path[0].display_string
            path_identity = f"{path_style_label} · 根音起点 {root_start_string} 弦"
            if direction == "descending":
                path_identity += f" · 从 {path[0].display_string} 弦高音端反向"
            if len(path) > 1:
                path_identity += f" · 首个目标 {path[1].display_string} 弦"
        return Question(
            mode="琶音路径",
            subtype=f"{path_style_label} · {direction_label}",
            task="path",
            prompt=f"{symbol}（{quality_name}）· {path_identity}：从 S 起点开始，完成{direction_label}琶音",
            answer_label=f"{symbol} {path_identity} {direction_label}路径",
            path_positions=path,
            markers=(Marker(path[0], "S"),),
            target_label=f"{symbol} {path_identity} {direction_label}",
            metadata={
                "chord": symbol,
                "root_pitch_class": root_pitch_class,
                "quality": quality_name,
                "direction": direction,
                "path_style": path_style,
                "accidental_mode": accidental_mode,
                "reference_shape": shape_name,
                "reference_shape_label": shape_label,
                "root_strings": root_strings,
                "sweep_start_string": path[0].display_string if path_style == "sweep" else None,
                "sweep_root_start_string": ascending_path[0].display_string if path_style == "sweep" else None,
                "path": [position.label() for position in path],
                "path_midi": [midi_at(position) for position in path],
            },
        )

    def _sweep_arpeggio_candidates(
        self,
        selected_strings: set[int],
        fret_start: int,
        fret_end: int,
        root_pitch_class: int,
        intervals: tuple[int, ...],
        start_string: int | None = None,
    ) -> list[tuple[str, tuple[Position, ...]]]:
        """Find root-first sweep paths across eligible string suffixes."""
        ordered_strings = sorted(selected_strings)
        eligible_starts = ordered_strings[: max(len(ordered_strings) - 2, 0)]
        if start_string is not None:
            if start_string not in eligible_starts:
                return []
            eligible_starts = [start_string]
        required = set(intervals)
        results: list[tuple[str, tuple[Position, ...]]] = []
        seen_paths: set[tuple[Position, ...]] = set()
        for first_string in eligible_starts:
            active_strings = [string for string in ordered_strings if string >= first_string]
            start_result_count = len(results)
            for window_start in range(fret_start, fret_end + 1):
                if len(results) - start_result_count >= 48:
                    break
                window_end = min(fret_end, window_start + 5)
                choices_by_string: list[list[tuple[Position, ...]]] = []
                for string in active_strings:
                    tones = [
                        Position(string, fret)
                        for fret in range(window_start, window_end + 1)
                        if (pitch_class_at(Position(string, fret)) - root_pitch_class) % 12 in required
                    ]
                    choices = [(tone,) for tone in tones]
                    choices.extend(
                        (tones[index], tones[index + 1])
                        for index in range(len(tones) - 1)
                    )
                    if not choices:
                        break
                    choices_by_string.append(choices)
                if len(choices_by_string) != len(active_strings):
                    continue

                def extend_path(group_index: int, path: tuple[Position, ...]) -> None:
                    if len(results) - start_result_count >= 48:
                        return
                    if group_index == len(choices_by_string):
                        covered = {
                            (pitch_class_at(position) - root_pitch_class) % 12
                            for position in path
                        }
                        per_string = {
                            string: sum(position.string == string for position in path)
                            for string in active_strings
                        }
                        if required.issubset(covered) and 2 in per_string.values() and path not in seen_paths:
                            label = f"Sweep S{STRING_NUMBERS[first_string]} root cycle {window_start}-{window_end}"
                            seen_paths.add(path)
                            results.append((label, path))
                        return
                    last_midi = midi_at(path[-1]) if path else -1
                    for choice in choices_by_string[group_index]:
                        choice_midis = [midi_at(position) for position in choice]
                        choice_offsets = [
                            (pitch_class_at(position) - root_pitch_class) % 12
                            for position in choice
                        ]
                        expected_offsets = [
                            intervals[(len(path) + index) % len(intervals)]
                            for index in range(len(choice))
                        ]
                        if (
                            choice_midis[0] > last_midi
                            and choice_midis == sorted(choice_midis)
                            and choice_offsets == expected_offsets
                        ):
                            extend_path(group_index + 1, path + choice)

                extend_path(0, ())
        return results

    def _choice_or_error(self, candidates: Sequence[Position]) -> Position:
        if not candidates:
            raise ValueError("当前设置中没有可出的题，请扩大品位范围")
        return self.rng.choice(candidates)
