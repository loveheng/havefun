---
name: xiaolequ0825-index
description: 本仓索引规范层：定义 skill 索引的条目格式、数据落点、维护时机与机械校验；真实索引数据在 docs/skills/README.md，本 skill 不枚举条目。新增、修改或删除 skill 时必读。
---

# 本仓索引规范

本 skill 是**规范层**，不承载索引数据。真实 skill 索引数据统一放 `docs/skills/README.md`（随仓库版本化），本文件只定义怎么写、何时同步、怎么校验——防双源漂移。

## 1. 数据落点

| 索引 | 数据文件（唯一事实源） | 维护方 |
|---|---|---|
| 项目 skill 索引 | `docs/skills/README.md` | 新增/修改/删除 skill 时同步 |
| 文档索引 | `docs/README.md` | 按 `xiaolequ0825-docs` 同步 |
| 发帖成稿索引 | `posts/README.md` | 按 `viewpoint-to-posts` 同步 |

> 本 skill 不复制以上任何数据文件的条目内容；数据文件是唯一事实源。

## 2. skill 索引条目格式

`docs/skills/README.md` 的每个 skill 一行，固定三列：

```markdown
| [Skill 名](<相对链接>) | 用途 | 触发 |
```

- **Skill 名**：与 `.agents/skills/<名>/SKILL.md` 头部 `name` 一致，链接指向该 SKILL.md
- **用途**：一句话，与该 SKILL.md 的 `description` 首句一致
- **触发**：一句话说明何时加载该 skill

## 3. 维护时机

- 新增 skill → 同轮在数据文件登记一行（名称/用途/触发）
- 修改 skill 的 `name` 或 `description` → 同轮同步数据文件对应行
- 删除 skill → 同轮从数据文件移除该行，并全仓 grep 修引用
- 索引数据文件变更 → 按 `xiaolequ0825-docs` 确认 `docs/README.md` 已登记该路径

## 4. 机械校验

索引相关改动后跑：

```sh
toolbox run skill-verify
toolbox run doc-refs
toolbox run docs-lint
```

- `skill-verify`：核 skill 头部锚点（路径/命令/符号）
- `doc-refs`：核 `docs/` 双向覆盖与断链（含 `docs/skills/README.md` 的链接目标）
- `docs-lint`：核 frontmatter 与根目录平铺（索引数据放 `docs/skills/` 子目录，不放 `docs/` 根）

## 5. 不做的事

- 不在本 skill 内枚举具体 skill 清单（数据在 `docs/skills/README.md`）
- 不复制 `docs-spec` / `xiaolequ0825-docs` 的机制正文（只指针）
- 不在 `docs/` 根目录新建索引数据文件（根目录平铺硬卡点）
