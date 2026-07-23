# FRET NOTE 素材与来源

核验日期：2026-07-23  
应用版本：0.10.7

`FRET NOTE` 只展示单句，来源信息保存在本文件与 `fretboard_trainer/fret_notes.py`。当前联网环境无法稳定访问 Google、Wikipedia、Britannica、Fender 等站点，因此没有引用搜索结果摘要；以下联网素材均来自可读取并可按字段核对的 DBpedia JSON。DBpedia 条目同时记录其派生页面，内容仍应按二手资料理解。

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

## 原创练习札记

其余 6 句为 Fretboard Trainer 原创练习札记，不主张为乐手原话或史实。它们只用于温和提示慢练、听觉预判、位置记忆、正确重复与专注练习。

## 编辑规则

1. 新增史实或引语必须同时记录可访问 URL 和具体核验字段/原文，不采纳只有标题或搜索摘要支持的内容。
2. 翻译可为适应底栏而压缩，但不得改变人物、年代、因果或引语立场。
3. 单句建议不超过 52 个字符，不承担按钮、错误提示或训练状态。
