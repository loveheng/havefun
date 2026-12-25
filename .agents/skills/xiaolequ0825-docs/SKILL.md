---
name: xiaolequ0825-docs
description: 本仓文档体系路由与门禁：docs/ 各域职责定位、docs-lint 触发命令与操作纪律（新建/移动/废弃）。新增、修改、移动或废弃文档前必读。规范机制一律指针到全局 docs-spec，不复制正文。
---

# 本仓文档体系

本 skill 是 `docs/` 的**项目数据**登记处（域路由表 / lint 命令 / 例外），不是规范机制。
规范机制（frontmatter、根目录平铺、移动与引用修复、墓碑协议、README 双向覆盖）一律指针到全局 skill **`docs-spec` §1–§7**，本文件不复制其正文（防双源漂移）。

## 1. docs/ 域路由表（以存量结构为准，不臆造新域）

| 域 | 路径 | 内容定位 |
|---|---|---|
| templates（模板域） | `docs/templates/` | 六个平台各一目录（目录内默认模板名为 default.md，可并列其他版本）与通用感悟底稿，只放模板不放生成稿 |
| posts（epic 文档域） | `docs/posts/` | 分支定位底子文档与决策日志 |
| skills（skill 索引数据域） | `docs/skills/` | 项目 skill 索引数据（名称/用途/触发），规范见 `xiaolequ0825-index` |
| <epic名>（epic 文档域） | `docs/<epic名>/` | 与 `context/epics/<epic名>/` 同名对应：底子文档（含决策日志）+ 原始资料 sources.md |

> 各域下**全量文档明细**以 `docs/README.md` 为唯一事实源（防双源，本表不枚举文档、不记文档数）。

## 2. 机械校验与快速自测

修改任何 `docs/` 内容后，提交前触发：

```sh
toolbox run docs-lint
toolbox run doc-refs
toolbox run docs-word-scan
```

- 脚本本体：`scripts/agent-tools/` 项目池。校验项：frontmatter、根目录平铺、README 双向覆盖、禁用词。细则 = `docs-spec §6`。

## 3. 操作纪律（正文机制指针 docs-spec，此处只列本项目动作）

- **新建**：frontmatter（`status` + `updated`）+ 同轮在 `docs/README.md` 加条目——**仅此一处**。
- **移动/重命名**：按 `docs-spec §5` 同步 README 索引并**全仓 grep 精确文件名修引用**（含各 skill 与 context 挂载行）。
- **废弃**：按 `docs-spec §4` 墓碑协议（翻 `status: deprecated` + 墓碑行），禁静默删除。
- **域级变迁**：按 `docs-spec §2` 三处同步——`docs/README.md` + 本 skill 域路由表 + `context/epics/<epic名>/memory.md` 挂载行。逐篇文档操作**不触发**本条。

**写后自检（AI 落笔三问，判据正文 = `docs-spec §7` 反模式）**：① 现行事实还是关于事实的历史？② 有无「原没有 X」类自证句？③ 是否复述另一事实源（文档数/文件清单）？

## 4. 本仓例外（存量与 docs-spec 的冲突；不静默改写存量）

- 暂无。
