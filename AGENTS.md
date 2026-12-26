# AGENTS.md（个人内容创作分支）

> 当前分支 `social-media-posts` 承载三条个人内容创作流——观点转多平台发帖、繁体书转简体、英文书翻简体，与校乐趣产品需求无关。仓库历史里的校乐趣资料不在本分支工作流内。

## 会话初始化（新窗口开场执行一次）

- 开场含「继续/开工/初始化」或首次指令时：跑 `toolbox run panel`（无 toolbox 或无 panel 工具时跳过）→ 读 `context/CURRENT` → 绑定 epic 的 `memory.md` 断点 → 输出会话绑定卡 → 按断点开工或等指令。
- CURRENT 缺失/none → 列 `context/epics/` 候选请用户选，严禁自选开工；无 context/ → 提示走 dev-init 接入。
- 用户提供观点并要求多平台发帖时：立即加载 `.agents/skills/viewpoint-to-posts/SKILL.md` 按流程执行，不自行另起写法。
- 用户提供英文原版 EPUB 要求翻译成中文时：立即加载 `.agents/skills/en2zh-workflow/SKILL.md` 按流程执行（繁体书走 `t2s-workflow`，不混用）。
- 用户提供繁体中文 EPUB 要求转成简体中文时：立即加载 `.agents/skills/t2s-workflow/SKILL.md` 按流程执行（英文书走 `en2zh-workflow`，不混用）。

## 目录约定

- `docs/templates/`：六个平台各一个目录（`default.md` 为默认模板，同目录可放其他版本）与通用底稿，只放模板，不放生成稿。
- `docs/<epic名>/`：与该 epic 同名对应的文档目录（底子文档、原始资料、决策日志）；`posts/<epic名>/`：与该 epic 同名对应的发帖资产目录（`底稿.md` + 各平台子目录 `<platform>/{成稿.md,预览/NN-日期-模板.md}`），归档后保留为只读成稿库；`posts/README.md`：成稿索引（分组标题 `<YYYY-MM-DD>-<主题>（<epic名>）`，日期倒序）。
- `books/`：书流目录，分工与新增/已译状态见 `books/README.md`（唯一事实源）——`sources/` 源本（含 `reference/` 市售对照基准）、`work/<书或slug>/` 每本书中间过程数据（一本书一个目录）、`simplified/` 最终成稿；`glossaries/`：词表公用池（跨书公用，不随单本书目录；分层与升层规则见 `glossaries/README.md`）。
- `context/`：过程记忆；模板与成稿不写入 context/。

## epic 约定

- 发帖流「一观点一 epic」：新建临时短周期 epic（`kind: temp`，`mount-init --temp` / `--mark-temp`），收尾走 `devlog archive`（归档即终态，不 reopen）；`posts/<epic名>/` 保留为只读成稿库。
- 发帖流「体系底座常驻 epic」：`posts`（`context/epics/posts/` + `docs/posts/posts.md`）承载六平台模板域、流程 skill 与 `posts/README.md` 索引体系，不对应单条观点，不走 `devlog archive`；与「一观点一 epic」分工。
- 书流「共用常驻 epic」：繁体书转简体（`t2s-workflow`）与英文书翻简体（`en2zh-workflow`）共用正式常驻 epic `book-t2s`（`context/epics/book-t2s/` + `docs/book-t2s/book-t2s.md`），承载跨书管线共识、词表升层与决策日志；完工刷新断点待下一本，不走 `devlog archive`。
- `misc` 为常驻散修兜底。

## skill 索引

- 规范见 `.agents/skills/xiaolequ0825-index/SKILL.md`（只定格式与落点，不枚举）；真实索引数据在 `docs/skills/README.md`。
- 新增、改名或删除 skill 后同步更新 `docs/skills/README.md` 对应行。

## 收尾自检

- 文档改动后跑 `toolbox run docs-lint`、`toolbox run doc-refs`、`toolbox run docs-word-scan`。
- 成稿核对：跑 `toolbox run post-check` 过机械项（成稿头四行、预览头七行与序号、来源与模板路径、占位符、索引格式与断链、字词）；观点一致与底稿标注不发布的内容未进入发帖稿仍人工核对。
