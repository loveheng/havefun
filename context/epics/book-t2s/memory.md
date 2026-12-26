---
dev-loop: memory
format: v1
epic: book-t2s
total-merged: 2
last-merge: 2026-12-22
---

# book-t2s（书流常驻正式 epic）

> 繁体书转简体（t2s-workflow）与英文书翻简体（en2zh-workflow）共用本 epic，承载跨书管线共识、词表升层与两套 SOP 的决策日志；不走 devlog archive，维护态永驻 epics/。发帖流另按「一观点一 temp epic」新建。

- [挂载] docs/book-t2s/book-t2s.md

## 管线共识（2026-12-22 归并）

- 流水线：`epub-t2s.py` tw2sp 全量转换 → `--post` 分级词表（tier0 译名 / tier1 台式用语全自动；tier2 歧义只出复核清单；books/<书名>.tsv 随书全自动）→ `--discover` 挖候选→人工审稿建随书表→重跑 post → `--verify`/`--meta`/`--check` 收尾。目录分工与新增/已译状态以 `books/README.md` 为唯一事实源：源本 `books/sources/`（市售对照基准 `books/sources/reference/`）、每本书中间过程数据 `books/work/<书或slug>/`（一本书一个目录：英文书 manifest/src/zh/长难句清单/preview，繁体书候选草稿/校对清单/T2）、成稿 `books/simplified/<书名>简体版.epub`；随书词表 `<书名>.tsv` 留 `glossaries/t2s/books/`。
- OpenCC tw2sp 短语层有误转（核心→内核、複製→拷贝、儲存→保存、高階主管→高端主管、簡報→演示文稿）与漏转（雷射/行销/智能型/微影/光罩/位在等）：误转项在词表登记（源词成稿零命中，用于 verify 解释消噪），漏转项词表替换。**术语取舍以同书市售简体译本为准**。
- 繁简同形歧义词（保存类）不盲目进自动层：保存→存储 落 tier2 人工复核；词中夹 HTML 标签导致的替换扑空，`(?:<[^>]+>)*` 正则点杀后补跑 post。
- 质量口径：自读/草稿级。人工复核面 = verify 聚合清单（模式级）+ T2 复核清单；繁体残留良性白名单 么/著/於/乾（规范字）。
- 两岸用词核对（2026-12-22）：市售版为基准，候选词扫描 + 成稿/市售词频对比；专名入 tier0、通用词入 tier1、本书术语入随书表，跨书词条升层（否则 --check 报重复）；歧义词用精确词组且「先长后短」登记（导引光学/军事、管道渠道/实体、引擎发动机/搜索引擎），避免一刀切误伤。
- 已完成：《晶片戰爭》《地理的力量》《用十張地圖》《追獵死亡商人》四本成稿落 books/simplified/，繁体残留与台式词复扫归零；四本成稿两岸用词核对执行完毕，旧词残留归零（详见 docs/book-t2s/核对-两岸用词差异-四本成稿.md）。

## 英文书支线（2026-12-25 立项）

- 入口分流：繁体书走既有 t2s 管线不动；英文原版书走新支线 `book-en2zh.py`（extract 按 spine 拆章→AI 逐章翻→assemble 组回 epub→check 机检），纯标准库已入池，配套单测 14 项。
- 术语机制换向：t2s 词表是「事后替换」，en2zh 术语表（glossaries/en2zh/books/<书名>.tsv，en→zh）是「翻译前置约束」——翻译时按表统一，check 据此查零命中（只校验 done 章节）；术语取舍无市售译本可依，自定表 AI 起草、用户终审。
- 机检口径（自读/草稿级）：章节覆盖 / 连续≥4 英文词疑似漏翻 / 高频术语零命中；skip 状态用于封面/版权/目录/索引等不译文档。
- 流程化（2026-12-25）：SOP 固化于 `.agents/skills/en2zh-workflow/SKILL.md`（英文 EPUB 入口分流即加载）；术语分两层——`glossaries/en2zh/common.tsv`（184 条跨书通用，从首本精选零漂移）+ `books/<中文书名>.tsv`（随书，覆盖通用层）；`book-en2zh.py --terms` 支持逗号分隔多表（后者覆盖前者，单测 16 项）；随书词条跨书复现再人工升层进 common.tsv。
- 质量基线：样章（引言）已译，残留 0；译文段落原与原文一一对应（2026-12-25 密集段机械拆段后放宽为「内容顺序对应、零改字」，机检不受影响），外文术语（techne/raison d'être 等）保留斜体原文加括注。
- 长难句机械件：`scripts/agent-tools/long-sentence-scan.py`（project 池，manual/docs，--self-test）。检测 PARA>300/LONG>120/DE>=6/PASSIVE 两区清单；`--split` 按句号把密集段拆成多段（零改字、幂等、默认 dry-run，`--apply` 落盘）。全书密集段 270→0（新增 271 段、196840 非空白字不变）；句级 87 项含插入语/限定从句与合理被动，留语义精修清单 `books/work/technology-and-war/长难句清单.md` B 区，不机械改写。

## 断点
- [断点] 常驻待命：五本成稿（繁转简 4 本 + 英译简《技术与战争》30 章）均已验收落 books/simplified/；下一本繁体书走 t2s-workflow、英文书走 en2zh-workflow，均挂本 epic，完工按 devlog bp 刷新断点、决策记 docs/book-t2s/book-t2s.md，不归档
