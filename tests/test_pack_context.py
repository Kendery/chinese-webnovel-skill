#!/usr/bin/env python3
"""Unit tests for scripts/pack_context.py (stdlib unittest only)."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "pack_context.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class PackContextTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, name: str, content: str) -> pathlib.Path:
        p = self.root / name
        p.write_text(content, encoding="utf-8")
        return p

    def test_full_slice_and_paragraph_tail_pass_local_budget(self) -> None:
        core = self.write("core.md", "核心铁律。" * 50)
        outline = self.write("outline.md", "\n".join(f"第{i}行 细纲内容。" for i in range(1, 21)))
        paras = [f"第{i}段：" + "夜色压城雨丝细密。" * 5 for i in range(1, 11)]
        prev = self.write("prev.md", "\n\n".join(paras))

        res = run_cli(
            "--profile",
            "local-16gb",
            "--files",
            str(core),
            "--slice",
            f"{outline}:5-10",
            "--tail",
            f"{prev}:200",
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("[PASS] total_chars:", res.stdout)

    def test_overflow_fails_with_trim_hint(self) -> None:
        big = self.write("big.md", "设定条目内容。" * 2500)  # 17500 chars > 14000
        res = run_cli("--profile", "local-16gb", "--files", str(big))
        self.assertEqual(res.returncode, 1)
        self.assertIn("[FAIL] total_chars:", res.stdout)
        self.assertIn("[TRIM HINT]", res.stdout)
        self.assertIn("big.md", res.stdout)

    def test_cloud_profile_and_max_chars_override(self) -> None:
        med = self.write("med.md", "内容文本。" * 3500)  # 17500 chars
        self.assertEqual(run_cli("--profile", "cloud", "--files", str(med)).returncode, 0)
        self.assertEqual(
            run_cli("--profile", "cloud", "--max-chars", "10000", "--files", str(med)).returncode,
            1,
        )

    def test_out_file_created_with_slice_and_tail_content(self) -> None:
        outline = self.write("outline.md", "L1\nL2\nTARGET_LINE\nL4\n")
        prev = self.write("prev.md", "OLD_PARA\n\nKEEP_TAIL_ONE\n\nKEEP_TAIL_TWO")
        out_path = self.root / "packed" / "ch_ctx.md"

        res = run_cli(
            "--slice",
            f"{outline}:3-3",
            "--tail",
            f"{prev}:30",
            "--out",
            str(out_path),
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        packed = out_path.read_text(encoding="utf-8")
        self.assertIn("TARGET_LINE", packed)
        self.assertNotIn("L1", packed)
        self.assertIn("KEEP_TAIL_TWO", packed)
        self.assertNotIn("OLD_PARA", packed)

    def test_json_output_is_valid(self) -> None:
        f = self.write("small.md", "你好世界" * 20)
        res = run_cli("--files", str(f), "--json")
        self.assertEqual(res.returncode, 0)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["passed"])
        self.assertEqual(payload["total_chars"], 80)
        self.assertEqual(payload["chinese_chars"], 80)
        self.assertEqual(payload["budget_chars"], 14000)

    def test_missing_file_and_bad_slice_return_exit_2(self) -> None:
        missing = self.root / "nope.md"
        self.assertEqual(run_cli("--files", str(missing)).returncode, 2)

        f = self.write("short.md", "only one line")
        self.assertEqual(run_cli("--slice", f"{f}:bad").returncode, 2)
        self.assertEqual(run_cli("--slice", f"{f}:5-10").returncode, 2)
        self.assertEqual(run_cli("--tail", f"{f}:abc").returncode, 2)


if __name__ == "__main__":
    unittest.main()
