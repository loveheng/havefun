#!/usr/bin/env python3
"""book-en2zh.py — EPUB 英文→中文翻译流水线（book-t2s epic 英书支线）

toolbox-script
format: v1
name: book-en2zh
summary: 英文 EPUB 拆章提取 / 译文组装回打包 / 覆盖与术语机检
trigger: manual
platform: any
cat: docs

用法（裸跑执行任务本体；--json 只出预检结论不执行任务）:
  拆章:  python3 book-en2zh.py <in.epub> --work <dir>                        提取原文纯文本+manifest
  组装:  python3 book-en2zh.py <in.epub> --work <dir> --assemble --out <x.epub>  译文 md 重打包 epub
  机检:  python3 book-en2zh.py <in.epub> --work <dir> --check [--terms <tsv[,tsv...]>]  覆盖/英文残留/术语命中
  预检:  python3 book-en2zh.py <in.epub> --work <dir> --json                 JSON 预检结论（不执行任务）

约定:
  - 拆章产出 <work>/manifest.json + <work>/src/NN-<slug>.txt + <work>/meta.json + meta-zh.json 模板
  - 译文写在 <work>/zh/NN-<slug>.md（有限 Markdown），并在 manifest 置该章 status=done
  - 组装只收 done 章节，出书名等元数据读 <work>/meta-zh.json
  - 术语表 TSV 两列：英文源词<TAB>中文目标（# 注释）；--terms 支持逗号分隔多表，后者覆盖前者（随书表在后）
  - 机检口径（自读/草稿级）：章节覆盖 / 连续≥4 英文词疑似漏翻 / 高频术语在译文零命中
"""
import argparse, html, json, os, re, shutil, sys, tempfile, uuid
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from zipfile import ZipFile, ZipInfo, ZIP_STORED

NS_DC = 'http://purl.org/dc/elements/1.1/'
BLOCK_TAGS = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote'}


class BlockParser(HTMLParser):
    """把 XHTML 正文收成有限 Markdown：标题/列表/引用/段落，em→*…*，img→[图]"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self._buf, self._tag, self._skip = [], [], None, 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self._skip += 1
        elif tag == 'img':
            alt = dict(attrs).get('alt', '').strip()
            self._buf.append('[图' + (('：' + alt) if alt else '') + ']')
        elif tag == 'br':
            self._buf.append(' ')
        elif tag in BLOCK_TAGS and self._tag is None:
            self._flush()
            self._tag = tag
        elif tag in ('em', 'i') and self._tag is not None:
            self._buf.append('*')

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self._skip = max(0, self._skip - 1)
        elif tag in ('em', 'i'):
            self._buf.append('*')
        elif tag in BLOCK_TAGS and self._tag == tag:
            self._flush()
            self._tag = None

    def handle_data(self, data):
        if not self._skip and self._tag:
            self._buf.append(data)

    def _flush(self):
        text = re.sub(r'\s+', ' ', ''.join(self._buf)).strip()
        if text:
            t = self._tag or 'p'
            if t in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
                text = '#' * int(t[1]) + ' ' + text
            elif t == 'li':
                text = '- ' + text
            elif t == 'blockquote':
                text = '> ' + text
            self.blocks.append(text)
        self._buf = []


def html_to_markdown(raw):
    p = BlockParser()
    p.feed(raw)
    return '\n\n'.join(p.blocks)


def spine_docs(z):
    """按 OPF spine 顺序返回正文文档名列表（fallback 文件名排序）"""
    opf_names = [n for n in z.namelist() if n.endswith('.opf')]
    docs = sorted(n for n in z.namelist() if n.endswith(('.xhtml', '.html')))
    if not opf_names:
        return docs
    root = ET.fromstring(z.read(opf_names[0]))
    base = os.path.dirname(opf_names[0])
    hrefs = {}
    for el in root.iter():
        if el.tag.endswith('}item') or el.tag == 'item':
            href, iid = el.get('href'), el.get('id')
            if href and iid:
                hrefs[iid] = os.path.normpath(os.path.join(base, href)).replace('\\', '/')
    ordered = []
    for el in root.iter():
        if el.tag.endswith('}itemref') or el.tag == 'itemref':
            d = hrefs.get(el.get('idref'))
            if d and d in set(docs) and d not in ordered:
                ordered.append(d)
    return ordered if ordered else docs


def opf_meta(z):
    """抓 OPF 的 dc:title/dc:creator/dc:publisher"""
    out = {'title': '', 'creator': '', 'publisher': ''}
    opf_names = [n for n in z.namelist() if n.endswith('.opf')]
    if opf_names:
        root = ET.fromstring(z.read(opf_names[0]))
        for tag in out:
            for el in root.iter():
                if el.tag == '{%s}%s' % (NS_DC, tag):
                    out[tag] = (el.text or '').strip()
                    break
    return out


def _slug(title, fallback):
    s = re.sub(r'[\\/:*?"<>|#\[\]]', '', (title or '').strip())
    s = re.sub(r'\s+', '-', s).strip('-')[:24]
    return s or fallback


def cmd_extract(src, work):
    os.makedirs(work, exist_ok=True)
    srcd, zhd = os.path.join(work, 'src'), os.path.join(work, 'zh')
    os.makedirs(srcd, exist_ok=True)
    os.makedirs(zhd, exist_ok=True)
    entries = []
    with ZipFile(src) as z:
        meta = opf_meta(z)
        for i, name in enumerate(spine_docs(z)):
            md = html_to_markdown(z.read(name).decode('utf-8', 'ignore'))
            first_h = re.search(r'^#{1,3} (.+)$', md, re.M)
            title = first_h.group(1).strip() if first_h else os.path.splitext(os.path.basename(name))[0]
            slug = _slug(title, 'doc%02d' % i)
            fn = '%02d-%s.txt' % (i, slug)
            with open(os.path.join(srcd, fn), 'w', encoding='utf-8') as f:
                f.write(md)
            words = len(re.findall(r"[A-Za-z']+", md))
            entries.append({'idx': i, 'file': name, 'title': title, 'slug': slug,
                            'src': 'src/' + fn, 'zh': 'zh/%02d-%s.md' % (i, slug),
                            'words': words, 'status': 'pending'})
    with open(os.path.join(work, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump({'source': os.path.basename(src), 'entries': entries}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(work, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    meta_zh_path = os.path.join(work, 'meta-zh.json')
    if not os.path.exists(meta_zh_path):
        with open(meta_zh_path, 'w', encoding='utf-8') as f:
            json.dump({'title': '', 'creator': '', 'language': 'zh-CN',
                       'description': '个人自读译文（草稿级，非出版版本）'}, f, ensure_ascii=False, indent=1)
    total = sum(e['words'] for e in entries)
    print('extract: %d docs, %d words → %s' % (len(entries), total, work))
    for e in entries:
        print('  %02d %-22s %5d words  %s' % (e['idx'], e['title'][:22], e['words'], e['status']))
    return 0


# --- assemble ---

_CSS = ('body{font-family:serif;line-height:1.7;margin:5%%}'
        'h1,h2,h3{font-weight:bold}blockquote{margin:0 2em;color:#555}'
        'img{max-width:100%%}')


def md_inline_escape(text):
    text = html.escape(text, quote=False)
    return re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)


def md_to_xhtml_body(md):
    """有限 Markdown → XHTML body 片段：#/##/### 标题、> 引用、- 列表、段落"""
    out = []
    for block in re.split(r'\n\s*\n', md.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        m = re.match(r'^(#{1,3}) (.*)$', lines[0])
        if m and len(lines) == 1:
            out.append('<h%d>%s</h%d>' % (len(m.group(1)), md_inline_escape(m.group(2)), len(m.group(1))))
        elif all(l.startswith('> ') for l in lines):
            inner = '</p><p>'.join(md_inline_escape(l[2:]) for l in lines)
            out.append('<blockquote><p>%s</p></blockquote>' % inner)
        elif all(l.startswith('- ') for l in lines):
            out.append('<ul>%s</ul>' % ''.join('<li>%s</li>' % md_inline_escape(l[2:]) for l in lines))
        else:
            out.append('<p>%s</p>' % md_inline_escape(' '.join(lines)))
    return '\n'.join(out)


def _zh_body(title, md):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html '
            'xmlns="http://www.w3.org/1999/xhtml"><head><meta charset="utf-8"/>'
            '<title>%s</title><link rel="stylesheet" href="style.css" type="text/css"/>'
            '</head><body>\n%s\n</body></html>' % (html.escape(title), md_to_xhtml_body(md)))


def _new_epub(out, docs, meta):
    """docs: [(chap_file, title, xhtml_body)]，meta: 元数据 dict"""
    uid = 'urn:uuid:' + uuid.uuid5(uuid.NAMESPACE_URL, 'book-en2zh:' + meta['title']).urn.split(':')[-1]
    manifest, spine, points = [], [], []
    for i, (fn, title, _b) in enumerate(docs):
        manifest.append('<item id="c%02d" href="%s" media-type="application/xhtml+xml"/>' % (i, fn))
        spine.append('<itemref idref="c%02d"/>' % i)
        points.append('<navPoint id="n%02d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
                      '<content src="%s"/></navPoint>' % (i, i + 1, html.escape(title), fn))
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" '
           'unique-identifier="bookid" version="2.0"><metadata xmlns:dc="%s">'
           '<dc:title>%s</dc:title><dc:creator>%s</dc:creator>'
           '<dc:language>%s</dc:language><dc:description>%s</dc:description>'
           '<dc:identifier id="bookid">%s</dc:identifier><dc:publisher>%s</dc:publisher>'
           '</metadata><manifest><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
           '<item id="css" href="style.css" media-type="text/css"/>%s</manifest>'
           '<spine toc="ncx">%s</spine></package>'
           % (NS_DC, html.escape(meta['title']), html.escape(meta['creator']),
              html.escape(meta.get('language', 'zh-CN')), html.escape(meta.get('description', '')),
              uid, html.escape(meta.get('publisher', '')), ''.join(manifest), ''.join(spine)))
    ncx = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE ncx PUBLIC "-//NISO//DTD ncx 2005-1//EN" '
           '"http://www.daisy.org/z3986/2005/ncx-2005-1.dtd">\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" '
           'version="2005-1"><head><meta name="dtb:uid" content="%s"/></head><docTitle><text>%s</text></docTitle>'
           '<navMap>%s</navMap></ncx>' % (uid, html.escape(meta['title']), ''.join(points)))
    with ZipFile(out, 'w') as z:
        z.writestr(ZipInfo('mimetype'), 'application/epub+zip', compress_type=ZIP_STORED)
        z.writestr('META-INF/container.xml',
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="content.opf" media-type="application/oebps-package+xml"/>'
                   '</rootfiles></container>')
        z.writestr('content.opf', opf)
        z.writestr('toc.ncx', ncx)
        z.writestr('style.css', _CSS)
        for fn, _t, body in docs:
            z.writestr(fn, body)





def cmd_assemble(src, work, out):
    with open(os.path.join(work, 'manifest.json'), encoding='utf-8') as f:
        mf = json.load(f)
    meta = dict(json.load(open(os.path.join(work, 'meta-zh.json'), encoding='utf-8')))
    orig = opf_meta(ZipFile(src)) if os.path.exists(src) else {}
    if not meta.get('title'):
        meta['title'] = orig.get('title') or '未命名'
        print('[warn] meta-zh.json title 为空，暂用原书名: %s' % meta['title'])
    meta['creator'] = meta.get('creator') or orig.get('creator', '')
    meta['publisher'] = orig.get('publisher', '')
    docs, skipped = [], []
    for e in mf['entries']:
        zpath = os.path.join(work, e['zh'])
        if e['status'] == 'done' and os.path.exists(zpath):
            md = open(zpath, encoding='utf-8').read()
            title = re.search(r'^#{1,3} (.+)$', md, re.M)
            docs.append(('chap-%02d.xhtml' % e['idx'],
                         title.group(1).strip() if title else e['title'],
                         _zh_body(e['title'], md)))
        else:
            skipped.append('%02d %s' % (e['idx'], e['title']))
    if not docs:
        print('[remedy] 无 done 章节：先在 %s/zh/ 落译文并把 manifest 对应 status 置 done' % work)
        return 1
    _new_epub(out, docs, meta)
    print('assemble: %d chapters → %s' % (len(docs), out))
    if skipped:
        print('  跳过未完成: %s' % '; '.join(skipped))
    return 0


# --- check ---

ALLOW_PAT = re.compile(
    r'^(?:[A-Za-z]?-?\d[\w.\-]*|'      # 型号/数字：M-60、7.62、C3I
    r'[A-Z]{2,5}|'                     # 缩写：NATO、OKW
    r'[IVXLC]+)$')                     # 罗马数字

_EN_WORD = re.compile(r"[A-Za-z][A-Za-z'.\-]*")


def load_terms(path):
    """支持逗号分隔多表，按序合并为 dict（后者覆盖前者）；返回 [(en, zh), ...]。"""
    merged = {}
    if path:
        for one in path.split(','):
            one = one.strip()
            if one and os.path.exists(one):
                for line in open(one, encoding='utf-8'):
                    line = line.strip()
                    if line and not line.startswith('#'):
                        parts = line.split('\t')
                        if len(parts) >= 2:
                            merged[parts[0]] = parts[1]
    return list(merged.items())


def cmd_check(work, terms_path):
    mf = json.load(open(os.path.join(work, 'manifest.json'), encoding='utf-8'))
    done = [e for e in mf['entries'] if e['status'] == 'done']
    pending = [e for e in mf['entries'] if e['status'] == 'pending']
    skipped = [e for e in mf['entries'] if e['status'] == 'skip']
    print('覆盖: done %d / %d，待译: %s%s' % (len(done), len(mf['entries']),
          ', '.join('%02d' % e['idx'] for e in pending) or '无',
          ('；跳过: ' + ', '.join('%02d' % e['idx'] for e in skipped)) if skipped else ''))
    # 英文残留：连续 ≥4 个英文单词疑似漏翻（中文括注（）与斜体 *…* 内的英文属保留原文，豁免）
    resid = []
    for e in done:
        p = os.path.join(work, e['zh'])
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8').read()
        text = re.sub(r'（[^）]*）', '，', text)
        text = re.sub(r'\*[^*]+\*', '', text)
        for m in re.finditer(r"(?:[A-Za-z][A-Za-z'.\-]*\s+){3,}[A-Za-z][A-Za-z'.\-]*", text):
            frag = m.group(0).strip()
            toks = _EN_WORD.findall(frag)
            if sum(1 for t in toks if not ALLOW_PAT.match(t.strip("'.-"))) >= 4:
                resid.append((e['idx'], frag[:60]))
    # 术语命中
    terms = load_terms(terms_path)
    miss = []
    if terms:
        # 只对已译章节做命中校验：原文有（≥3 次）而译文无 → 该章漏用术语
        all_src = ''
        all_zh = ''
        for e in done:
            sp, zp = os.path.join(work, e['src']), os.path.join(work, e['zh'])
            if os.path.exists(sp):
                all_src += open(sp, encoding='utf-8').read()
            if os.path.exists(zp):
                all_zh += open(zp, encoding='utf-8').read()
        for en, zh in terms:
            n_src = len(re.findall(r'\b' + re.escape(en) + r'\b', all_src, re.I))
            n_zh = all_zh.count(zh)
            if n_src >= 3 and n_zh == 0:
                miss.append((en, zh, n_src))
    for idx, frag in resid[:20]:
        print('⚠ 残留英文 %02d: %s' % (idx, frag))
    for en, zh, n in miss[:20]:
        print('⚠ 术语零命中: %s→%s (原文×%d)' % (en, zh, n))
    problems = len(resid) + len(miss)
    print('check: %d 项待处理（残留 %d，术语零命中 %d）' % (problems, len(resid), len(miss)))
    return 1 if problems else 0


def cmd_json(src, work):
    ok = bool(src) and os.path.exists(src)
    try:
        ZipFile(src).testzip()
        zipok = True
    except Exception:
        zipok = False
    workok = bool(work) and os.path.exists(os.path.join(work, 'manifest.json')) if work else True
    if ok and zipok and workok:
        print(json.dumps({'status': 'OK', 'severity': 'info', 'message': '预检通过: epub 可读' +
                          ('，工作目录健康' if work else '')}, ensure_ascii=False))
        return 0
    print(json.dumps({'status': 'FAIL', 'severity': 'error',
                      'message': '预检失败: epub不可读=%s zip完整=%s 工作目录=%s' % (ok, zipok, workok),
                      'remedy': '检查 epub 路径与 --work 目录是否正确'}, ensure_ascii=False))
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='EPUB 英→中翻译流水线（extract/assemble/check；--json 为预检不执行任务）',
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split('用法（裸跑')[1] if '用法（裸跑' in __doc__ else None)
    ap.add_argument('src', nargs='?', help='输入 EPUB')
    ap.add_argument('--work', help='工作目录（manifest/src/zh）')
    ap.add_argument('--assemble', action='store_true', help='组装译文为 EPUB')
    ap.add_argument('--out', help='assemble: 输出 EPUB 路径')
    ap.add_argument('--check', action='store_true', help='机检: 覆盖/英文残留/术语命中')
    ap.add_argument('--terms', help='术语表 TSV（英文<TAB>中文），逗号分隔多表时后者覆盖前者')
    ap.add_argument('--json', action='store_true', help='只输出一行 JSON 预检结论，不执行任务')
    a = ap.parse_args(argv)
    if a.json:
        return cmd_json(a.src, a.work)
    if not (a.src and a.work):
        ap.error('需要 <in.epub> 与 --work（--json 预检同样需要）')
    try:
        if a.check:
            return cmd_check(a.work, a.terms)
        if a.assemble:
            if not a.out:
                ap.error('assemble 需要 --out')
            return cmd_assemble(a.src, a.work, a.out)
        return cmd_extract(a.src, a.work)
    except (OSError, ValueError, KeyError) as e:
        print('[remedy] 检查 epub 与 --work 参数: %s' % e)
        return 2


if __name__ == '__main__':
    sys.exit(main())
