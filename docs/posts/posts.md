---
status: active
updated: 2026-12-08
---

# 观点转多平台发帖（分支定位）

本分支 `social-media-posts` 用于个人观点转各平台发帖，与校乐趣产品需求无关。仓库历史里的校乐趣资料不在本分支工作流内。

## 分工

- 模板：`docs/templates/` 六个平台各一目录（`default.md` 为默认模板，可并列其他版本）与通用感悟底稿，只放模板不放生成稿。
- 流程：`.agents/skills/viewpoint-to-posts/SKILL.md`——平台选择 → 底稿/预览 → 字词语法语调核对 → 用户审核 → 落盘 → 发布流程 → 索引维护。
- 成稿：`posts/drafts/` 底稿、`posts/<日期>-<主题>/` 平台稿、`posts/README.md` 索引。
- 过程记忆：`context/`，模板与成稿不写入。

## 决策日志

- 2026-12-08：分支定位为「个人观点 → 多平台发帖」；本项目 epic 统一为临时短周期（`kind: temp`）。
