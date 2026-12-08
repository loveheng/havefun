---
dev-loop: memory
format: v1
epic: midnight-ordinary-jobs
total-merged: 3
last-merge: 2026-12-08
kind: temp
---

# midnight-ordinary-jobs（临时）

- [挂载] docs/midnight-ordinary-jobs/midnight-ordinary-jobs.md

## 架构 / 事实

- 主题：「边缘职业的深夜烟火气」——特殊/冷门职业外壳 + 平实打工人的日常 + 温和不猎奇；底子文档与决策日志见挂载文档，原始资料见 `docs/midnight-ordinary-jobs/sources.md`。
- 发帖流程由 `.agents/skills/viewpoint-to-posts/SKILL.md` 承载：平台选择 → 预览 → 字词语法语调核对 → 用户审核 → 落盘 → 发布流程 → 索引维护；skill 索引见 `.agents/skills/README.md`。
- 禁用词表 `scripts/agent-tools/docs-word-scan.words` 按发帖用途精简，原文通用表达加整行放行。
- 成稿落 `posts/<epic名>/`：`底稿.md` + 各平台 `<platform>.md`，每份稿头部四行（来源/平台/更新/模板）；epic 归档后 posts 目录保留为只读成稿库。
- 发帖校验用 `toolbox run post-check`（项目池 `scripts/agent-tools/post-check.sh`）：核头四行、来源与模板路径、占位符、`posts/README.md` 索引格式与断链、日期倒序，并委托 `docs-word-scan` 扫 `posts/` 字词；观点一致与「不发布」隔离仍人工核。
- 决策过程归档于挂载文档「决策日志」，本文件不重抄。

## 断点
- [断点] 下一步：等用户审核微博预览（模板默认取 docs/templates/weibo/default.md），通过后按命名约定落盘并登记 posts/README.md，发布后走 epic 收尾归档
