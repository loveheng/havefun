# AGENTS.md（观点转多平台发帖分支）

> 当前分支 `social-media-posts` 用于个人观点转各平台发帖，与校乐趣产品需求无关。仓库历史里的校乐趣资料不在本分支工作流内。

## 会话初始化（新窗口开场执行一次）

- 开场含「继续/开工/初始化」或首次指令时：跑 `toolbox run panel`（无 toolbox 或无 panel 工具时跳过）→ 读 `context/CURRENT` → 绑定 epic 的 `memory.md` 断点 → 输出会话绑定卡 → 按断点开工或等指令。
- CURRENT 缺失/none → 列 `context/epics/` 候选请用户选，严禁自选开工；无 context/ → 提示走 dev-init 接入。
- 用户提供观点并要求多平台发帖时：立即加载 `.agents/skills/viewpoint-to-posts/SKILL.md` 按流程执行，不自行另起写法。

## 目录约定

- `docs/templates/`：六个平台各一个目录（`default.md` 为默认模板，同目录可放其他版本）与通用底稿，只放模板，不放生成稿。
- `docs/<epic名>/`：与该 epic 同名对应的文档目录（底子文档、原始资料、决策日志）；`posts/<epic名>/`：与该 epic 同名对应的发帖资产目录（`底稿.md` + 各平台 `<platform>.md`），归档后保留为只读成稿库；`posts/README.md`：成稿索引（分组标题 `<YYYY-MM-DD>-<主题>（<epic名>）`，日期倒序）。
- `context/`：过程记忆；模板与成稿不写入 context/。

## epic 约定

- 本项目下建立的 epic 均为临时短周期 epic（`kind: temp`）：新建用 `mount-init --temp` / `--mark-temp` 标记，收尾走 `devlog archive`（归档即终态，不 reopen）；`misc` 仍为常驻散修兜底。

## skill 索引

- 项目 skill 池见 `.agents/skills/README.md`；新增或修改 skill 后同步更新该索引表。

## 收尾自检

- 文档改动后跑 `toolbox run docs-lint`、`toolbox run doc-refs`、`toolbox run docs-word-scan`。
- 成稿核对：跑 `toolbox run post-check` 过机械项（头四行、来源与模板路径、占位符、索引格式与断链、字词）；观点一致与底稿标注不发布的内容未进入发帖稿仍人工核对。
