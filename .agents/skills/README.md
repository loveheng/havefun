# 项目 Skill 索引

本目录是 project-local skill 池，随仓库版本化；跨项目通用机制在全局池（`~/.agents/skills/`）。

| Skill | 用途 | 触发 |
| --- | --- | --- |
| [viewpoint-to-posts](viewpoint-to-posts/SKILL.md) | 观点转多平台发帖：平台选择 → 底稿/预览 → 字词语法语调核对 → 用户审核 → 落盘 → 发布流程 → 索引维护 | 用户给出观点并要求发各平台 / 指定平台 |
| [xiaolequ0825-docs](xiaolequ0825-docs/SKILL.md) | 本仓 docs/ 域路由、lint 命令与操作纪律（规范机制指针 docs-spec） | 新增/修改/移动/废弃文档前 |

维护：新增 skill 时在此登记一行（名称 / 用途 / 触发），并保持该 skill 的 `description` 与表中用途一致。
