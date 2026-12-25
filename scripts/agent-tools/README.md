# scripts/agent-tools — 项目专属工具池

本目录是**项目池**：与具体仓库强相关的持久脚本放这里，随仓库版本化；跨项目通用脚本放全局池
（~/.agents/toolbox/scripts/）。同名工具项目池覆盖全局池。规范与命令口径见 `toolbox spec`。

## 常用
  toolbox list                  看当前可用工具（含全局池与项目池）
  toolbox new <name>            生成脚手架（默认项目池；--scope global 入全局池）
  toolbox check <path>          合规校验并登记入池（门禁：头部块/--help/--json/--self-test）
  toolbox run <工具|别名>       运行（KEY=value 可内联覆盖参数）
  toolbox remove <name>         退役 → 全局池 .trash/

## 纪律
  - 持久脚本一律入池，**禁止散放在仓库根或家目录**（/tmp 一次性脚本豁免）
  - 新工具首次登记 = 引入新能力，需用户确认
  - guard 类（trigger≠manual）必须带 --self-test 金丝雀
  - 已有散放脚本按 agent-toolbox「散乱脚本治理」收编：评估 → 合规化 → check 入池 → 原址清理

## epub-t2s.py — EPUB 繁转简流水线（登记豁免）

配套测试：`test_epub_t2s.py`（unittest，直接运行）。词表资产：`glossaries/t2s/`。

```bash
python3 scripts/agent-tools/epub-t2s.py <原书.epub> <成稿.epub>          # 转换
python3 scripts/agent-tools/epub-t2s.py <原书.epub> --verify <成稿.epub>  # 回转校验→校对清单
python3 scripts/agent-tools/epub-t2s.py <原书.epub> --post <成稿.epub> --book <书名>  # 词表+标点后处理
python3 scripts/agent-tools/epub-t2s.py <原书.epub> --discover --book <书名>          # 译名候选挖掘
python3 scripts/agent-tools/epub-t2s.py --check                          # 词表一致性校验
python3 scripts/agent-tools/epub-t2s.py --meta <成稿.epub>               # 元数据/文件名繁体残留检查
```

**登记豁免说明**：本工具依赖第三方库 OpenCC（`pip3 install --user --break-system-packages
opencc-python-reimplemented`），不满足 toolbox 登记门禁的「仅标准库」要求，故不走
`toolbox check` 登记，仅作项目内自用工具维护。若元工具未来支持头部 `deps:` 依赖
声明，可补齐登记。

## book-en2zh.py — EPUB 英文→中文翻译流水线

配套测试：`test_book_en2zh.py`（unittest，直接运行）。术语资产：`glossaries/en2zh/books/`。
工作目录约定：`books/work/<slug>/`（manifest.json + src/NN-*.txt 原文 + zh/NN-*.md 译文 + meta-zh.json）。

```bash
python3 scripts/agent-tools/book-en2zh.py <原书.epub> --work books/work/<slug>                     # 拆章提取
python3 scripts/agent-tools/book-en2zh.py <原书.epub> --work books/work/<slug> --assemble --out <x.epub>  # 译文组回 epub（只收 done 章）
python3 scripts/agent-tools/book-en2zh.py <原书.epub> --work books/work/<slug> --check --terms <tsv>       # 覆盖/英文残留/术语命中机检
```

流程：extract → AI 逐章翻（术语表前置约束）→ manifest 置 done → check 归零 → assemble 出书；
封面/版权/目录/索引等不译文档在 manifest 置 skip。样章验收制：第一译章先出 preview 给用户过目。
