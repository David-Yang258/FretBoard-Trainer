# FRET NOTE 素材与来源

核验日期：2026-07-23  
应用版本：0.13.1

`FRET NOTE` 只展示单句，来源信息保存在本文件与 `fretboard_trainer/fret_notes.py`。2026-07-23 22:44–22:48 在代理环境下重新限时检索：Google 与 Wikipedia API 恢复访问，DBpedia 稳定，Fender 仍返回 403。检索约 4 分钟后主动停止，未使用只有搜索摘要支持的内容。以下素材来自可按字段核对的 DBpedia JSON 或 Wikipedia API 返回的页面正文，均应按二手资料理解。

## 来源化素材

| 应用显示句子 | 类型 | 来源与核验字段 |
|---|---|---|
| Brian May 的 Red Special 由他与父亲 Harold 于 1963 年共同制作。 | 吉他冷知识 | [DBpedia: Red Special](https://dbpedia.org/data/Red_Special.json)：`manufacturer=Brian May, Harold May`；`period=1963`。 |
| Red Special 的琴体用了橡木、细木工板和桃花心木饰面。 | 吉他冷知识 | [DBpedia: Red Special](https://dbpedia.org/data/Red_Special.json)：`woodbody=Oak, blockboard with mahogany marquetry veneer`。 |
| Tony Iommi 曾设计从琴背更换拾音器的吉他，只为录音时少换几把琴。 | 乐手轶事 | [DBpedia: Tony Iommi](https://dbpedia.org/data/Tony_Iommi.json)：`property/quote` 中 Iommi 说明该设计用于在录音室快速获得 Fender/Gibson 声音。 |
| Iommi 的可换拾音器原型只卖出一把，买家正是 Roy Orbison。 | 乐手轶事 | [DBpedia: Tony Iommi](https://dbpedia.org/data/Tony_Iommi.json)：`property/quote` 原文为 “We only sold one, and Roy Orbison bought it.”。 |
| 为证明 24 品琴颈可行，Tony Iommi 曾自费反复制作原型。 | 乐手轶事 | [DBpedia: Tony Iommi](https://dbpedia.org/data/Tony_Iommi.json)：`property/quote` 记录他自费并以 “experimenting and trial and error” 验证设计。 |
| Les Paul 不只是爵士与乡村吉他手，资料也把他记作发明家。 | 吉他冷知识 | [DBpedia: Les Paul](https://dbpedia.org/data/Les_Paul.json)：英文 `ontology/description` 将其描述为 jazz/country guitarist、songwriter and inventor。 |
| Toots Thielemans 说 Django 的抒情性至今仍能让他落泪。 | 乐手轶事 | [DBpedia: Django Reinhardt](https://dbpedia.org/data/Django_Reinhardt.json)：`property/quote` 与 `property/source` 将该引语归于 Toots Thielemans。 |
| Hendrix 自称不太懂爵士，却认为许多爵士乐手仍在演奏布鲁斯。 | 乐手轶事 | [DBpedia: Jimi Hendrix](https://dbpedia.org/data/Jimi_Hendrix.json)：`property/quote`，来源标注为 “Hendrix on jazz music”。 |
| Tony Iommi 的自制指套来自旧洗洁精瓶，还用皮夹克包住表面。 | 乐手轶事 | [Wikipedia: Tony Iommi](https://en.wikipedia.org/wiki/Tony_Iommi)：`Early life` 章节记录旧 Fairy Liquid 瓶与皮夹克材料。 |
| Django 左手两指烧伤后，靠食指与中指重新学会演奏。 | 乐手轶事 | [Wikipedia: Django Reinhardt](https://en.wikipedia.org/wiki/Django_Reinhardt)：`Marriage and injury` 章节记录左手无名指、小指烧伤及重新学习过程。 |
| Red Special 的琴颈木料来自旧壁炉架，虫孔还用火柴梗填过。 | 吉他冷知识 | [Wikipedia: Red Special](https://en.wikipedia.org/wiki/Red_Special)：`Construction` 章节记录壁炉架木料、虫孔与火柴梗。 |
| B.B. King 曾从起火现场折返救琴，后来把琴命名为 Lucille。 | 乐手轶事 | [Wikipedia: B. B. King](https://en.wikipedia.org/wiki/B._B._King)：生涯章节记录火灾、折返取琴和 Lucille 名称来源。 |
| Les Paul 的“Log”原型启发了后来 Gibson Les Paul 的设计。 | 吉他冷知识 | [Wikipedia: Les Paul](https://en.wikipedia.org/wiki/Les_Paul)：导言记录实心电吉他原型 `The Log` 的影响。 |
| Les Paul 的早期实验涵盖叠录、磁带延迟、相位和多轨录音。 | 吉他冷知识 | [Wikipedia: Les Paul](https://en.wikipedia.org/wiki/Les_Paul)：导言列出 overdubbing、tape delay、phasing 与 multitrack recording。 |

## 原创练习札记

其余 18 句为 Fretboard Trainer 原创内容，不主张为乐手原话或外部史实。其中 11 句用于提示慢练、听觉预判、位置记忆与专注练习，7 句为可由程序音高、音程、和弦规则直接核对的基础乐理。A4 = 440 Hz 采用现代常用标准音高表述，并明确其他八度的 A 音频率不同。

## 编辑规则

1. 新增史实或引语必须同时记录可访问 URL 和具体核验字段/原文，不采纳只有标题或搜索摘要支持的内容。
2. 翻译可为适应底栏而压缩，但不得改变人物、年代、因果或引语立场。
3. 单句建议不超过 52 个字符，不承担按钮、错误提示或训练状态。
