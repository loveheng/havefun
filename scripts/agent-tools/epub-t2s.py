#!/usr/bin/env python3
"""EPUB 繁转简（book-t2s epic）：解包 → 全文 tw2sp 转换 → 扫描残留繁体字 → 重打包。
用法:
  抽样: python3 epub-t2s.py <in.epub> <out.epub> --sample N   只转第 N 个文档并报告残留
  全量: python3 epub-t2s.py <in.epub> <out.epub>              转全部文档并重打包
  校验: python3 epub-t2s.py <in.epub> --verify <out.epub> --report <清单.md>
      原文与成稿逐段对齐，凡转换器做过选择的位置（一简对多繁）标 ⚠，导出校对清单。
转换整个文件内容是安全的: OpenCC 只改 CJK 字符, ASCII 标签名/属性名不受影响。
"""
import sys, zipfile, shutil, tempfile, os, re, difflib
from opencc import OpenCC

cc = OpenCC('tw2sp')
s2t = OpenCC('s2t')

def plain_of(z, name):
    return re.sub(r'<[^>]+>', '', z.read(name).decode('utf-8'))

def verify(orig_epub, conv_epub, report_path):
    """逐段对齐原文与成稿，导出转换器做过选择的差异点清单"""
    rows = []
    ambiguous = 0
    with zipfile.ZipFile(orig_epub) as zo, zipfile.ZipFile(conv_epub) as zc:
        names = sorted(n for n in zo.namelist() if n.endswith(('.xhtml', '.html')))
        for n in names:
            orig = plain_of(zo, n)
            conv = plain_of(zc, n)
            for para in orig.split('\n'):
                pass
            # 逐段 diff（按句号/换行分段，控制 SequenceMatcher 规模）
            op = re.split(r'(?<=[。！？\n])', orig)
            cp = re.split(r'(?<=[。！？\n])', conv)
            if len(op) != len(cp):
                sm = difflib.SequenceMatcher(None, orig, conv, autojunk=False)
                ops = [(a, b, c, d) for tag, a, b, c, d in sm.get_opcodes() if tag != 'equal']
                seg_o, seg_c = orig, conv
            else:
                seg_o, seg_c, ops = '', '', []
                for so, sc in zip(op, cp):
                    sm = difflib.SequenceMatcher(None, so, sc, autojunk=False)
                    for tag, a, b, c, d in sm.get_opcodes():
                        if tag != 'equal':
                            ops.append((a, b, c, d))
                            seg_o, seg_c = so, sc
                if not ops:
                    continue
            for a, b, c, d in ops[:200]:
                o_frag, c_frag = seg_o[a:b], seg_c[c:d]
                ctx = seg_o[max(0, a-15):b+15].strip()
                # 高危判定: 成稿字回转繁体后回不到原字 → 转换器做了消歧选择
                flag = '⚠' if s2t.convert(c_frag) != o_frag.replace('\n', '') else ' '
                if flag == '⚠':
                    ambiguous += 1
                rows.append((flag, n.split('/')[-1], ctx, o_frag, c_frag))
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(f"# 校对清单：{os.path.basename(orig_epub)}\n\n"
                f"差异点 {len(rows)} 处，其中高危（一简对多繁消歧选择）{ambiguous} 处。\n\n"
                f"| ⚠ | 文件 | 上下文 | 原文 | 成稿 |\n|---|---|---|---|---|\n")
        for flag, fn, ctx, o, c in rows:
            f.write(f"| {flag} | {fn} | {ctx} | {o} | {c} |\n")
    print(f"verify: {len(rows)} diffs, {ambiguous} ambiguous → {report_path}")

def load_tsv(path, default_tier=0):
    """加载 TSV 对照表：源<TAB>目标[<TAB>层级]，# 开头为注释，返回 [(tier, src, dst)]"""
    pairs = []
    if not os.path.exists(path):
        return pairs
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                parts = line.split('\t')
                o, t = parts[0], parts[1]
                tier = int(parts[2]) if len(parts) > 2 else default_tier
                pairs.append((tier, o, t))
    return pairs

# 竖引号按 「→" 」→" 『→' 』→' 独立替换即可正确配对（『』嵌于「」内）
PUNCT = [('「', '“'), ('」', '”'), ('『', '‘'), ('』', '’'), ('．', '·')]

def post_process(src, dst, glossary_dir, book=None, review_out=None):
    """后处理已转换的 EPUB：T0/T1 词表替换 + 标点规范化；T2 只导出复核清单不替换"""
    pairs = []
    for fn in ('tier0-通用.tsv', 'tier1-通用.tsv', 'tier2-通用.tsv'):
        d = int(fn[4])  # 文件名 tier<N>-… → 默认层级
        pairs += load_tsv(os.path.join(glossary_dir, fn), default_tier=d)
    if book:
        pairs += load_tsv(os.path.join(glossary_dir, 'books', book + '.tsv'))
    auto = [(o, t) for tier, o, t in pairs if tier <= 1]
    review = [(o, t) for tier, o, t in pairs if tier == 2]
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(src) as z:
        z.extractall(tmp)
    hits, t2_hits = {}, []
    for root, _, files in os.walk(tmp):
        for f in files:
            if not f.endswith(('.xhtml', '.html', '.opf', '.ncx')):
                continue
            p = os.path.join(root, f)
            with open(p, encoding='utf-8') as fh:
                text = fh.read()
            for o, t in auto + PUNCT:
                n = text.count(o)
                if n:
                    text = text.replace(o, t)
                    hits[o + '→' + t] = hits.get(o + '→' + t, 0) + n
            for o, t in review:
                for m in re.finditer(re.escape(o), text):
                    t2_hits.append((os.path.basename(f), o, t, text[max(0, m.start()-20):m.end()+20].strip()))
            with open(p, 'w', encoding='utf-8') as fh:
                fh.write(text)
    with zipfile.ZipFile(dst, 'w') as z:
        z.write(os.path.join(tmp, 'mimetype'), 'mimetype', compress_type=zipfile.ZIP_STORED)
        for root, _, files in os.walk(tmp):
            for f in files:
                p = os.path.join(root, f)
                arc = os.path.relpath(p, tmp)
                if arc != 'mimetype':
                    z.write(p, arc)
    shutil.rmtree(tmp)
    print(f"post: {dst}")
    for k in sorted(hits, key=lambda x: -hits[x]):
        print(f"  {k} ×{hits[k]}")
    if t2_hits:
        out = review_out or dst.rsplit('.epub', 1)[0] + '-T2复核.md'
        with open(out, 'w', encoding='utf-8') as f:
            f.write(f"# T2 歧义项复核清单（未自动替换，共 {len(t2_hits)} 处）\n\n"
                    "| 文件 | 词条 | 建议目标 | 上下文 |\n|---|---|---|---|\n")
            for fn, o, t, ctx in t2_hits:
                f.write(f"| {fn} | {o} | {t} | {ctx} |\n")
        print(f"T2 复核清单: {out} ({len(t2_hits)} 处)")

# 音译名常用字：出现即加计（台湾音译名的典型用字）
TRANSLIT_CHARS = set('斯特克爾尔顿姆亚巴兰纳德里莫格马奇贝索迪杜菲ars')

def discover(src, glossary_dir, book=None, top=80, min_freq=3):
    """候选挖掘：高频 CJK n-gram → 疑似台湾译名/专名，产出随书词表草稿"""
    import collections
    known = set()
    for fn in ('tier0-通用.tsv', 'tier1-通用.tsv', 'tier2-通用.tsv'):
        for _, o, _t in load_tsv(os.path.join(glossary_dir, fn), 0):
            known.add(o)
    if book:
        for _, o, _t in load_tsv(os.path.join(glossary_dir, 'books', book + '.tsv'), 0):
            known.add(o)
    with zipfile.ZipFile(src) as z:
        text = ''.join(re.sub(r'<[^>]+>', '', z.read(n).decode('utf-8'))
                       for n in z.namelist() if n.endswith(('.xhtml', '.html')))
    # 逐段切 CJK 连续串，滑窗计数 2~4 gram
    counts = {n: collections.Counter() for n in (2, 3, 4)}
    for run in re.findall(r'[\u4e00-\u9fff]{2,}', text):
        for n in (2, 3, 4):
            for i in range(len(run) - n + 1):
                counts[n][run[i:i + n]] += 1
    # 从长到短做"最长覆盖"过滤：是已保留更长词的子串则丢弃
    kept = []
    for n in (4, 3, 2):
        for g, f in counts[n].items():
            if f < min_freq:
                continue
            if any(g in k for k in kept if len(k) > n):
                continue
            kept.append(g)
    # 打分与排序
    scored = []
    for g in kept:
        if g in known:
            continue
        f = counts[len(g)][g]
        score = f + sum(10 for ch in g if ch in TRANSLIT_CHARS)
        # 介词后出现的词更像主语/地名
        for prep in ('在', '从', '与', '和', '及', '由', '向'):
            if prep + g in text:
                score += 5
                break
        ctx = text.find(g)
        scored.append((score, f, g, text[max(0, ctx-12):ctx+len(g)+12]))
    scored.sort(reverse=True)
    out = os.path.join(glossary_dir, 'books', (book or '未命名') + '-候选草稿.md')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(f"# 随书词表候选草稿：{book or '未命名'}（{len(scored)} 条，目标列留空待确认）\n\n"
                "| 频次 | 候选词 | 简体形态 | 上下文 | 建议目标 |\n|---|---|---|---|---|\n")
        for _, fq, g, ctx in scored[:top]:
            f.write(f"| {fq} | {g} | {cc.convert(g)} | …{ctx}… |  |\n")
    print(f"discover: {min(len(scored), top)}/{len(scored)} candidates → {out}")

def check(glossary_dir):
    """词表一致性校验：TSV 格式 / 随书表与通用表重复 / 跨书重复提示升层"""
    problems = []
    tiers = {}
    books = {}
    tfiles = sorted(f for f in os.listdir(glossary_dir) if f.startswith('tier') and f.endswith('.tsv'))
    for fn in tfiles:
        path = os.path.join(glossary_dir, fn)
        with open(path, encoding='utf-8') as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split('\t')
                if len(parts) < 2:
                    problems.append(f"格式: {fn}:{i} 列数不足")
                    continue
                if len(parts) > 3 or (len(parts) == 3 and parts[2] not in ('0', '1', '2')):
                    problems.append(f"格式: {fn}:{i} 层级值非法: {parts[-1]}")
                tiers.setdefault((parts[0], fn), i)
    bdir = os.path.join(glossary_dir, 'books')
    for fn in sorted(os.listdir(bdir)):
        if not fn.endswith('.tsv'):
            continue
        with open(os.path.join(bdir, fn), encoding='utf-8') as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split('\t')
                if len(parts) < 2:
                    problems.append(f"格式: books/{fn}:{i} 列数不足")
                    continue
                books.setdefault((parts[0], fn), i)
    # 随书表 vs 通用表重复
    tier_srcs = {o for o, _ in tiers}
    for (o, fn), _ in books.items():
        if o in tier_srcs:
            problems.append(f"重复: books/{fn} 的「{o}」已在通用表，可清理")
    # 跨书重复 → 升层提示
    by_src = {}
    for (o, fn), _ in books.items():
        by_src.setdefault(o, []).append(fn.replace('.tsv', ''))
    for o, fns in by_src.items():
        if len(fns) > 1:
            problems.append(f"升层: 「{o}」出现在 {len(fns)} 本书（{', '.join(fns)}），建议移入 tier0")
    if problems:
        for p in problems:
            print("⚠", p)
        print(f"check: {len(problems)} 项待处理")
        return 1
    print("check: 词表一致性通过")
    return 0

def residual_trad(text):
    """统计文本中残留繁体字（在 tw2sp 下仍会被转换的字）"""
    res = {}
    for ch in set(text):
        if '\u4e00' <= ch <= '\u9fff' and cc.convert(ch) != ch:
            res[ch] = text.count(ch)
    return res

def main():
    if '--check' in sys.argv:
        gdir = sys.argv[sys.argv.index('--glossary-dir') + 1] if '--glossary-dir' in sys.argv else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'glossaries', 't2s')
        sys.exit(check(gdir))
    if '--discover' in sys.argv:
        di = sys.argv.index('--discover')
        gdir = sys.argv[sys.argv.index('--glossary-dir') + 1] if '--glossary-dir' in sys.argv else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'glossaries', 't2s')
        book = sys.argv[sys.argv.index('--book') + 1] if '--book' in sys.argv else None
        min_freq = int(sys.argv[sys.argv.index('--min-freq') + 1]) if '--min-freq' in sys.argv else 3
        discover(sys.argv[1], gdir, book, min_freq=min_freq)
        return
    if '--post' in sys.argv:
        pi = sys.argv.index('--post')
        dst = sys.argv[pi + 1]
        gdir = sys.argv[sys.argv.index('--glossary-dir') + 1] if '--glossary-dir' in sys.argv else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'glossaries', 't2s')
        book = sys.argv[sys.argv.index('--book') + 1] if '--book' in sys.argv else None
        t2r = sys.argv[sys.argv.index('--tier2-report') + 1] if '--tier2-report' in sys.argv else None
        post_process(sys.argv[1], dst, gdir, book, t2r)
        return
    if '--verify' in sys.argv:
        vi = sys.argv.index('--verify')
        conv = sys.argv[vi + 1]
        report = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else conv.rsplit('.epub', 1)[0] + '-校对清单.md'
        verify(sys.argv[1], conv, report)
        return
    src, dst = sys.argv[1], sys.argv[2]
    sample = None
    if '--sample' in sys.argv:
        sample = int(sys.argv[sys.argv.index('--sample') + 1])
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(src) as z:
        z.extractall(tmp)
    roots = []
    for root, _, files in os.walk(tmp):
        for f in files:
            if f.endswith(('.xhtml', '.html', '.opf', '.ncx')):
                roots.append(os.path.join(root, f))
    roots.sort()
    targets = roots if sample is None else [roots[sample]]
    total_res = {}
    for p in targets:
        with open(p, encoding='utf-8') as fh:
            content = fh.read()
        out = cc.convert(content)
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write(out)
        if sample is not None:
            plain = re.sub(r'<[^>]+>', '', out)
            for k, v in residual_trad(plain).items():
                total_res[k] = total_res.get(k, 0) + v
    print(f"converted {len(targets)} files of {len(roots)} docs")
    if total_res:
        print("residual traditional chars:", sum(total_res.values()), "occurrences")
        print(sorted(total_res.items(), key=lambda x: -x[1])[:50])
    else:
        print("residual traditional chars: 0")
    if sample is None:
        # mimetype 必须第一个且不压缩
        with zipfile.ZipFile(dst, 'w') as z:
            z.write(os.path.join(tmp, 'mimetype'), 'mimetype', compress_type=zipfile.ZIP_STORED)
            for root, _, files in os.walk(tmp):
                for f in files:
                    p = os.path.join(root, f)
                    arc = os.path.relpath(p, tmp)
                    if arc != 'mimetype':
                        z.write(p, arc)
    shutil.rmtree(tmp)

if __name__ == '__main__':
    main()
