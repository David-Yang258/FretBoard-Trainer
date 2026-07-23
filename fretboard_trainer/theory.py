"""Spelling-aware theory question generation.

Unlike fretboard pitch-class drills, these questions preserve letter names:
Gb-to-C is interpreted as a fourth before its semitone quality is evaluated.
"""

from __future__ import annotations

from dataclasses import dataclass
import random
import re

from .domain import CHORD_QUALITIES, INTERVAL_NAMES, ChordQuality


LETTERS = ("C", "D", "E", "F", "G", "A", "B")
NATURAL_PITCH = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
ACCIDENTAL_VALUE = {"bb": -2, "b": -1, "": 0, "#": 1, "##": 2}
VALUE_ACCIDENTAL = {0: "", 1: "#", 2: "##", 11: "b", 10: "bb"}
MAJOR_DEGREE_PITCHES = (0, 2, 4, 5, 7, 9, 11)
INTERVAL_NUMBERS = ("一度", "二度", "三度", "四度", "五度", "六度", "七度")

ROOT_SPELLINGS = ("C", "C#", "Db", "D", "Eb", "E", "F", "F#", "Gb", "G", "Ab", "A", "Bb", "B")

THEORY_SCALES: dict[str, tuple[int, ...]] = {
    "自然大调": (0, 2, 4, 5, 7, 9, 11),
    "自然小调": (0, 2, 3, 5, 7, 8, 10),
    "和声小调": (0, 2, 3, 5, 7, 8, 11),
    "旋律小调（上行）": (0, 2, 3, 5, 7, 9, 11),
    "Dorian": (0, 2, 3, 5, 7, 9, 10),
    "Phrygian": (0, 1, 3, 5, 7, 8, 10),
    "Lydian": (0, 2, 4, 6, 7, 9, 11),
    "Mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "Locrian": (0, 1, 3, 5, 6, 8, 10),
}

THEORY_CHORD_QUALITIES: dict[str, ChordQuality] = {
    **CHORD_QUALITIES,
    "增大七和弦": ChordQuality("增大七和弦", "augMaj7", (0, 4, 8, 11)),
    "增七和弦（增小七）": ChordQuality("增七和弦（增小七）", "aug7", (0, 4, 8, 10)),
}

THEORY_DIFFICULTIES: dict[str, dict[int, str]] = {
    "interval": {
        1: "一级 · 核心一至五度",
        2: "二级 · 加入六度与七度",
        3: "三级 · 加入升降号拼写",
        4: "四级 · 加入三全音",
        5: "五级 · 完整增减音程",
    },
    "chord": {
        1: "一级 · 大三与小三",
        2: "二级 · 加入增三与减三",
        3: "三级 · 常用大七/属七/小七",
        4: "四级 · 小大七/半减七/减七",
        5: "五级 · 增大七与增小七",
    },
    "scale": {
        1: "一级 · 自然大调与自然小调",
        2: "二级 · 和声小调与旋律小调",
        3: "三级 · 七种教会调式",
    },
}

CHORD_LEVELS: dict[int, tuple[str, ...]] = {
    1: ("大三和弦", "小三和弦"),
    2: ("大三和弦", "小三和弦", "增三和弦", "减三和弦"),
    3: ("大三和弦", "小三和弦", "增三和弦", "减三和弦", "大七和弦", "属七和弦", "小七和弦"),
    4: ("大三和弦", "小三和弦", "增三和弦", "减三和弦", "大七和弦", "属七和弦", "小七和弦", "小大七和弦", "半减七和弦", "减七和弦"),
    5: tuple(THEORY_CHORD_QUALITIES),
}

SCALE_LEVELS: dict[int, tuple[str, ...]] = {
    1: ("自然大调", "自然小调"),
    2: ("自然大调", "自然小调", "和声小调", "旋律小调（上行）"),
    3: tuple(THEORY_SCALES),
}

CHROMATIC_SOLFEGE: dict[str, int] = {
    "1": 0,
    "b2": 1,
    "2": 2,
    "b3": 3,
    "3": 4,
    "4": 5,
    "#4/b5": 6,
    "5": 7,
    "b6": 8,
    "6": 9,
    "b7": 10,
    "7": 11,
}

THEORY_CHORD_FORMULAS: dict[str, tuple[str, ...]] = {
    "大三和弦": ("1", "3", "5"),
    "小三和弦": ("1", "b3", "5"),
    "增三和弦": ("1", "3", "#5"),
    "减三和弦": ("1", "b3", "b5"),
    "大七和弦": ("1", "3", "5", "7"),
    "属七和弦": ("1", "3", "5", "b7"),
    "小七和弦": ("1", "b3", "5", "b7"),
    "小大七和弦": ("1", "b3", "5", "7"),
    "半减七和弦": ("1", "b3", "b5", "b7"),
    "减七和弦": ("1", "b3", "b5", "bb7"),
    "增大七和弦": ("1", "3", "#5", "7"),
    "增七和弦（增小七）": ("1", "3", "#5", "b7"),
}

THEORY_SCALE_FORMULAS: dict[str, tuple[str, ...]] = {
    "自然大调": ("1", "2", "3", "4", "5", "6", "7"),
    "自然小调": ("1", "2", "b3", "4", "5", "b6", "b7"),
    "和声小调": ("1", "2", "b3", "4", "5", "b6", "7"),
    "旋律小调（上行）": ("1", "2", "b3", "4", "5", "6", "7"),
    "Dorian": ("1", "2", "b3", "4", "5", "6", "b7"),
    "Phrygian": ("1", "b2", "b3", "4", "5", "b6", "b7"),
    "Lydian": ("1", "2", "3", "#4", "5", "6", "7"),
    "Mixolydian": ("1", "2", "3", "4", "5", "6", "b7"),
    "Locrian": ("1", "b2", "b3", "4", "b5", "b6", "b7"),
}


@dataclass(frozen=True)
class TheoryQuestion:
    topic: str
    prompt: str
    answer: str
    options: tuple[str, ...]
    target_label: str
    explanation: str


def chromatic_interval(lower_pitch_class: int, upper_pitch_class: int) -> tuple[str, int]:
    """Return the ascending within-octave interval; identical names mean P8."""
    semitones = (upper_pitch_class - lower_pitch_class) % 12
    if semitones == 0:
        semitones = 12
    return INTERVAL_NAMES[semitones], semitones


def parse_spelled_note(note: str) -> tuple[str, str, int]:
    match = re.fullmatch(r"([A-G])(bb|##|b|#)?", note)
    if not match:
        raise ValueError(f"invalid spelled note: {note}")
    letter, accidental = match.group(1), match.group(2) or ""
    return letter, accidental, (NATURAL_PITCH[letter] + ACCIDENTAL_VALUE[accidental]) % 12


def spell_pitch(letter: str, pitch_class: int) -> str:
    difference = (pitch_class - NATURAL_PITCH[letter]) % 12
    if difference not in VALUE_ACCIDENTAL:
        raise ValueError("pitch requires unsupported accidental")
    return letter + VALUE_ACCIDENTAL[difference]


def theoretical_interval(first: str, second: str) -> str:
    first_letter, _first_accidental, first_pitch = parse_spelled_note(first)
    second_letter, _second_accidental, second_pitch = parse_spelled_note(second)
    number = (LETTERS.index(second_letter) - LETTERS.index(first_letter)) % 7 + 1
    semitones = (second_pitch - first_pitch) % 12
    major_or_perfect = (0, 2, 4, 5, 7, 9, 11)[number - 1]
    difference = semitones - major_or_perfect
    if number in (1, 4, 5):
        qualities = {-1: "减", 0: "纯", 1: "增"}
    else:
        qualities = {-2: "减", -1: "小", 0: "大", 1: "增"}
    if difference not in qualities:
        raise ValueError("unsupported theoretical interval")
    return qualities[difference] + INTERVAL_NUMBERS[number - 1]


def theoretical_degree_interval(first: str, second: str) -> str:
    pattern = re.compile(r"(bb|##|b|#)?([1-7])")
    first_match, second_match = pattern.fullmatch(first), pattern.fullmatch(second)
    if not first_match or not second_match:
        raise ValueError("invalid degree")
    first_accidental, first_degree = first_match.group(1) or "", int(first_match.group(2))
    second_accidental, second_degree = second_match.group(1) or "", int(second_match.group(2))
    first_pitch = (MAJOR_DEGREE_PITCHES[first_degree - 1] + ACCIDENTAL_VALUE[first_accidental]) % 12
    second_pitch = (MAJOR_DEGREE_PITCHES[second_degree - 1] + ACCIDENTAL_VALUE[second_accidental]) % 12
    number = (second_degree - first_degree) % 7 + 1
    # Reuse the spelling-aware quality calculation with synthetic letters.
    first_note = spell_pitch(LETTERS[first_degree - 1], first_pitch)
    second_note = spell_pitch(LETTERS[second_degree - 1], second_pitch)
    result = theoretical_interval(first_note, second_note)
    if not result.endswith(INTERVAL_NUMBERS[number - 1]):
        raise ValueError("degree interval mismatch")
    return result


def chord_tones(root: str, quality_name: str) -> tuple[str, ...]:
    quality = THEORY_CHORD_QUALITIES[quality_name]
    root_letter, _accidental, root_pitch = parse_spelled_note(root)
    root_index = LETTERS.index(root_letter)
    letter_steps = (0, 2, 4) if len(quality.intervals) == 3 else (0, 2, 4, 6)
    return tuple(
        spell_pitch(LETTERS[(root_index + step) % 7], (root_pitch + interval) % 12)
        for step, interval in zip(letter_steps, quality.intervals)
    )


def scale_tones(root: str, scale_name: str) -> tuple[str, ...]:
    pattern = THEORY_SCALES[scale_name]
    root_letter, _accidental, root_pitch = parse_spelled_note(root)
    root_index = LETTERS.index(root_letter)
    return tuple(
        spell_pitch(LETTERS[(root_index + step) % 7], (root_pitch + interval) % 12)
        for step, interval in enumerate(pattern)
    )


class TheoryQuestionFactory:
    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()
        self._note_interval_pairs = self._build_note_interval_pairs()
        self._degree_interval_pairs = self._build_degree_interval_pairs()

    def interval_question(self, difficulty: int = 5) -> TheoryQuestion:
        difficulty = min(max(difficulty, 1), 5)
        use_degrees = bool(self.rng.randrange(2))
        source_pairs = self._degree_interval_pairs if use_degrees else self._note_interval_pairs
        basic_level_1 = {"纯一度", "纯八度", "小二度", "大二度", "小三度", "大三度", "纯四度", "纯五度"}
        basic_level_2 = basic_level_1 | {"小六度", "大六度", "小七度", "大七度"}
        if difficulty == 1:
            allowed_names = basic_level_1
        elif difficulty in (2, 3):
            allowed_names = basic_level_2
        elif difficulty == 4:
            allowed_names = basic_level_2 | {"增四度", "减五度"}
        else:
            allowed_names = {item[2] for item in self._note_interval_pairs + self._degree_interval_pairs}
            allowed_names |= {"纯一度", "纯八度"}
        pairs = [item for item in source_pairs if item[2] in allowed_names]
        if difficulty <= 2:
            pairs = [item for item in pairs if not any(mark in item[0] + item[1] for mark in ("#", "b"))]
        special = [("C4", "C4", "纯一度"), ("C4", "C5", "纯八度")]
        if difficulty >= 3:
            special += [("F#4", "F#4", "纯一度"), ("Bb3", "Bb4", "纯八度")]
        if not use_degrees:
            pairs += [item for item in special if item[2] in allowed_names]
        first, second, answer = self.rng.choice(pairs)
        same_number = [
            name
            for name in sorted({item[2] for item in pairs})
            if name != answer and name[-2:] == answer[-2:]
        ]
        all_names = [name for name in sorted(allowed_names) if name != answer]
        distractors = same_number[:]
        self.rng.shuffle(distractors)
        for name in all_names:
            if name not in distractors:
                distractors.append(name)
        options = [answer] + distractors[:3]
        self.rng.shuffle(options)
        source = "音级" if use_degrees else "音名拼写"
        return TheoryQuestion(
            topic="理论·音程",
            prompt=f"{first} 到 {second} 是什么音程？",
            answer=answer,
            options=tuple(options),
            target_label=f"{first}→{second}",
            explanation=f"先按{source}确定度数，再按半音差确定“大/小/纯/增/减”。",
        )

    def chord_question(self, difficulty: int = 5) -> TheoryQuestion:
        difficulty = min(max(difficulty, 1), 5)
        root = self.rng.choice(ROOT_SPELLINGS)
        quality_names = CHORD_LEVELS[difficulty]
        quality_name = self.rng.choice(quality_names)
        quality = THEORY_CHORD_QUALITIES[quality_name]
        symbol = root + quality.symbol_suffix
        answer = " · ".join(chord_tones(root, quality_name))
        same_size = [name for name in quality_names if len(THEORY_CHORD_QUALITIES[name].intervals) == len(quality.intervals) and name != quality_name]
        fallback = [name for name, item in THEORY_CHORD_QUALITIES.items() if len(item.intervals) == len(quality.intervals) and name != quality_name]
        for name in fallback:
            if name not in same_size:
                same_size.append(name)
        self.rng.shuffle(same_size)
        distractors = [" · ".join(chord_tones(root, name)) for name in same_size[:3]]
        options = [answer] + distractors
        self.rng.shuffle(options)
        formula = " / ".join(str(interval) for interval in quality.intervals)
        return TheoryQuestion(
            topic="理论·和弦",
            prompt=f"{symbol}（{quality_name}）由哪些音构成？",
            answer=answer,
            options=tuple(options),
            target_label=symbol,
            explanation=f"从根音按半音公式 {formula} 构成，并保持三度叠置的字母拼写。",
        )

    def scale_question(self, difficulty: int = 3) -> TheoryQuestion:
        difficulty = min(max(difficulty, 1), 3)
        scale_names = SCALE_LEVELS[difficulty]
        while True:
            root = self.rng.choice(ROOT_SPELLINGS)
            scale_name = self.rng.choice(scale_names)
            try:
                answer = " · ".join(scale_tones(root, scale_name))
                other_names = [name for name in scale_names if name != scale_name]
                for name in THEORY_SCALES:
                    if name != scale_name and name not in other_names:
                        other_names.append(name)
                self.rng.shuffle(other_names)
                distractors = [" · ".join(scale_tones(root, name)) for name in other_names[:3]]
                break
            except ValueError:
                # A rare theoretical key may require triple accidentals. It is
                # outside this MVP's notation range, so choose another key.
                continue
        options = [answer] + distractors
        self.rng.shuffle(options)
        return TheoryQuestion(
            topic="理论·音阶",
            prompt=f"{root} {scale_name} 由哪些音构成？",
            answer=answer,
            options=tuple(options),
            target_label=f"{root} {scale_name}",
            explanation="按调式音程结构逐级构成，每个字母名称依次使用一次。",
        )

    @staticmethod
    def _build_note_interval_pairs() -> list[tuple[str, str, str]]:
        notes = [letter + accidental for letter in LETTERS for accidental in ("b", "", "#")]
        pairs: list[tuple[str, str, str]] = []
        for first in notes:
            for second in notes:
                if first[0] == second[0]:
                    continue
                try:
                    pairs.append((first, second, theoretical_interval(first, second)))
                except ValueError:
                    continue
        return pairs

    @staticmethod
    def _build_degree_interval_pairs() -> list[tuple[str, str, str]]:
        degrees = [accidental + str(number) for number in range(1, 8) for accidental in ("b", "", "#")]
        pairs: list[tuple[str, str, str]] = []
        for first in degrees:
            for second in degrees:
                if first[-1] == second[-1]:
                    continue
                try:
                    pairs.append((first, second, theoretical_degree_interval(first, second)))
                except ValueError:
                    continue
        return pairs
