---
dev-loop: lessons
format: v1
epic: global
total-merged: 1
last-merge: 2026-12-22
---

# 项目经验总结（全局单文件）

## 正文（避坑规则 SSOT）

- [epub-t2s] 现象: 成稿复扫残留台式词在 raw 里找不到连续串，核心变内核类误转批量出现 | 根因: OpenCC tw2sp 短语表误转与漏转并存，且字符串整词替换对词中夹 HTML 标签的位置扑空 | 处置: 分级词表登记修正 + 以同书市售简体译本为准取舍术语 + 残留点杀用 `(?:<[^>]+>)*` 标签容忍正则后补跑 post | 回归: scripts/agent-tools/epub-t2s.py --check 与四本台式词终扫脚本 (Ref: opencc-tw2sp-phrase-traps)
