---
status: active
updated: 2026-12-08
---

# 观点转多平台发帖（分支定位）

本分支 `social-media-posts` 用于个人观点转各平台发帖，与校乐趣产品需求无关。仓库历史里的校乐趣资料不在本分支工作流内。

## 分工

- 模板：`docs/templates/` 六个平台各一目录（`default.md` 为默认模板，可并列其他版本）与通用感悟底稿，只放模板不放生成稿。
- 流程：`.agents/skills/viewpoint-to-posts/SKILL.md`——平台选择 → 底稿/预览 → 字词语法语调核对 → 用户审核 → 落盘 → 发布流程 → 索引维护。
- 成稿：`posts/<epic名>/` 底稿与各平台稿（`底稿.md`、各 `<platform>.md`），模板路径记在每份稿头部；`posts/README.md` 索引按日期倒序。
- 过程记忆：`context/`，模板与成稿不写入。

## 决策日志

- 2026-12-08：分支定位为「个人观点 → 多平台发帖」；本项目 epic 统一为临时短周期（`kind: temp`）。
- 2026-12-08：posts 成稿改为 epic 同名目录 `posts/<epic名>/`，底稿与各平台稿同处，头部记模板路径；取消 `posts/drafts/`，归档后 posts 目录保留为只读成稿库。
