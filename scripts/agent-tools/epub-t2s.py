#!/usr/bin/env python3
"""EPUB 繁转简（book-t2s epic）：解包 → 全文 tw2sp 转换 → 扫描残留繁体字 → 重打包。
用法:
  抽样: python3 epub-t2s.py <in.epub> <out.epub> --sample N   只转第 N 个文档并报告残留
  全量: python3 epub-t2s.py <in.epub> <out.epub>              转全部文档并重打包
  校验: python3 epub-t2s.py <in.epub> --verify <out.epub> --report <清单.md>
      原文与成稿逐段对齐，凡转换器做过选择的位置（一简对多繁）标 ⚠，导出校对清单。
转换整个文件内容是安全的: OpenCC 只改 CJK 字符, ASCII 标签名/属性名不受影响。
"""
import sys, zipfile, shutil, tempfile, os, re, difflib, argparse
from opencc import OpenCC

cc = OpenCC('tw2sp')
rev = OpenCC('s2t')  # 用于残留判定: 简体字经 s2t 后仍回到自身 → 已是简体/共用
s2t = OpenCC('s2t')
t2s = OpenCC('t2s')  # 语义级比较: 异体字(爲/爲)折叠为同一简体, 用字选择(著/着)保留差异

def plain_of(z, name):
    return re.sub(r'<[^>]+>', '', z.read(name).decode('utf-8'))

def _is_drift(o_frag, c_frag):
    """对齐漂移伪影判定：任一侧无 CJK（纯标点/空格/空串），或 CJK 字符多重集相同（纯错位）"""
    def cjk(s):
        return sorted(ch for ch in s if '\u4e00' <= ch <= '\u9fff')
    if not cjk(o_frag) or not cjk(c_frag):
        return True
    if o_frag != c_frag and cjk(o_frag) == cjk(c_frag):
        return True
    return False

def verify(orig_epub, conv_epub, report_path, glossary_dir=None):
    """原文与成稿逐句对齐，导出待复核差异清单（滤对齐伪影与词表已解释项）"""
    rows = []
    ambiguous = 0
    known = []
    if glossary_dir and os.path.isdir(glossary_dir):
        for fn in ('tier0-通用.tsv', 'tier1-通用.tsv', 'tier2-通用.tsv'):
            known += [(o, t) for _, o, t in load_tsv(os.path.join(glossary_dir, fn), 0)]
        bdir = os.path.join(glossary_dir, 'books')
        if os.path.isdir(bdir):
            for fn in os.listdir(bdir):
                if fn.endswith('.tsv'):
                    known += [(o, t) for _, o, t in load_tsv(os.path.join(bdir, fn), 0)]
    def explained(o_frag, c_frag):
        """该差异是否只是某个已知词表替换的局部切片（碎片与词条任一方向包含即算）"""
        for s, d in known:
            # 碎片可能来自繁体原文 → 用 s2t 取源的繁体形态一起比对
            s_trad = s2t.convert(s)
            if (s in o_frag or o_frag in s or o_frag in s_trad) and (d in c_frag or c_frag in d):
                return True
        return False
    with zipfile.ZipFile(orig_epub) as zo, zipfile.ZipFile(conv_epub) as zc:
        names = sorted(n for n in zo.namelist() if n.endswith(('.xhtml', '.html')))
        for n in names:
            orig = plain_of(zo, n)
            conv = plain_of(zc, n)
            op = re.split(r'(?<=[。！？\n])', orig)
            cp = re.split(r'(?<=[。！？\n])', conv)
            # 句数不一致（跨句改写）时退化为整文件 diff，其余逐句对齐
            pairs = [(orig, conv)] if len(op) != len(cp) else list(zip(op, cp))
            for so, sc in pairs:
                sm = difflib.SequenceMatcher(None, so, sc, autojunk=False)
                for tag, a, b, c, d in sm.get_opcodes():
                    if tag == 'equal':
                        continue
                    o_frag, c_frag = so[a:b], sc[c:d]
                    if _is_drift(o_frag, c_frag):
                        continue
                    if explained(o_frag, c_frag):
                        continue
                    ctx = so[max(0, a-15):b+15].strip()
                    # 语义级判定: 只比 CJK 部分——标点/异体字差异不算复核项,
                    # 真正的用字选择(著→着)与漏网译名(克罗埃西亚)仍会标出
                    o_cjk = ''.join(ch for ch in o_frag if '\u4e00' <= ch <= '\u9fff')
                    c_cjk = ''.join(ch for ch in c_frag if '\u4e00' <= ch <= '\u9fff')
                    if t2s.convert(o_cjk) == t2s.convert(c_cjk):
                        continue  # 机械转换/标点差异, 无需复核
                    ambiguous += 1
                    rows.append(('⚠', n.split('/')[-1], ctx, o_frag, c_frag))
    with open(report_path, 'w', encoding='utf-8') as f:
        # 按词对聚合: 同一(原文→成稿)模式只留一条, 附频次与最多 2 个代表上下文
        groups = {}
        for flag, fn, ctx, o, c in rows:
            g = groups.setdefault((o, c), {'n': 0, 'files': set(), 'ctx': []})
            g['n'] += 1
            g['files'].add(fn)
            if len(g['ctx']) < 2:
                g['ctx'].append(ctx)
        f.write(f"# 校对清单：{os.path.basename(orig_epub)}\n\n"
                f"待复核 {len(rows)} 处，聚合为 {len(groups)} 种模式（一简对多繁消歧选择，"
                f"已滤机械转换/对齐伪影/词表已解释项），按频次降序。\n\n"
                f"| 频次 | 原文 | 成稿 | 涉及文件 | 上下文示例 |\n|---|---|---|---|---|\n")
        for (o, c), g in sorted(groups.items(), key=lambda x: -x[1]['n']):
            files = ','.join(sorted(g['files'])[:3])
            f.write(f"| {g['n']} | {o} | {c} | {files} | {' ┃ '.join(g['ctx'])} |\n")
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

def meta_check(epub):
    """检查 OPF 元数据（dc:title/dc:creator）与文件名中的繁体残留"""
    import xml.etree.ElementTree as ET
    resid = lambda s: ''.join(ch for ch in s if '\u4e00' <= ch <= '\u9fff' and cc.convert(ch) != ch)
    problems = []
    with zipfile.ZipFile(epub) as z:
        opfs = [n for n in z.namelist() if n.endswith('.opf')]
        for n in opfs:
            root = ET.fromstring(z.read(n))
            ns = {'dc': 'http://purl.org/dc/elements/1.1/'}
            for tag in ('title', 'creator'):
                for el in root.findall('.//dc:' + tag, ns):
                    t = (el.text or '').strip()
                    if resid(t):
                        problems.append(f"{n} <dc:{tag}>: 「{t}」繁体残留: {resid(t)}")
    fname = os.path.basename(epub)
    if resid(fname):
        problems.append(f"文件名「{fname}」繁体残留: {resid(fname)}")
    if problems:
        for p in problems:
            print("⚠", p)
        print(f"meta: {len(problems)} 项待处理")
        return 1
    print(f"meta: {os.path.basename(epub)} 元数据与文件名无繁体残留")
    return 0

def residual_trad(text):
    """统计文本中残留繁体字（在 tw2sp 下仍会被转换的字）"""
    res = {}
    for ch in set(text):
        if '\u4e00' <= ch <= '\u9fff' and cc.convert(ch) != ch:
            res[ch] = text.count(ch)
    return res

DEFAULT_GLOSSARY_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'glossaries', 't2s')

def main(argv=None):
    ap = argparse.ArgumentParser(description='EPUB 繁转简流水线（转换/校验/后处理/挖掘/登记检查）')
    ap.add_argument('src', nargs='?', help='输入 EPUB（check 模式不需要）')
    ap.add_argument('dst', nargs='?', help='输出 EPUB（convert/post 需要）')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--sample', type=int, metavar='N', help='convert: 只转第 N 个文档抽样')
    mode.add_argument('--verify', metavar='CONV', help='校验: 对比原文与成稿，产出校对清单')
    mode.add_argument('--post', metavar='DST', help='后处理: 词表替换 + 标点规范化')
    mode.add_argument('--discover', action='store_true', help='候选挖掘: 高频 n-gram → 随书词表草稿')
    mode.add_argument('--check', action='store_true', help='词表一致性校验')
    mode.add_argument('--meta', metavar='EPUB', help='元数据/文件名繁体残留检查')
    ap.add_argument('--report', help='verify: 校对清单输出路径')
    ap.add_argument('--glossary-dir', default=DEFAULT_GLOSSARY_DIR, help='词表目录')
    ap.add_argument('--book', help='post/discover: 随书词表名（glossaries/t2s/books/<名>.tsv）')
    ap.add_argument('--tier2-report', help='post: T2 复核清单输出路径')
    ap.add_argument('--min-freq', type=int, default=3, help='discover: 最低词频')
    a = ap.parse_args(argv)

    def need_src():
        if not a.src:
            ap.error('该模式需要输入 EPUB 路径')
    if a.check:
        return check(a.glossary_dir)
    if a.meta:
        return meta_check(a.meta)
    need_src()
    if a.verify:
        report = a.report or (a.verify.rsplit('.epub', 1)[0] + '-校对清单.md')
        return verify(a.src, a.verify, report, a.glossary_dir)
    if a.post:
        return post_process(a.src, a.post, a.glossary_dir, a.book, a.tier2_report)
    if a.discover:
        return discover(a.src, a.glossary_dir, a.book, min_freq=a.min_freq)
    # 默认: 全量/抽样转换
    if not a.dst:
        ap.error('转换模式需要输出 EPUB 路径')
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(a.src) as z:
        z.extractall(tmp)
    roots = []
    for root, _, files in os.walk(tmp):
        for f in files:
            if f.endswith(('.xhtml', '.html', '.opf', '.ncx')):
                roots.append(os.path.join(root, f))
    roots.sort()
    targets = roots if a.sample is None else [roots[a.sample]]
    total_res = {}
    for p in targets:
        with open(p, encoding='utf-8') as fh:
            content = fh.read()
        out = cc.convert(content)
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write(out)
        if a.sample is not None:
            plain = re.sub(r'<[^>]+>', '', out)
            for k, v in residual_trad(plain).items():
                total_res[k] = total_res.get(k, 0) + v
    print(f"converted {len(targets)} files of {len(roots)} docs")
    if total_res:
        print("residual traditional chars:", sum(total_res.values()), "occurrences")
        print(sorted(total_res.items(), key=lambda x: -x[1])[:50])
    else:
        print("residual traditional chars: 0")
    if a.sample is None:
        # mimetype 必须第一个且不压缩
        with zipfile.ZipFile(a.dst, 'w') as z:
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
