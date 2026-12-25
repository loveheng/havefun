#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""译文长难句机械检测：超长句/的字密集/被动式定位清单（只检测定位，不改写）

toolbox-script
format: v1
name: long-sentence-scan
summary: 译文长难句机械检测：超长句/的字密集/被动式定位清单
trigger: manual
platform: any
cat: docs
self-test: --self-test

用法:
  扫描目录:  python3 long-sentence-scan.py [--dir <zh目录>] [--para-len 300] [--max-len 120] [--de 6]
  写清单:    python3 long-sentence-scan.py --out <清单.md> [--top N]
  预览拆段:  python3 long-sentence-scan.py --split [--para-len 300]        （dry-run，不动文件）
  全书拆段:  python3 long-sentence-scan.py --split --apply [--para-len 300] （按句号拆密集段，幂等）
  预检:      python3 long-sentence-scan.py --json
  金丝雀:    python3 long-sentence-scan.py --self-test

口径（机械检测，语义改写由 AI 按清单处理，工具绝不自动拆句）:
  - 段 = 单个非空正文行（跳过 markdown 标题/引用/分隔线/表注）
  - 句段 = 段内按中文句末标点 。！？； 切分后的单位
  - PARA:     整段字数 > --para-len（默认 300，即句读密集、读来气促的超长段）
  - LONG:     单句段字数 > --max-len（默认 120）
  - DE:       单句段「的」字 >= --de（默认 6 个）
  - PASSIVE:  单句段含「被…所」或「被…」被动结构
  - 输出分两区：A 密集段（按段长降序），B 句级命中（按句长降序）；--out 写 markdown 清单
  - --split 拆段模式：把 > --para-len 的密集段按句号重组为多段（每段 <= 阈值），零改字、语义无损，
    默认 dry-run 只预览；--apply 落盘；幂等（再跑不再改动）。语义润色不在此列，见 B 区清单
  - --json 为快速预检结论（不输出清单）；任务本体由裸跑触发
"""

import argparse
import json
import os
import re
import sys

SENT_END = re.compile(r"(?<=[。！？；])")
PASSIVE = re.compile(r"被[^。！？；，]{1,12}所|被[^。！？；，]{1,8}(?:摧毁|消灭|取代|压制|击沉|打|迫|驱|豁|剥|含|视|称|认为|用于|证明|误解)")
SKIP_LINE = re.compile(r"^\s*(#|>|---|\*注|$)")


def split_sentences(line):
    """把一行正文切成 (句首偏移, 句文本)；返回该行内所有句段。"""
    out = []
    for seg in SENT_END.split(line):
        s = seg.strip()
        if s and not SKIP_LINE.match(s):
            out.append(s)
    return out


def classify(s, max_len, de_min):
    tags = []
    n = len(s)
    if n > max_len:
        tags.append("LONG")
    de = s.count("的")
    if de >= de_min:
        tags.append(f"DE:{de}")
    if PASSIVE.search(s):
        tags.append("PASSIVE")
    return tags, n


def scan_text(text, para_len, max_len, de_min):
    """返回 (密集段列表[(行号,段长,段文本)], 句级命中[(行号,标签,句长,句文本)])。"""
    paras, sents = [], []
    for lineno, line in enumerate(text.splitlines(), 1):
        para = line.strip()
        if para and not SKIP_LINE.match(para):
            if len(para) > para_len:
                paras.append((lineno, len(para), para))
        for s in split_sentences(line):
            tags, n = classify(s, max_len, de_min)
            if tags:
                sents.append((lineno, tags, n, s))
    paras.sort(key=lambda x: -x[1])
    sents.sort(key=lambda x: -x[2])
    return paras, sents


def collect_files(target):
    if os.path.isfile(target):
        return [target]
    files = []
    for root, _, names in os.walk(target):
        for nm in sorted(names):
            if nm.endswith(".md"):
                files.append(os.path.join(root, nm))
    return sorted(files)


def scan_dir(target, para_len, max_len, de_min):
    files = collect_files(target)
    paras, sents = [], []
    for f in files:
        text = open(f, encoding="utf-8").read()
        p, s = scan_text(text, para_len, max_len, de_min)
        rel = os.path.relpath(f)
        paras.extend((rel, ln, n, t) for ln, n, t in p)
        sents.extend((rel, ln, tags, n, t) for ln, tags, n, t in s)
    paras.sort(key=lambda x: -x[2])
    sents.sort(key=lambda x: -x[3])
    return files, paras, sents


def summary(files, paras, sents, para_len, max_len, de_min):
    long_n = sum(1 for h in sents if "LONG" in h[2])
    de_n = sum(1 for h in sents if any(t.startswith("DE:") for t in h[2]))
    pas_n = sum(1 for h in sents if "PASSIVE" in h[2])
    return (f"扫描 {len(files)} 文件：密集段 PARA>{para_len}: {len(paras)}；"
            f"句级 {len(sents)}（LONG>{max_len}: {long_n}，DE>={de_min}: {de_n}，PASSIVE: {pas_n}）")


def render_md(paras, sents, top):
    limit = top if top and top > 0 else 0
    p = paras[:limit] if limit else paras
    s = sents[:limit] if limit else sents
    lines = ["# 长难句定位清单", "", "按长度降序；仅检测定位，拆句润色由 AI 逐句语义处理。", "",
             "## A. 密集段（整段超长，句读密集）", ""]
    for i, (f, lineno, n, t) in enumerate(p, 1):
        lines.append(f"### A{i}. {f}:{lineno} [PARA] {n}字")
        lines.append("")
        lines.append(t)
        lines.append("")
    lines.append("## B. 句级命中（长句 / 的字密集 / 被动式）")
    lines.append("")
    for i, (f, lineno, tags, n, t) in enumerate(s, 1):
        lines.append(f"### B{i}. {f}:{lineno} [{', '.join(tags)}] {n}字")
        lines.append("")
        lines.append(t)
        lines.append("")
    return "\n".join(lines)


def split_para(para, para_len):
    """把超长段按句号重组为每段 <= para_len 的多段；零改字，返回段落列表。"""
    sents = [s for s in SENT_END.split(para) if s]
    if not sents:
        return [para]
    out, cur = [], ""
    for s in sents:
        if cur and len(cur) + len(s) > para_len:
            out.append(cur)
            cur = s
        else:
            cur += s
    if cur:
        out.append(cur)
    return out


def split_file(path, para_len, apply):
    """返回 (新增段数, 是否改动)。按行重组，保留标题/引用/空行/短段原样。"""
    lines = open(path, encoding="utf-8").read().splitlines()
    new_lines, added = [], 0
    for line in lines:
        p = line.strip()
        if p and not SKIP_LINE.match(p) and len(p) > para_len:
            parts = split_para(line, para_len)
            if len(parts) > 1:
                added += len(parts) - 1
                for part in parts:
                    new_lines.append(part)
                    new_lines.append("")
                continue
        new_lines.append(line)
    new_text = "\n".join(new_lines).rstrip("\n") + "\n"
    if apply and added:
        old_text = open(path, encoding="utf-8").read()
        if new_text != old_text:
            open(path, "w", encoding="utf-8").write(new_text)
    return added, added > 0


def self_test():
    good = "战争受技术影响。这是前提。"
    bad = ("战争受技术影响" + "的" * 8 + "，并且" + "被" + "敌人" * 3 + "所" + "压制" * 40 + "。")
    gt, gn = classify(good, 30, 6)
    bt, bn = classify(bad, 30, 6)
    p_bad, _ = scan_text(bad + bad, 50, 30, 6)
    p_good, _ = scan_text(good, 50, 30, 6)
    caught = ("LONG" in bt and any(t.startswith("DE:") for t in bt) and "PASSIVE" in bt
              and not gt and gn <= 30 and len(p_bad) == 1 and not p_good)
    # 拆段金丝雀：零改字 + 幂等 + 拆后每段 <= 阈值
    sample = "甲" * 40 + "。" + "乙" * 40 + "。" + "丙" * 40 + "。"
    parts = split_para(sample, 50)
    lossless = "".join(parts) == sample and all(len(x) <= 50 for x in parts) and len(parts) == 3
    idem = split_para("".join(parts), 50) == parts
    if not caught or not lossless or not idem:
        print("self-test: FAIL 探测或拆段未通过（区分/零改字/幂等）")
        return 2
    print("self-test: OK（好样本 0 命中；坏样本 PARA/LONG/DE/PASSIVE 全命中；拆段零改字且幂等）")
    return 0


def main():
    ap = argparse.ArgumentParser(description="译文长难句机械检测：密集段/长句/的字密集/被动式定位清单")
    ap.add_argument("--dir", default="books/work/technology-and-war/zh", help="译文目录或单文件")
    ap.add_argument("--para-len", type=int, default=300, help="PARA 阈值（整段字数）")
    ap.add_argument("--max-len", type=int, default=120, help="LONG 阈值（单句字数）")
    ap.add_argument("--de", type=int, default=6, help="DE 阈值（单句「的」字数）")
    ap.add_argument("--top", type=int, default=0, help="仅列出前 N 项（0=全部）")
    ap.add_argument("--out", help="写 markdown 清单到指定文件")
    ap.add_argument("--split", action="store_true", help="拆段模式：把密集段按句号拆成多段（默认 dry-run）")
    ap.add_argument("--apply", action="store_true", help="配合 --split 落盘；否则仅预览")
    ap.add_argument("--json", action="store_true", help="输出契约 JSON 结论（不输出清单）")
    ap.add_argument("--self-test", action="store_true", help="金丝雀自检")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(self_test())

    if not os.path.exists(args.dir):
        msg = f"目标不存在: {args.dir}"
        remedy = "remedy: 用 --dir 指定存在的译文目录或单文件"
        if args.json:
            print(json.dumps({"status": "FAIL", "severity": "error",
                              "message": msg, "remedy": remedy}, ensure_ascii=False))
        else:
            print("✗ " + msg + "\n  " + remedy)
        sys.exit(1)

    if args.split:
        files = collect_files(args.dir)
        total, changed = 0, 0
        for f in files:
            a, ch = split_file(f, args.para_len, args.apply)
            total += a
            changed += 1 if ch else 0
        verb = "已拆段" if args.apply else "[dry-run] 将拆段"
        print(f"{verb}: {changed}/{len(files)} 文件，新增 {total} 个段落（每段 <= {args.para_len}字，零改字）")
        if not args.apply and total:
            print("确认无误后加 --apply 落盘")
        sys.exit(0)

    files, paras, sents = scan_dir(args.dir, args.para_len, args.max_len, args.de)
    msg = summary(files, paras, sents, args.para_len, args.max_len, args.de)

    if args.json:
        print(json.dumps({"status": "OK", "severity": "info", "message": msg}, ensure_ascii=False))
        sys.exit(0)

    if args.out:
        open(args.out, "w", encoding="utf-8").write(render_md(paras, sents, args.top))
        print(msg)
        print("清单已写入: " + args.out)
    else:
        print(msg)
        show = args.top if args.top and args.top > 0 else 15
        print("— A 密集段 —")
        for f, lineno, n, t in paras[:show]:
            print(f"  {f}:{lineno} [PARA] {n}字  {t[:60]}…")
        print("— B 句级（前 15）—")
        for f, lineno, tags, n, t in sents[:15]:
            print(f"  {f}:{lineno} [{'/'.join(tags)}] {n}字  {t[:60]}…")
        if len(paras) + len(sents) > show * 2:
            print("… 完整清单用 --out 导出")
    sys.exit(0)


if __name__ == "__main__":
    main()
