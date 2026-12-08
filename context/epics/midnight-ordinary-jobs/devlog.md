---
dev-loop: devlog
format: v1
epic: midnight-ordinary-jobs
total-merged: 2
last-merge: 2026-12-08
---
- [2026-12-08] [变更]: skill init 存量对账：修 misc/posts 断点章节格式、归并 midnight-ordinary-jobs devlog、建 xiaolequ0825-docs skill 与白名单骨架、修 skill 路径锚点、补 posts 同名底子文档与挂载行
- [2026-12-08] [验证]: toolbox run ctx-audit --init → exit 0 机械项 A-J 全✓；docs-lint/doc-refs/docs-word-scan/skill-verify --json 全过；breakpoint check 三 epic 均恰 1 条
- [2026-12-08] [变更]: 按评估结果补流程三缺口：命名映射规则、epic 收尾归档步骤、posts/README.md 索引条目固定格式
- [2026-12-08] [验证]: grep -n '命名约定\|epic 收尾\|索引条目格式' .agents/skills/viewpoint-to-posts/SKILL.md → 命中；skill-verify 19✓/0⚠；ctx-audit --init exit 0；docs 三项全过
- [2026-12-08] [变更]: 按用户口径把 docs/templates 六平台模板改为按目录组织：每平台一目录，default.md 为默认模板可并列其他版本；同步 skill/docs 索引/目录约定
- [2026-12-08] [验证]: find docs/templates -type f → 六平台各 default.md；skill-verify 18✓/0⚠；ctx-audit --init exit 0；docs 三项全过
