#!/usr/bin/env python3
"""Context-budget packer and checker for serialized Chinese web-novel writing.

Assembles full files, line slices, and paragraph-aligned trailing excerpts,
reports per-item character and rough token counts, and enforces a total budget
(tuned for 16 GB local 12B/14B models or cloud models). Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

PROFILES: dict[str, int] = {
    "local-16gb": 14000,
    "cloud": 25000,
    "custom": 20000,
}


def parse_slice_spec(spec: str) -> tuple[pathlib.Path, int, int]:
    """Parse '<path>:<start>-<end>' (1-indexed inclusive)."""
    if ":" not in spec:
        raise ValueError(f"Invalid --slice spec (expected path:start-end): {spec}")
    path_str, range_str = spec.rsplit(":", 1)
    m = re.fullmatch(r"(\d+)-(\d+)", range_str.strip())
    if not m:
        raise ValueError(f"Invalid --slice line range (expected start-end): {spec}")
    start, end = int(m.group(1)), int(m.group(2))
    if start < 1 or end < start:
        raise ValueError(f"Invalid --slice bounds (1 <= start <= end): {spec}")
    return pathlib.Path(path_str), start, end


def parse_tail_spec(spec: str) -> tuple[pathlib.Path, int]:
    """Parse '<path>:<max_chars>'."""
    if ":" not in spec:
        raise ValueError(f"Invalid --tail spec (expected path:max_chars): {spec}")
    path_str, max_str = spec.rsplit(":", 1)
    if not max_str.strip().isdigit() or int(max_str.strip()) < 1:
        raise ValueError(f"Invalid --tail max_chars (expected positive int): {spec}")
    return pathlib.Path(path_str), int(max_str.strip())


def extract_paragraph_tail(text: str, max_chars: int) -> str:
    """Return trailing paragraphs aligned cleanly on blank-line boundaries."""
    stripped = text.strip()
    if len(stripped) <= max_chars:
        return stripped
    paragraphs = re.split(r"\n\s*\n", stripped)
    chosen: list[str] = []
    total = 0
    for para in reversed(paragraphs):
        para_len = len(para) + (2 if chosen else 0)
        if chosen and total + para_len > max_chars:
            break
        if not chosen and len(para) > max_chars:
            # Single trailing paragraph exceeds max_chars; take its trailing window cleanly.
            chosen.append(para[-max_chars:])
            break
        chosen.append(para)
        total += para_len
    chosen.reverse()
    return "\n\n".join(chosen)


def measure_item(label: str, kind: str, content: str) -> dict[str, object]:
    total_chars = len(content)
    cn_chars = len(re.findall(r"[\u4e00-\u9fff]", content))
    rough_tokens = int(round(total_chars * 0.6))
    return {
        "label": label,
        "kind": kind,
        "total_chars": total_chars,
        "chinese_chars": cn_chars,
        "rough_tokens": rough_tokens,
        "content": content,
    }


def render_text_report(result: dict[str, object]) -> str:
    budget = result["budget_chars"]
    total = result["total_chars"]
    status = "PASS" if result["passed"] else "FAIL"
    lines = [
        f"=== Context Pack Report ({result['profile']}) ===",
        f"[{status}] total_chars: {total} / {budget} (chinese: {result['chinese_chars']}, rough_tokens: ~{result['rough_tokens']})",
        "",
        "Breakdown (largest first):",
    ]
    for item in result["items"]:  # type: ignore[union-attr]
        lines.append(
            f"  - {item['total_chars']:>5} chars (~{item['rough_tokens']:>4} tok, cn {item['chinese_chars']:>4}) [{item['kind']}] {item['label']}"
        )
    if not result["passed"]:
        overflow = int(total) - int(budget)  # type: ignore[arg-type]
        top_names = ", ".join(i["label"] for i in result["items"][:3])  # type: ignore[index]
        lines.extend(
            [
                "",
                f"[TRIM HINT] Over budget by {overflow} chars. Trim or shard largest items first: {top_names}",
            ]
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Pack and budget-check chapter context for Chinese web-novel drafting."
    )
    parser.add_argument("--files", nargs="*", default=[], help="Full markdown files to include")
    parser.add_argument(
        "--slice",
        action="append",
        default=[],
        help="Include line slice '<path>:<start>-<end>' (1-indexed inclusive, repeatable)",
    )
    parser.add_argument(
        "--tail",
        action="append",
        default=[],
        help="Include paragraph-aligned tail '<path>:<max_chars>' (repeatable)",
    )
    parser.add_argument(
        "--profile",
        choices=sorted(PROFILES.keys()),
        default="local-16gb",
        help="Budget profile: local-16gb (14000), cloud (25000), or custom (20000)",
    )
    parser.add_argument("--max-chars", type=int, default=None, help="Override total char budget")
    parser.add_argument("--out", default="", help="Optional path to write assembled context markdown")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    args = parser.parse_args(argv)

    budget = PROFILES[args.profile] if args.max_chars is None else args.max_chars
    if budget < 1:
        print("ERROR: --max-chars must be positive", file=sys.stderr)
        return 2

    items: list[dict[str, object]] = []
    try:
        for file_str in args.files:
            p = pathlib.Path(file_str)
            if not p.is_file():
                print(f"ERROR: file not found: {p}", file=sys.stderr)
                return 2
            items.append(measure_item(p.name, "full", p.read_text(encoding="utf-8").strip()))

        for spec in args.slice:
            p, start, end = parse_slice_spec(spec)
            if not p.is_file():
                print(f"ERROR: file not found: {p}", file=sys.stderr)
                return 2
            all_lines = p.read_text(encoding="utf-8").splitlines()
            if start > len(all_lines):
                print(f"ERROR: --slice start {start} exceeds file length {len(all_lines)}: {p}", file=sys.stderr)
                return 2
            sliced = "\n".join(all_lines[start - 1 : min(end, len(all_lines))]).strip()
            items.append(measure_item(f"{p.name}:{start}-{min(end, len(all_lines))}", "slice", sliced))

        for spec in args.tail:
            p, max_tail = parse_tail_spec(spec)
            if not p.is_file():
                print(f"ERROR: file not found: {p}", file=sys.stderr)
                return 2
            excerpt = extract_paragraph_tail(p.read_text(encoding="utf-8"), max_tail)
            items.append(measure_item(f"{p.name}:tail({max_tail})", "tail", excerpt))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if not items:
        print("ERROR: no input items provided (use --files, --slice, or --tail)", file=sys.stderr)
        return 2

    if args.out:
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        assembled = "\n\n---\n\n".join(
            f"<!-- {item['kind'].upper()}: {item['label']} -->\n\n{item['content']}"
            for item in items
        )
        out_path.write_text(assembled + "\n", encoding="utf-8")

    sorted_items = sorted(items, key=lambda x: int(x["total_chars"]), reverse=True)
    total_chars = sum(int(x["total_chars"]) for x in items)
    total_cn = sum(int(x["chinese_chars"]) for x in items)
    rough_tokens = int(round(total_chars * 0.6))
    passed = total_chars <= budget

    public_items = [
        {k: v for k, v in item.items() if k != "content"} for item in sorted_items
    ]
    result: dict[str, object] = {
        "profile": args.profile,
        "budget_chars": budget,
        "total_chars": total_chars,
        "chinese_chars": total_cn,
        "rough_tokens": rough_tokens,
        "passed": passed,
        "items": public_items,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_text_report(result))

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
