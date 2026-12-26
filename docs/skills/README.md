---
status: active
updated: 2026-12-26
---

# 项目 Skill 索引

本目录是 project-local skill 池的**索引数据**（随仓库版本化）；规范见 `.agents/skills/xiaolequ0825-index/SKILL.md`。跨项目通用的放全局池（`~/.agents/skills/`）。

| Skill | 用途 | 触发 |
| --- | --- | --- |
| [en2zh-workflow](../../.agents/skills/en2zh-workflow/SKILL.md) | 英文原版 EPUB 翻译成中文（自读/草稿级）的全流程：拆章 → 术语前置约束 → 样章验收 → 逐章翻译 → 机检 → 长难句处理 → 组装 → 终审 | 用户提供英文原版 EPUB 要求翻译成中文 |
| [t2s-workflow](../../.agents/skills/t2s-workflow/SKILL.md) | 繁体中文 EPUB 转简体（自读/草稿级）的全流程：全量转换 → 分级词表后处理 → 候选挖掘 → 两岸用词核对 → 回转校验与成稿落盘 | 用户提供繁体中文 EPUB 要求转成简体中文 |
| [viewpoint-to-posts](../../.agents/skills/viewpoint-to-posts/SKILL.md) | 观点转多平台发帖：平台选择 → 底稿/预览 → 字词语法语调核对 → 用户审核 → 落盘 → 发布流程 → 索引维护 | 用户给出观点并要求发各平台 / 指定平台 |
| [xiaolequ0825-docs](../../.agents/skills/xiaolequ0825-docs/SKILL.md) | 本仓 docs/ 域路由、lint 命令与操作规矩（规范指针 docs-spec） | 新增/修改/移动/废弃文档前 |
| [xiaolequ0825-index](../../.agents/skills/xiaolequ0825-index/SKILL.md) | 本仓索引规范层：数据落点、条目格式、维护时机与机械校验（不枚举条目） | 新增/修改/删除 skill 时 |

维护：新增/改名/删除 skill 时按 `.agents/skills/xiaolequ0825-index/SKILL.md` 同步本表，并保持用途列与该 SKILL.md 的 `description` 首句一致。
