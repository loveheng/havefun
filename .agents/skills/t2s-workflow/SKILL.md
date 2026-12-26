---
name: t2s-workflow
description: 当用户提供繁体中文 EPUB 要求转成简体中文（自读/草稿级）时使用本 skill；承载从全量转换、分级词表后处理、候选挖掘、两岸用词核对到校验与成稿落盘的全流程。
---

# 繁体书转简体（tw2sp）

把一本繁体中文 EPUB 转成简体中文 EPUB，质量口径为**自读/草稿级**（术语对齐、读来通顺，不做出版级逐字核对）。英文原版书走 `en2zh-workflow`，不在本流程内。

## 触发条件

- 用户提供繁体中文 EPUB（或指定 `books/` 下的繁体原书），要求转简体。
- 入口分流：繁体书 → 本 skill；英文原版书 → `en2zh-workflow`，不混用。

## 命名与落点

- 源本：`books/sources/`（市售对照基准入 `books/sources/reference/`）；成稿：`books/simplified/<中文书名>简体版.epub`；**每本书中间过程数据归 `books/work/<书名>/` 一本书一个目录**——候选草稿 `<书名>-候选草稿.md`、回转校对清单 `校对清单-<书名>.md`、T2 复核清单 `T2复核-<书名>.md` 均落此。随书词表 `<书名>.tsv` 属流水线资产留 `glossaries/t2s/books/`。新增/已译状态登记见 `books/README.md`。
- 词表资产：`glossaries/t2s/`（分层见下）。
- 底子文档与决策日志：`docs/book-t2s/book-t2s.md`；过程记忆与跨书管线共识统一挂常驻正式 epic `context/epics/book-t2s/`（与 `en2zh-workflow` 共用，不走 `devlog archive`）。
- 两岸用词核对留档：`docs/book-t2s/核对-两岸用词差异-<范围>.md`。

## 词表分层（事后替换）

与 `en2zh-workflow` 的「翻译前置约束」不同，t2s 词表是**转换后的事后替换**：OpenCC 全量转完后按表消歧、对齐两岸用词。

| 层 | 文件 | 处理 |
|---|---|---|
| 通用层 | `glossaries/t2s/tier0-通用.tsv` | 专名/译名，全自动替换 |
| 通用层 | `glossaries/t2s/tier1-通用.tsv` | 台式用语/通用词，全自动替换 |
| 通用层 | `glossaries/t2s/tier2-通用.tsv` | 繁简同形歧义词，**只出复核清单**，不自动替换 |
| 随书层 | `glossaries/t2s/books/<书名>.tsv` | 本书专名、术语、歧义精确词组，全自动替换 |

- **术语取舍以同书市售简体译本为准**（`books/` 下直购版）；无市售版时以大陆通行写法为准。
- 歧义词用精确词组且「先长后短」登记（如导引光学/军事、管道渠道/实体、引擎发动机/搜索引擎），避免一刀切误伤；繁简同形词（如 保存→存储）落 tier2 人工复核，不盲目进自动层。
- 跨书复现的词条升层进通用表，否则 `--check` 报重复。

## 流程

1. **全量转换**：`python3 scripts/agent-tools/epub-t2s.py <原书.epub> <成稿.epub>`，OpenCC `tw2sp` 词级转换；大书可先 `--sample N` 抽样确认编码与残留。
2. **分级词表后处理**：`epub-t2s.py <原书.epub> --post <成稿.epub> --book <书名> --tier2-report books/work/<书名>/T2复核-<书名>.md`，按 tier0/tier1/随书表替换 + 标点规范化；tier2 歧义词只导出复核清单。词中夹 HTML 标签导致替换扑空时，用 `(?:<[^>]+>)*` 标签容忍正则点杀后补跑 post。
3. **候选挖掘与建表**：`epub-t2s.py <原书.epub> --discover --book <书名> --min-freq N` 挖高频 n-gram 候选（脚本产出 `<书名>-候选草稿.md` 于 `glossaries/t2s/books/`，归档移入 `books/work/<书名>/`）→ 人工审稿建随书表 `glossaries/t2s/books/<书名>.tsv` → 重跑第 2 步 post。
4. **两岸用词核对**（有市售版时）：市售版为基准做候选词扫描 + 成稿/市售词频对比 + 上下文抽查；专名入 tier0、通用词入 tier1、本书术语入随书表，升层与歧义词组按上节处理，然后重跑 post 收口旧词残留。
5. **校验收尾**：
   - `--verify <成稿.epub> --report books/work/<书名>/校对清单-<书名>.md`：回转对比原文与成稿，产出聚合校对清单（一简对多繁消歧模式按频次降序）；已登记误转项因源词在成稿零命中，用于解释消噪。
   - `--meta <成稿.epub>`：元数据/文件名繁体残留检查。
   - `--check`：词表一致性校验（跨书重复、拼写漂移）。
   人工复核面 = verify 聚合清单 + T2 复核清单；繁体残留良性白名单 么/著/於/乾（规范字）。zip `testzip()` 通过、残留归零后交用户验收。

## 机械件

| 工具 | 用途 |
|---|---|
| `scripts/agent-tools/epub-t2s.py` | 转换 / 后处理 / 候选挖掘 / 回转校验 / 元数据检查 / 词表校验 |
| `scripts/agent-tools/test_epub_t2s.py` | 单测（改流水线后必跑：`python3 scripts/agent-tools/test_epub_t2s.py`） |

- 依赖第三方 OpenCC（`pip3 install --user --break-system-packages opencc-python-reimplemented`），不满足 toolbox「仅标准库」登记门禁，故**不走 `toolbox check` 登记**，仅作项目内自用工具维护（详见 `scripts/agent-tools/README.md`）。
- OpenCC `tw2sp` 短语层已知误转（核心→内核、複製→拷贝、儲存→保存、高階主管→高端主管、簡報→演示文稿）与漏转（雷射/行销/智能型/微影/光罩/位在等）：误转项在词表登记用于 verify 消噪，漏转项词表替换。

## 收尾

- 更新常驻 epic `book-t2s` 的 memory 断点与 devlog（变更强制配对验证），记入 `docs/book-t2s/book-t2s.md` 决策日志；在 `books/README.md` 登记或更新该书状态为「已译」。
- 开工时源本落 `books/sources/`（市售对照基准入 `books/sources/reference/`），并在 `books/README.md` 加一行「新增待处理」。
- 成稿经用户验收通过后刷新断点待下一本；`book-t2s` 为书流常驻正式 epic，不归档、不 reopen。
