#!/usr/bin/env python3
"""Unit tests for scripts/check_chapter.py (stdlib unittest only)."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "check_chapter.py"


def make_cn_text(chars: int, para_size: int = 40) -> str:
    chunk = "云海翻涌石阶生寒"  # 8 Chinese chars
    body_chars = []
    while len("".join(body_chars)) < chars:
        body_chars.append(chunk)
    raw = "".join(body_chars)[:chars]
    paras = [raw[i : i + para_size] for i in range(0, len(raw), para_size)]
    return "# 第1章 测试\n\n" + "\n\n".join(paras) + "\n"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class CheckChapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_chapter(self, name: str, content: str) -> pathlib.Path:
        p = self.root / name
        p.write_text(content, encoding="utf-8")
        return p

    def test_clean_chapter_passes(self) -> None:
        ch = self.write_chapter("ok.md", make_cn_text(2900))
        res = run_cli(str(ch))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("[PASS] chinese_chars", res.stdout)

    def test_word_count_too_short_and_too_long_fail(self) -> None:
        short = self.write_chapter("short.md", make_cn_text(1000))
        res_s = run_cli(str(short))
        self.assertEqual(res_s.returncode, 1)
        self.assertIn("[FAIL] chinese_chars", res_s.stdout)

        long_f = self.write_chapter("long.md", make_cn_text(3800))
        res_l = run_cli(str(long_f))
        self.assertEqual(res_l.returncode, 1)
        self.assertIn("[FAIL] chinese_chars", res_l.stdout)

    def test_presets_and_explicit_override(self) -> None:
        sd = self.write_chapter("sd.md", make_cn_text(1800))
        self.assertEqual(run_cli(str(sd), "--preset", "short-drama").returncode, 0)
        self.assertEqual(run_cli(str(sd), "--preset", "fanqie").returncode, 1)

        qd = self.write_chapter("qd.md", make_cn_text(4000))
        self.assertEqual(run_cli(str(qd), "--preset", "qidian").returncode, 0)
        # Explicit override beats preset
        self.assertEqual(
            run_cli(str(qd), "--preset", "qidian", "--max-chars", "3500").returncode,
            1,
        )

    def test_emdash_overflow_fails(self) -> None:
        content = make_cn_text(2900) + ("\n\n他停住了——" * 13)
        ch = self.write_chapter("emdash.md", content)
        res = run_cli(str(ch))
        self.assertEqual(res.returncode, 1)
        self.assertIn("[FAIL] emdash", res.stdout)

    def test_markdown_artifacts_fail(self) -> None:
        content = make_cn_text(2900) + "\n\n这里有 **粗体** 和 `代码`。\n"
        ch = self.write_chapter("md.md", content)
        res = run_cli(str(ch))
        self.assertEqual(res.returncode, 1)
        self.assertIn("[FAIL] markdown_artifacts", res.stdout)

    def test_forbidden_regex_and_file_fail(self) -> None:
        content = make_cn_text(2900) + "\n\n桌上放着禁词甲和禁词乙。\n"
        ch = self.write_chapter("forbid.md", content)

        res_rx = run_cli(str(ch), "--forbidden", "禁词甲|无关词")
        self.assertEqual(res_rx.returncode, 1)
        self.assertIn("[FAIL] forbidden_terms", res_rx.stdout)
        self.assertIn("禁词甲", res_rx.stdout)

        ff = self.root / "forbidden.txt"
        ff.write_text("# comment\n\n禁词乙\n", encoding="utf-8")
        res_ff = run_cli(str(ch), "--forbidden-file", str(ff))
        self.assertEqual(res_ff.returncode, 1)
        self.assertIn("禁词乙", res_ff.stdout)

    def test_system_popup_fail_vs_allow_warn(self) -> None:
        content = make_cn_text(2900) + "\n\n叮！恭喜宿主解锁新能力。\n"
        ch = self.write_chapter("popup.md", content)

        res_fail = run_cli(str(ch))
        self.assertEqual(res_fail.returncode, 1)
        self.assertIn("[FAIL] system_popup", res_fail.stdout)

        res_warn = run_cli(str(ch), "--allow-system-popup")
        self.assertEqual(res_warn.returncode, 0)
        self.assertIn("[WARN] system_popup", res_warn.stdout)

    def test_ai_cliche_warns_without_failing(self) -> None:
        content = make_cn_text(2900) + "\n\n他深吸一口气，命运的齿轮缓缓转动。\n"
        ch = self.write_chapter("cliche.md", content)
        res = run_cli(str(ch))
        self.assertEqual(res.returncode, 0)
        self.assertIn("[WARN] ai_cliches", res.stdout)

    def test_json_output_is_valid(self) -> None:
        ch = self.write_chapter("json_ok.md", make_cn_text(2500, para_size=120))
        res = run_cli(str(ch), "--preset", "fanqie", "--json")
        self.assertEqual(res.returncode, 0)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["passed"])
        self.assertEqual(payload["metrics"]["chinese_chars"], 2504)  # 2500 body + 4 in '# 第1章 测试'
        statuses = {c["id"]: c["status"] for c in payload["checks"]}
        self.assertEqual(statuses["avg_paragraph_chars"], "WARN")


if __name__ == "__main__":
    unittest.main()
