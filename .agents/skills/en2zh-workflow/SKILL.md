---
name: en2zh-workflow
description: 当用户提供英文原版 EPUB 要求翻译成中文（自读/草稿级）时使用本 skill；承载从拆章、术语前置约束、样章验收、逐章翻译、机检、长难句处理到组装成品与终审的全流程。
---

# 英文原版书翻译流程（en→zh）

把一本英文原版 EPUB 译成简体中文 EPUB，质量口径为**自读/草稿级**（忠实、术语统一、读来通顺，不做出版级逐字核对）。繁体书走 `scripts/agent-tools/epub-t2s.py` 管线，不在本流程内。

## 触发条件

- 用户提供英文原版 EPUB（或指定已拆章的 work 目录），要求翻译成中文。
- 入口分流：繁体书 → `scripts/agent-tools/epub-t2s.py`；英文原版书 → 本 skill，立即按下列流程执行，不自行另起写法。

## 命名与落点

- 一本英文书 = 常驻正式 epic `book-t2s` 下的一本支线（与 `t2s-workflow` 共用该 epic，不归档）；书 slug 取英文书名小写连字符（如 `technology-and-war`）。
- 源本 `books/sources/`（原书英文 epub）；三处对应：工作区 `books/work/<slug>/`（内含 `<work>/manifest.json`、`<work>/src/`、`<work>/zh/`）、`glossaries/en2zh/books/<中文书名>.tsv`（随书术语表）、`books/simplified/<中文书名>简体版.epub`（成品）。新增/已译状态登记见 `books/README.md`。
- `<work>/meta-zh.json` 在工作区内：`title` / `creator` / `language: zh-CN` / `description`（自读草稿级声明）。

## 术语表分层（翻译前置约束）

术语表是**翻译前置约束**（en→zh），不是事后替换：翻译时按表统一，机检据此查零命中。无市售译本可依时自定表，**AI 起草、用户终审**。

| 层 | 文件 | 内容 |
|---|---|---|
| 通用层 | `glossaries/en2zh/common.tsv` | 跨书通用概念/术语/高复现经典专名；不随单书增删 |
| 随书层 | `glossaries/en2zh/books/<中文书名>.tsv` | 本书专名、术语、歧义精确词组 |

- **优先级**：随书层覆盖通用层（同名 en 后者胜）；`--terms` 用逗号分隔多表，通用层在前、随书层在后。
- **升层**：随书词条在第二本及以上复现时，人工升入 `glossaries/en2zh/common.tsv`；多义词用精确词组且「先长后短」（如 `self-propelled gun` / `self-propelled torpedoes`），避免一刀切误伤。
- **体例**：每表两列 `英文<TAB>中文`，`#` 注释；新增词条须与已有表零拼写漂移。

## 流程

1. **拆章**：`toolbox run book-en2zh <in.epub> --work books/work/<slug>`，按 spine 序产出 `<work>/manifest.json` + `<work>/src/NN-<slug>.txt` + `<work>/meta.json` + `<work>/meta-zh.json` 模板。填好 `<work>/meta-zh.json`。确定 skip 文档（封面/书名页/版权/目录/索引/封底置 `status: skip`，不译）。
2. **术语表**：从 `glossaries/en2zh/common.tsv` 起步，起草随书表 `glossaries/en2zh/books/<中文书名>.tsv`（专名/术语/歧义词组），交用户终审后冻结基线；翻译中按需增补。
3. **样章验收**：译引言或首章，落 `zh/NN-*.md` 并置 manifest `status=done`，跑第 5 步机检归零，交用户验收文风与术语取舍。**验收通过才批量推进**。
4. **逐章翻译**：按 manifest 顺序逐章翻译，`zh/NN-<slug>.md` 段落与原文一一对应；有限 Markdown，保留标题层级与斜体强调，外文术语/引文保留斜体原文加括注。长章用「前半 `write_to_file` + 后半 `replace_in_file` 以末段为锚追加」分段落盘，防参数截断。每章完成置 manifest `status=done`。自查英文笔误残留（合法保留：缩略语、外文斜体术语、代号）。
5. **机检归零**：`toolbox run book-en2zh <in.epub> --work books/work/<slug> --check --terms "glossaries/en2zh/common.tsv,glossaries/en2zh/books/<中文书名>.tsv"`。口径：覆盖（done/pending/skip）/ 连续≥4 英文词疑似漏翻（中文括注与斜体内豁免）/ 高频术语零命中（只校验 done 章节，原文≥3 次而译文无）。须归零。
6. **长难句处理**：`toolbox run long-sentence-scan --split --apply --para-len 300` 全书拆密集段（零改字、幂等、默认 dry-run 先预览）；`toolbox run long-sentence-scan --out books/work/<slug>/长难句清单.md` 导出句级精修清单（LONG/DE/PASSIVE，语义判断后人工/AI 精修，不机械改写）。拆段后段落对应放宽为「内容顺序对应、零改字」。
7. **组装成品**：`toolbox run book-en2zh <in.epub> --work books/work/<slug> --assemble --out "books/simplified/<中文书名>简体版.epub"`。验证 `zipfile.testzip()` 通过、mimetype 首位、章节数吻合。交用户终审。

## 机械件

| 工具 | 用途 |
|---|---|
| `scripts/agent-tools/book-en2zh.py` | 拆章 / 组装 / 机检（`--json` 为预检不执行任务） |
| `scripts/agent-tools/long-sentence-scan.py` | 密集段/长句/的字密集/被动式检测 + 确定性拆段（`--self-test` 金丝雀） |
| `scripts/agent-tools/test_book_en2zh.py` | 单测（改流水线后必跑） |

改 `scripts/agent-tools/book-en2zh.py` 后跑单测：`python3 scripts/agent-tools/test_book_en2zh.py`。

## 收尾

- 更新常驻 epic `book-t2s` 的 memory 断点与 devlog（变更强制配对验证）；记入 `docs/book-t2s/book-t2s.md` 决策日志；在 `books/README.md` 更新该书状态（处理中进度 / 已译）。
- 成品经用户终审通过后刷新断点待下一本；`book-t2s` 为书流常驻正式 epic，不归档、不 reopen。
- 本 skill 新增/改名后按 `xiaolequ0825-index` 同步 `docs/skills/README.md`。
