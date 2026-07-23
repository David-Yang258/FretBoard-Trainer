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
    FretNote(
        "Tony Iommi 的自制指套来自旧洗洁精瓶，还用皮夹克包住表面。",
        "乐手轶事",
        "Wikipedia: Tony Iommi",
        "https://en.wikipedia.org/wiki/Tony_Iommi",
        "Early life 章节：指套由旧 Fairy Liquid 瓶塑形，并覆以皮夹克材料。",
    ),
    FretNote(
        "Django 左手两指烧伤后，靠食指与中指重新学会演奏。",
        "乐手轶事",
        "Wikipedia: Django Reinhardt",
        "https://en.wikipedia.org/wiki/Django_Reinhardt",
        "Marriage and injury 章节：左手无名指与小指烧伤后重新学习演奏。",
    ),
    FretNote(
        "Red Special 的琴颈木料来自旧壁炉架，虫孔还用火柴梗填过。",
        "吉他冷知识",
        "Wikipedia: Red Special",
        "https://en.wikipedia.org/wiki/Red_Special",
        "Construction 章节：琴颈来自旧壁炉架，虫孔用 matchsticks 填补。",
    ),
    FretNote(
        "B.B. King 曾从起火现场折返救琴，后来把琴命名为 Lucille。",
        "乐手轶事",
        "Wikipedia: B. B. King",
        "https://en.wikipedia.org/wiki/B._B._King",
        "Career 章节：从火场取回吉他，并以争执涉及的女子 Lucille 命名。",
    ),
    FretNote(
        "Les Paul 的“Log”原型启发了后来 Gibson Les Paul 的设计。",
        "吉他冷知识",
        "Wikipedia: Les Paul",
        "https://en.wikipedia.org/wiki/Les_Paul",
        "导言：实心电吉他原型 The Log 启发了 Gibson Les Paul。",
    ),
    FretNote(
        "Les Paul 的早期实验涵盖叠录、磁带延迟、相位和多轨录音。",
        "吉他冷知识",
        "Wikipedia: Les Paul",
        "https://en.wikipedia.org/wiki/Les_Paul",
        "导言：列出 overdubbing、tape delay、phasing 与 multitrack recording。",
    ),
    FretNote(
        "把今天最慢的一个转换练准，胜过把整段模糊地弹十遍。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "指板上的同一音名每升高 12 品，实际音高升高一个八度。",
        "基础乐理",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "标准调弦相邻弦多为纯四度，唯有 G 弦到 B 弦是大三度。",
        "基础乐理",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "A4 的常用标准音高为 440 Hz；其他 A 音随八度成倍变化。",
        "基础乐理",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "十二平均律中，相邻品位之间的音高距离都是一个半音。",
        "基础乐理",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "大三和弦的骨架是根音、大三度和纯五度。",
        "基础乐理",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "属七和弦里的小七度，会让它比大七和弦更想向前解决。",
        "基础乐理",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "练习前先说出目标音，再落指，能把手指动作和音名绑定。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "连续答错时缩小品位范围，正确率稳定后再扩回整段指板。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "把节拍器降到能听清每个音的速度，慢速才真正可控。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "一次只修正一个薄弱点，注意力比练习时长更稀缺。",
        "原创练习札记",
        _ORIGINAL_SOURCE,
    ),
    FretNote(
        "音程既看半音数，也看字母距离；C# 与 Db 并不总能互换。",
        "基础乐理",
        _ORIGINAL_SOURCE,
    ),
)

PRACTICE_NOTES = tuple(item.text for item in FRET_NOTE_ITEMS)
SOURCED_FRET_NOTES = tuple(item for item in FRET_NOTE_ITEMS if item.source_url)
