#!/usr/bin/env python3
"""epub-t2s.py 单元测试（python3 test_epub_t2s.py 直接运行）"""
import importlib.util
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util as _iu
_spec = _iu.spec_from_file_location("epub_t2s", os.path.join(os.path.dirname(os.path.abspath(__file__)), "epub-t2s.py"))
m = _iu.module_from_spec(_spec)
_spec.loader.exec_module(m)


class TestLoadTsv(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "test.tsv")

    def test_basic_two_columns(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("普丁\t普京\n")
        self.assertEqual(m.load_tsv(self.path), [(0, "普丁", "普京")])

    def test_tier_column(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("品质\t质量\t2\n飞弹\t导弹\t1\n")
        rows = m.load_tsv(self.path)
        self.assertEqual(rows[0], (2, "品质", "质量"))
        self.assertEqual(rows[1], (1, "飞弹", "导弹"))

    def test_comments_and_blank_skipped(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("# 注释\n\n丙\t丁\n")
        self.assertEqual(m.load_tsv(self.path), [(0, "丙", "丁")])

    def test_missing_file_returns_empty(self):
        self.assertEqual(m.load_tsv("/nonexistent/x.tsv"), [])


class TestIsDrift(unittest.TestCase):
    def test_no_cjk_is_drift(self):
        self.assertTrue(m._is_drift("「", "“"))
        self.assertTrue(m._is_drift("abc", "xyz"))
        self.assertTrue(m._is_drift("立", ""))

    def test_same_cjk_multiset_is_drift(self):
        self.assertTrue(m._is_drift("沙烏地", "地烏沙"))

    def test_real_conversion_not_drift(self):
        self.assertFalse(m._is_drift("著", "着"))
        self.assertFalse(m._is_drift("衣索比亞", "埃塞俄比亚"))


class TestResidualTrad(unittest.TestCase):
    def test_flags_traditional_only(self):
        res = m.residual_trad("這是简体test")
        self.assertIn("這", res)
        self.assertNotIn("简", res)

    def test_clean_text(self):
        self.assertEqual(m.residual_trad("这是简体文本"), {})


class TestCheck(unittest.TestCase):
    def test_duplicate_book_entry_flagged(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "books"))
        with open(os.path.join(d, "tier0-通用.tsv"), "w", encoding="utf-8") as f:
            f.write("普丁\t普京\n")
        with open(os.path.join(d, "books", "书A.tsv"), "w", encoding="utf-8") as f:
            f.write("普丁\t普京\t0\n")
        self.assertEqual(m.check(d), 1)

    def test_cross_book_promotion_hint(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "books"))
        with open(os.path.join(d, "tier0-通用.tsv"), "w", encoding="utf-8") as f:
            f.write("")
        for b in ("书A", "书B"):
            with open(os.path.join(d, "books", b + ".tsv"), "w", encoding="utf-8") as f:
                f.write("某词\t某译\t0\n")
        self.assertEqual(m.check(d), 1)

    def test_clean_glossary_passes(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "books"))
        with open(os.path.join(d, "tier0-通用.tsv"), "w", encoding="utf-8") as f:
            f.write("普丁\t普京\n")
        with open(os.path.join(d, "books", "书A.tsv"), "w", encoding="utf-8") as f:
            f.write("雪梨\t悉尼\t0\n")
        self.assertEqual(m.check(d), 0)


class TestPunct(unittest.TestCase):
    def test_pairs(self):
        d = dict(m.PUNCT)
        self.assertEqual(d["「"], "“")
        self.assertEqual(d["」"], "”")
        self.assertEqual(d["『"], "‘")
        self.assertEqual(d["』"], "’")
        self.assertEqual(d["．"], "·")


if __name__ == "__main__":
    unittest.main()
