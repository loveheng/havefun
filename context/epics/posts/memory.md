---
dev-loop: memory
format: v1
epic: posts
total-merged: 0
last-merge: none
---

# posts · 长期记忆（决策 / 架构 / 进度 + 断点）

> 会话恢复只读本文件；过程流水写 devlog.md（≥5 条归并进本文件，归并时更新头部）。

- [挂载] docs/posts/posts.md

## 决策

- 2026-12-08：分支定位为「个人观点 → 多平台发帖」，与校乐趣产品文档无关；流程由 `.agents/skills/viewpoint-to-posts/SKILL.md` 承载，模板在 `docs/templates/`，成稿落 `posts/`。
- 2026-12-08：本项目 epic 统一为临时短周期（`kind: temp`）；存量 posts 已回填标记，约定写入 AGENTS.md。
- 2026-12-26 [SSOT 修正]：分支扩为「个人内容创作分支」（发帖/繁转简/英译简三条流），epic 分类随之细化——`posts` 定性为「发帖体系底座常驻 epic」（承载模板域/流程 skill/索引，不对应单条观点，去 `kind: temp`、不走 archive），与「一观点一 temp epic」分工；见 AGENTS.md epic 约定。

## 架构 / 事实

- 平台集合：小红书、抖音、微信公众号、微博、知乎、朋友圈；通用底稿作为各平台的共同上游。
- 观点是唯一事实源，各平台稿只做表达适配。

## 进度

- 2026-12-08：完成模板域、流程 skill 与 `posts/` 索引。

## 断点

- [断点] 常驻待命：六平台模板域、流程 skill 与 `posts/README.md` 索引体系就绪；新观点按 `.agents/skills/viewpoint-to-posts/SKILL.md` 另建 `kind: temp` 观点 epic，完工归档且 `posts/<epic名>/` 保留为只读成稿库（本底座 epic 不归档）。
