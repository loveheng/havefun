#!/usr/bin/env python3
"""book-en2zh.py 单元测试（python3 test_book_en2zh.py 直接运行）"""
import importlib.util as _iu
import json
import os
import tempfile
import unittest
from zipfile import ZipFile, ZIP_STORED

_spec = _iu.spec_from_file_location(
    "book_en2zh", os.path.join(os.path.dirname(os.path.abspath(__file__)), "book-en2zh.py"))
m = _iu.module_from_spec(_spec)
_spec.loader.exec_module(m)


def make_mini_epub(path_or_bio, docs):
    """docs: [(docname, html)]；spine 故意倒序验证 spine 顺序优先于文件名排序"""
    opf = ('<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" '
           'unique-identifier="id" version="2.0">'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
           '<dc:title>Test Book</dc:title><dc:creator>John Smith</dc:creator>'
           '<dc:publisher>Test Press</dc:publisher></metadata>'
           '<manifest><item id="c0" href="c0.xhtml" media-type="application/xhtml+xml"/>'
           '<item id="c1" href="c1.xhtml" media-type="application/xhtml+xml"/></manifest>'
           '<spine><itemref idref="c1"/><itemref idref="c0"/></spine></package>')
    with ZipFile(path_or_bio, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=ZIP_STORED)
        z.writestr('META-INF/container.xml',
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="oebps/content.opf" '
                   'media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr('oebps/content.opf', opf)
        for name, body in docs:
            z.writestr('oebps/' + name, body)


DOC0 = ('<html><body><h1>Introduction</h1>'
        '<p>First <em>vivid</em> para with <img src="x.jpg" alt="map"/>.</p>'
        '<p>Second &amp; last.</p></body></html>')
DOC1 = ('<html><body><h2>Chapter One</h2>'
        '<blockquote><p>Quote line.</p></blockquote>'
        '<ul><li>Item A</li><li>Item B</li></ul>'
        '<script>var leak=1;</script></body></html>')


class TestHtmlToMarkdown(unittest.TestCase):
    def test_headings_em_img_escape(self):
        md = m.html_to_markdown(DOC0)
        self.assertIn('# Introduction', md)
        self.assertIn('*vivid*', md)
        self.assertIn('[图：map]', md)
        self.assertIn('Second & last.', md)

    def test_list_quote_script_ignored(self):
        md = m.html_to_markdown(DOC1)
        self.assertIn('## Chapter One', md)
        self.assertIn('> Quote line.', md)
        self.assertIn('- Item A', md)
        self.assertNotIn('leak', md)


class TestSpineDocs(unittest.TestCase):
    def test_spine_order_over_filename(self):
        import io
        import zipfile as _z
        bio = io.BytesIO()
        make_mini_epub(bio, [('c0.xhtml', DOC0), ('c1.xhtml', DOC1)])
        z = _z.ZipFile(bio)
        self.assertEqual(m.spine_docs(z), ['oebps/c1.xhtml', 'oebps/c0.xhtml'])

    def test_meta_extracted(self):
        import io
        import zipfile as _z
        bio = io.BytesIO()
        make_mini_epub(bio, [('c0.xhtml', DOC0)])
        meta = m.opf_meta(_z.ZipFile(bio))
        self.assertEqual(meta['title'], 'Test Book')
        self.assertEqual(meta['creator'], 'John Smith')


class TestExtract(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.epub = os.path.join(self.dir, 'in.epub')
        self.work = os.path.join(self.dir, 'work')
        make_mini_epub(self.epub, [('c0.xhtml', DOC0), ('c1.xhtml', DOC1)])

    def test_manifest_and_files(self):
        self.assertEqual(m.cmd_extract(self.epub, self.work), 0)
        mf = json.load(open(os.path.join(self.work, 'manifest.json'), encoding='utf-8'))
        self.assertEqual([e['title'] for e in mf['entries']], ['Chapter One', 'Introduction'])
        self.assertTrue(all(e['status'] == 'pending' for e in mf['entries']))
        self.assertTrue(os.path.exists(os.path.join(self.work, 'src', '00-Chapter-One.txt')))
        self.assertTrue(os.path.exists(os.path.join(self.work, 'zh')))
        meta = json.load(open(os.path.join(self.work, 'meta.json'), encoding='utf-8'))
        self.assertEqual(meta['publisher'], 'Test Press')
        mz = json.load(open(os.path.join(self.work, 'meta-zh.json'), encoding='utf-8'))
        self.assertEqual(mz['language'], 'zh-CN')

    def test_idempotent(self):
        m.cmd_extract(self.epub, self.work)
        mf1 = open(os.path.join(self.work, 'manifest.json'), encoding='utf-8').read()
        m.cmd_extract(self.epub, self.work)
        self.assertEqual(mf1, open(os.path.join(self.work, 'manifest.json'), encoding='utf-8').read())


class TestMdToXhtml(unittest.TestCase):
    def test_blocks(self):
        body = m.md_to_xhtml_body('# 标题\n\n普通段落\n\n> 引用一\n> 引用二\n\n- 甲\n- 乙')
        self.assertIn('<h1>标题</h1>', body)
        self.assertIn('<p>普通段落</p>', body)
        self.assertIn('<blockquote><p>引用一</p><p>引用二</p></blockquote>', body)
        self.assertIn('<ul><li>甲</li><li>乙</li></ul>', body)

    def test_escape_and_em(self):
        body = m.md_to_xhtml_body('A & B *斜体*')
        self.assertIn('A &amp; B <em>斜体</em>', body)


class TestAssemble(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.epub = os.path.join(self.dir, 'in.epub')
        self.work = os.path.join(self.dir, 'work')
        self.out = os.path.join(self.dir, 'out.epub')
        make_mini_epub(self.epub, [('c0.xhtml', DOC0), ('c1.xhtml', DOC1)])
        m.cmd_extract(self.epub, self.work)
        mf = json.load(open(os.path.join(self.work, 'manifest.json'), encoding='utf-8'))
        mf['entries'][0]['status'] = 'done'  # 只完成 Chapter One
        json.dump(mf, open(os.path.join(self.work, 'manifest.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
        open(os.path.join(self.work, mf['entries'][0]['zh']), 'w',
             encoding='utf-8').write('## 第一章\n\n这里是译文正文。')

    def test_partial_assemble(self):
        self.assertEqual(m.cmd_assemble(self.epub, self.work, self.out), 0)
        with ZipFile(self.out) as z:
            names = z.namelist()
            self.assertEqual(names[0], 'mimetype')
            self.assertEqual(z.getinfo('mimetype').compress_type, ZIP_STORED)
            self.assertIn('content.opf', names)
            self.assertIn('toc.ncx', names)
            opf = z.read('content.opf').decode('utf-8')
            self.assertIn('Test Book', opf)  # meta-zh title 空时回退原书名
            self.assertIn('John Smith', opf)
            body = z.read('chap-00.xhtml').decode('utf-8')
            self.assertIn('第一章', body)
            self.assertIn('译文正文', body)
            self.assertNotIn('chap-01.xhtml', names)  # 未完成章节不进书

    def test_no_done_fails(self):
        mf = json.load(open(os.path.join(self.work, 'manifest.json'), encoding='utf-8'))
        mf['entries'][0]['status'] = 'pending'
        json.dump(mf, open(os.path.join(self.work, 'manifest.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
        self.assertEqual(m.cmd_assemble(self.epub, self.work, self.out), 1)


class TestCheck(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.work = os.path.join(self.dir, 'work')
        os.makedirs(os.path.join(self.work, 'src'))
        os.makedirs(os.path.join(self.work, 'zh'))
        mf = {'entries': [
            {'idx': 0, 'file': 'a', 'title': 'Ch0', 'slug': 'Ch0', 'src': 'src/00.txt',
             'zh': 'zh/00.md', 'words': 10, 'status': 'done'},
            {'idx': 1, 'file': 'b', 'title': 'Ch1', 'slug': 'Ch1', 'src': 'src/01.txt',
             'zh': 'zh/01.md', 'words': 10, 'status': 'pending'}]}
        json.dump(mf, open(os.path.join(self.work, 'manifest.json'), 'w', encoding='utf-8'))
        open(os.path.join(self.work, 'src', '00.txt'), 'w', encoding='utf-8').write(
            'logistics logistics logistics of war')
        open(os.path.join(self.work, 'zh', '00.md'), 'w', encoding='utf-8').write(
            '## 第0章\n\n北约 NATO 早在战前就研究了补给体制。\n'
            'This is a leaked English sentence here.\n')

    def test_residual_and_terms(self):
        import contextlib
        import io as _io
        terms = os.path.join(self.dir, 'terms.tsv')
        open(terms, 'w', encoding='utf-8').write('# 注释\nlogistics\t后勤\nNATO\t北约\n')
        self.assertEqual(m.cmd_check(self.work, terms), 1)
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            m.cmd_check(self.work, terms)
        out = buf.getvalue()
        self.assertIn('leaked English sentence', out)   # 残留检出
        self.assertIn('logistics→后勤', out)            # 术语零命中
        self.assertIn('待译: 01', out)                  # 覆盖报告

    def test_clean_passes(self):
        open(os.path.join(self.work, 'zh', '00.md'), 'w', encoding='utf-8').write(
            '## 第0章\n\n北约 NATO 早在战前就研究了后勤问题。')
        self.assertEqual(m.cmd_check(self.work, None), 0)

    def test_paren_en_exempt(self):
        """中文括注内的英文全称属保留原文，不算残留"""
        open(os.path.join(self.work, 'zh', '00.md'), 'w', encoding='utf-8').write(
            '## 第0章\n\n洲际弹道导弹（Inter Continental Ballistic Missile）与*raison d\'être*。\n')
        self.assertEqual(m.cmd_check(self.work, None), 0)

    def test_terms_multi_override(self):
        """逗号分隔多表合并，后者覆盖前者；通用层+随书表组合"""
        c = os.path.join(self.dir, 'common.tsv')
        b = os.path.join(self.dir, 'book.tsv')
        open(c, 'w', encoding='utf-8').write('logistics\t后勤\nstrategy\t战略\n')
        open(b, 'w', encoding='utf-8').write('logistics\t补给\n')
        got = dict(m.load_terms(c + ',' + b))
        self.assertEqual(got['logistics'], '补给')     # 后者覆盖
        self.assertEqual(got['strategy'], '战略')      # 通用层保留
        self.assertEqual(len(got), 2)


class TestJsonPreflight(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.epub = os.path.join(self.dir, 'in.epub')
        make_mini_epub(self.epub, [('c0.xhtml', DOC0)])

    def test_ok_epub(self):
        import contextlib
        import io as _io
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.cmd_json(self.epub, None)
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())['status'], 'OK')

    def test_fail_missing(self):
        import contextlib
        import io as _io
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.cmd_json(os.path.join(self.dir, 'no.epub'), None)
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(buf.getvalue())['status'], 'FAIL')


if __name__ == '__main__':
    unittest.main(verbosity=2)
