# AGENTS.md（观点转多平台发帖分支）

> 当前分支 `social-media-posts` 用于个人观点转各平台发帖，与校乐趣产品需求无关。仓库历史里的校乐趣资料不在本分支工作流内。

## 会话初始化（新窗口开场执行一次）

- 开场含「继续/开工/初始化」或首次指令时：跑 `toolbox run panel`（无 toolbox 或无 panel 工具时跳过）→ 读 `context/CURRENT` → 绑定 epic 的 `memory.md` 断点 → 输出会话绑定卡 → 按断点开工或等指令。
- CURRENT 缺失/none → 列 `context/epics/` 候选请用户选，严禁自选开工；无 context/ → 提示走 dev-init 接入。
- 用户提供观点并要求多平台发帖时：立即加载 `.agents/skills/viewpoint-to-posts/SKILL.md` 按流程执行，不自行另起写法。

## 目录约定

- `docs/templates/`：六个平台模板与通用底稿，只放模板，不放生成稿。
- `posts/drafts/`：每次观点的底稿；`posts/<日期>-<主题>/`：该观点的各平台成稿；`posts/README.md`：成稿索引。
- `context/`：过程记忆；模板与成稿不写入 context/。

## 收尾自检

- 文档改动后跑 `toolbox run docs-lint`、`toolbox run doc-refs`、`toolbox run docs-word-scan`。
- 成稿核对：观点一致、无占位符、底稿标注不发布的内容未进入发帖稿、`posts/README.md` 链接存在。
