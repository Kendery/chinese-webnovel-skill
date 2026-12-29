#!/usr/bin/env python3
"""Automated mechanical QA checker for Chinese web-novel chapter markdown files."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

PRESETS: dict[str, tuple[int, int, int]] = {
    "fanqie": (2000, 3200, 10),
    "qidian": (2800, 4500, 12),
    "short-drama": (1500, 2500, 8),
    "custom": (2800, 3500, 12),
}

DEFAULT_CLICHES = (
    r"命运的齿轮|嘴角勾起一抹|不易察觉的弧度|空气仿佛凝固|眼中闪过一丝精光|不由得|深吸一口气"
)
DEFAULT_SYSTEM_POPUP = (
    r"提示：|叮！|已解锁|经验值|恭喜宿主|系统提示|任务奖励"
)
MAX_AVG_PARAGRAPH_CHARS = 90


def find_line_hits(lines: list[str], pattern: str) -> list[dict[str, object]]:
    rx = re.compile(pattern)
    hits: list[dict[str, object]] = []
    for idx, line in enumerate(lines, start=1):
        matches = rx.findall(line)
        if matches:
            unique = list(
                dict.fromkeys(m if isinstance(m, str) else "".join(m) for m in matches)
            )
            hits.append({"line": idx, "matches": unique})
    return hits


def load_forbidden_file(file_path: pathlib.Path) -> list[str]:
    patterns: list[str] = []
    for raw in file_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line)
    return patterns


def check_chapter_text(
    text: str,
    *,
    name: str,
    min_chars: int,
    max_chars: int,
    max_emdash: int,
    forbidden_pattern: str = "",
    allow_system_popup: bool = False,
) -> dict[str, object]:
    lines = text.splitlines()
    cn_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    non_ws = len(re.sub(r"\s+", "", text))
    emdash_count = text.count("——")

    paragraphs = [
        len(re.findall(r"[\u4e00-\u9fff]", p))
        for p in lines
        if p.strip() and not p.lstrip().startswith("#")
    ]
    non_empty_paras = [n for n in paragraphs if n > 0]
    avg_para = round(sum(non_empty_paras) / len(non_empty_paras), 1) if non_empty_paras else 0.0

    bold_hits = find_line_hits(lines, r"\*\*")
    backtick_hits = find_line_hits(lines, r"`")
    forbidden_hits = find_line_hits(lines, forbidden_pattern) if forbidden_pattern else []
    popup_hits = find_line_hits(lines, DEFAULT_SYSTEM_POPUP)
    cliche_hits = find_line_hits(lines, DEFAULT_CLICHES)

    checks: list[dict[str, object]] = []

    def add_check(check_id: str, status: str, detail: str, hits: list[dict[str, object]] | None = None) -> None:
        item: dict[str, object] = {"id": check_id, "status": status, "detail": detail}
        if hits:
            item["hits"] = hits
        checks.append(item)

    add_check(
        "chinese_chars",
        "PASS" if min_chars <= cn_chars <= max_chars else "FAIL",
        f"{cn_chars} (target {min_chars}-{max_chars}; non-ws: {non_ws})",
    )
    add_check(
        "emdash",
        "PASS" if emdash_count <= max_emdash else "FAIL",
        f"{emdash_count} (max {max_emdash})",
    )
    if not bold_hits and not backtick_hits:
        add_check("markdown_artifacts", "PASS", "0")
    else:
        add_check(
            "markdown_artifacts",
            "FAIL",
            f"** lines={[h['line'] for h in bold_hits]}, ` lines={[h['line'] for h in backtick_hits]}",
            bold_hits + backtick_hits,
        )

    if forbidden_pattern:
        add_check(
            "forbidden_terms",
            "PASS" if not forbidden_hits else "FAIL",
            "0" if not forbidden_hits else f"{len(forbidden_hits)} lines",
            forbidden_hits,
        )

    if not popup_hits:
        add_check("system_popup", "PASS", "0")
    else:
        add_check(
            "system_popup",
            "WARN" if allow_system_popup else "FAIL",
            f"{len(popup_hits)} lines",
            popup_hits,
        )

    if not cliche_hits:
        add_check("ai_cliches", "PASS", "0")
    else:
        add_check("ai_cliches", "WARN", f"{len(cliche_hits)} lines", cliche_hits)

    if avg_para <= MAX_AVG_PARAGRAPH_CHARS:
        add_check("avg_paragraph_chars", "PASS", f"{avg_para} (max {MAX_AVG_PARAGRAPH_CHARS})")
    else:
        add_check("avg_paragraph_chars", "WARN", f"{avg_para} (recommended <= {MAX_AVG_PARAGRAPH_CHARS})")

    failed = any(c["status"] == "FAIL" for c in checks)
    return {
        "file": name,
        "passed": not failed,
        "metrics": {
            "chinese_chars": cn_chars,
            "non_ws_chars": non_ws,
            "emdash_count": emdash_count,
            "avg_paragraph_chinese_chars": avg_para,
        },
        "checks": checks,
    }


def render_text_report(result: dict[str, object]) -> str:
    lines = [f"=== Check: {result['file']} ==="]
    for check in result["checks"]:  # type: ignore[union-attr]
        lines.append(f"[{check['status']}] {check['id']}: {check['detail']}")
        for hit in check.get("hits", []):
            joined = ", ".join(hit["matches"])
            lines.append(f"       L{hit['line']}: {joined}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a Chinese web-novel chapter markdown file.")
    parser.add_argument("chapter", help="Path to the chapter markdown file")
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS.keys()),
        default="custom",
        help="Platform preset defaults: fanqie, qidian, short-drama, or custom",
    )
    parser.add_argument("--min-chars", type=int, default=None, help="Override min pure Chinese characters")
    parser.add_argument("--max-chars", type=int, default=None, help="Override max pure Chinese characters")
    parser.add_argument("--max-emdash", type=int, default=None, help="Override max '——' occurrences")
    parser.add_argument("--forbidden", default="", help="Regex of forbidden/borrowed/brand terms (hard FAIL)")
    parser.add_argument(
        "--forbidden-file",
        default="",
        help="Path to UTF-8 text file with one forbidden term/regex per line (# comments ignored)",
    )
    parser.add_argument(
        "--allow-system-popup",
        action="store_true",
        help="Downgrade system-popup matches from FAIL to WARN (for System/LitRPG novels)",
    )
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    args = parser.parse_args(argv)

    chapter_path = pathlib.Path(args.chapter)
    if not chapter_path.is_file():
        print(f"ERROR: file not found: {chapter_path}", file=sys.stderr)
        return 2

    preset_min, preset_max, preset_emdash = PRESETS[args.preset]
    min_chars = preset_min if args.min_chars is None else args.min_chars
    max_chars = preset_max if args.max_chars is None else args.max_chars
    max_emdash = preset_emdash if args.max_emdash is None else args.max_emdash

    patterns: list[str] = []
    if args.forbidden.strip():
        patterns.append(args.forbidden.strip())
    if args.forbidden_file.strip():
        ff_path = pathlib.Path(args.forbidden_file)
        if not ff_path.is_file():
            print(f"ERROR: forbidden file not found: {ff_path}", file=sys.stderr)
            return 2
        patterns.extend(load_forbidden_file(ff_path))
    forbidden_pattern = "|".join(patterns)

    text = chapter_path.read_text(encoding="utf-8")
    result = check_chapter_text(
        text,
        name=chapter_path.name,
        min_chars=min_chars,
        max_chars=max_chars,
        max_emdash=max_emdash,
        forbidden_pattern=forbidden_pattern,
        allow_system_popup=args.allow_system_popup,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_text_report(result))

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
