"""Reviewed one-line notes shown in the fixed application footer."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FretNote:
    text: str
    kind: str
    source_title: str
    source_url: str = ""
    verification: str = ""


_ORIGINAL_SOURCE = "Fretboard Trainer 原创练习札记"

FRET_NOTE_ITEMS = (
    FretNote(
        "每一次慢而准确的定位，都在为下一次自然的演奏铺路。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "Brian May 的 Red Special 由他与父亲 Harold 于 1963 年共同制作。",
        "吉他冷知识",
        "DBpedia: Red Special",
        "https://dbpedia.org/data/Red_Special.json",
        "manufacturer=Brian May, Harold May；period=1963。",
    ),
    FretNote(
        "把难点放慢到不再出错，速度会在准确之后回来。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "Red Special 的琴体用了橡木、细木工板和桃花心木饰面。",
        "吉他冷知识",
        "DBpedia: Red Special",
        "https://dbpedia.org/data/Red_Special.json",
        "woodbody=Oak, blockboard with mahogany marquetry veneer。",
    ),
    FretNote(
        "今天记住一个位置，明天就少一次在指板上的犹豫。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "Tony Iommi 曾设计从琴背更换拾音器的吉他，只为录音时少换几把琴。",
        "乐手轶事",
        "DBpedia: Tony Iommi",
        "https://dbpedia.org/data/Tony_Iommi.json",
        "property/quote：Iommi 说明该设计用于在录音室快速更换声音。",
    ),
    FretNote(
        "让耳朵先听见下一音，再让手指去找到它。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "Iommi 的可换拾音器原型只卖出一把，买家正是 Roy Orbison。",
        "乐手轶事",
        "DBpedia: Tony Iommi",
        "https://dbpedia.org/data/Tony_Iommi.json",
        "property/quote：We only sold one, and Roy Orbison bought it。",
    ),
    FretNote(
        "练习不是把错误重复得更快，而是把正确动作重复得更稳。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "为证明 24 品琴颈可行，Tony Iommi 曾自费反复制作原型。",
        "乐手轶事",
        "DBpedia: Tony Iommi",
        "https://dbpedia.org/data/Tony_Iommi.json",
        "property/quote：Iommi 描述自己出资并通过 experimenting and trial and error 验证设计。",
    ),
    FretNote(
        "短而专注的练习，也比漫无目的地弹很久更接近音乐。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "Les Paul 不只是爵士与乡村吉他手，资料也把他记作发明家。",
        "吉他冷知识",
        "DBpedia: Les Paul",
        "https://dbpedia.org/data/Les_Paul.json",
        "ontology/description：American jazz guitarist, country guitarist, songwriter and inventor。",
    ),
    FretNote(
        "Toots Thielemans 说 Django 的抒情性至今仍能让他落泪。",
        "乐手轶事",
        "DBpedia: Django Reinhardt",
        "https://dbpedia.org/data/Django_Reinhardt.json",
        "property/quote 与 property/source：引语归于 Toots Thielemans。",
    ),
    FretNote(
        "Hendrix 自称不太懂爵士，却认为许多爵士乐手仍在演奏布鲁斯。",
        "乐手轶事",
        "DBpedia: Jimi Hendrix",
        "https://dbpedia.org/data/Jimi_Hendrix.json",
        "property/quote：Hendrix on jazz music。",
    ),
)

PRACTICE_NOTES = tuple(item.text for item in FRET_NOTE_ITEMS)
SOURCED_FRET_NOTES = tuple(item for item in FRET_NOTE_ITEMS if item.source_url)
