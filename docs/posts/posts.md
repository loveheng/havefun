---
status: active
updated: 2026-12-26
---

# 观点转多平台发帖（分支定位）

本分支 `social-media-posts` 为「个人内容创作分支」，承载观点转多平台发帖、繁体书转简体、英文书翻简体三条流，与校乐趣产品需求无关；总体分工见 `AGENTS.md`。仓库历史里的校乐趣资料不在本分支工作流内。

## 分工

- 模板：`docs/templates/` 六个平台各一目录（`default.md` 为默认模板，可并列其他版本）与通用感悟底稿，只放模板不放生成稿。
- 流程：`.agents/skills/viewpoint-to-posts/SKILL.md`——平台选择 → 底稿/预览 → 字词语法语调核对 → 用户审核 → 落盘 → 发布流程 → 索引维护。
- 成稿：`posts/<epic名>/底稿.md` + 各平台子目录 `<platform>/成稿.md`（唯一发布入口）与 `预览/NN-YYYYMMDD-模板名.md`（每版独立文件，头部七行特征）；模板路径记在成稿头部；`posts/README.md` 索引按日期倒序。
- 过程记忆：`context/`，模板与成稿不写入。

## 决策日志

- 2026-12-08：分支定位为「个人观点 → 多平台发帖」；本项目 epic 统一为临时短周期（`kind: temp`）。
- 2026-12-26 [SSOT 修正]：分支扩为「个人内容创作分支」（三条流）；`posts` 由 temp 改定为发帖体系底座常驻 epic，与「一观点一 temp epic」分工，见 `AGENTS.md` 与 `context/epics/posts/memory.md`。
- 2026-12-08：posts 成稿改为 epic 同名目录 `posts/<epic名>/`，底稿与各平台稿同处，头部记模板路径；取消 `posts/drafts/`，归档后 posts 目录保留为只读成稿库。
- 2026-12-08：平台改为子目录 `posts/<epic名>/<platform>/`，成稿固定 `成稿.md`、预览历史固定 `预览历史.md`（每版小节头带序号/日期/模板）；post-check 同步校验小节头与来源状态。
- 2026-12-08：预览改为 `预览/` 目录、一版一文件（`NN-YYYYMMDD-模板名.md`，头部七行特征）；单文件历史过长会多耗 AI 读取 token 且追加不便，故拆开；post-check 改校验预览文件头与序号一致性。
