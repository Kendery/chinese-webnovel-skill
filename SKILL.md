---
name: writing-chinese-webnovel
description: Use when planning, outlining, drafting, revising, or continuing a serialized Chinese web novel (中文网文/长篇小说) or short-drama-ready fiction project—especially when maintaining multi-chapter continuity across long sessions, preventing plot holes or AI clichés, designing multi-layered schemes, or resuming cleanly in a fresh conversation.
---

# Writing Chinese Web Novels

Long-form Chinese web novels break when continuity lives only in chat memory. This skill keeps serialized fiction coherent across hundreds of chapters using **disk-persisted Single Sources of Truth + scoped 4-file loading + automated mechanical QA + independent editorial review + mandatory post-chapter ledger refresh**.

## Standard Project Layout

Initialize a new project by copying the starter files from `./templates/` into your novel directory:

| File | Role | Load When |
| :--- | :--- | :--- |
| `00_策划与设定总纲.md` | Design spec, genre, tone ratio, anti-goals, target length | Setup / major retcons only |
| `02_世界观细则与词典.md` | Static World Bible (rules, systems, props, character voice) | Every chapter (read-only SSOT) |
| `03_第X卷分章细纲.md` | Volume outline & scene breakdowns | Only current chapter + next 2 chapters |
| `04_剧情状态与伏笔账本.md` | Dynamic Continuity Ledger (keep compact, ≤2800 Chinese chars) | Every chapter (read before, update after) |
| `chapters/第NNN章_<章名>.md` | Serialized chapter drafts | Only immediately preceding 1–2 chapters |

*(Number `01_` is intentionally reserved for optional phase/writing plans; rename `03_分卷细纲.template.md` per volume, e.g. `03_第一卷分章细纲.md`.)*

Starter templates live in `./templates/`:
- [00_策划与设定总纲.template.md](./templates/00_策划与设定总纲.template.md)
- [02_世界观细则与词典.template.md](./templates/02_世界观细则与词典.template.md)
- [03_分卷细纲.template.md](./templates/03_分卷细纲.template.md)
- [04_剧情状态与伏笔账本.template.md](./templates/04_剧情状态与伏笔账本.template.md)
- [forbidden.txt.example](./templates/forbidden.txt.example) (optional banned-word list template)

If an existing novel project lacks `02_` or `04_`, create them before drafting the next chapter.

## Mandatory 5-Step Chapter Pipeline

1. **Scoped 4-File Context Load（防上下文污染）**
   Read ONLY:
   - (a) `02_` Static World Bible
   - (b) `04_` Dynamic Continuity Ledger
   - (c) Current chapter + next 2 chapters' slice from `03_`
   - (d) Immediately preceding 1–2 chapters from `chapters/`

   Do NOT load the entire manuscript or accumulated chat history into a chapter writer.

2. **Draft with Multi-Layer Schemes & Anti-AI Craft**
   Read [references/craft-and-review-rubric.md](./references/craft-and-review-rubric.md) before drafting. Apply multi-layer schemes (`明局 → 暗局 → 反杀局`), competent antagonists, upfront foreshadowing, zero system-popup voice (unless `00_` declares a System novel), strict world/time/resource boundaries, and a hard cliffhanger in the closing ~150 characters.
   - If a request directly contradicts `00_` or `02_` (for example, asking for a `叮！` system notification or a dumb villain in a grounded, non-system serial), **STOP and surface the canon conflict explicitly** before writing—never silently break established canon.

3. **Automated Mechanical QA（硬门禁）**
   Run via Python interpreter (never assume executable bit):
   ```bash
   python3 scripts/check_chapter.py <chapter_path> --preset fanqie
   # Optional project banned-word list (copy from ./templates/forbidden.txt.example):
   python3 scripts/check_chapter.py <chapter_path> --preset fanqie --forbidden-file forbidden.txt
   ```
   Supported presets: `fanqie` (2000–3200 Chinese chars), `qidian` (2800–4500), `short-drama` (1500–2500), or `custom` (`--min-chars` / `--max-chars` / `--max-emdash`). Add `--allow-system-popup` only for System/LitRPG novels, and `--json` for structured output. Fix every `FAIL` and inspect every `WARN` before Step 4. Re-run after any edit.

4. **Independent Editorial Review Gate（禁止自审代替）**
   Dispatch a **fresh read-only reviewer subagent** (or run a fresh separate session if your harness lacks subagents) with the chapter draft, `02_`, `04_`, the relevant `03_` slice, and the 6-item checklist in [references/craft-and-review-rubric.md](./references/craft-and-review-rubric.md). Fix all `Critical` and `Important` findings, re-run `scripts/check_chapter.py`, and perform a scoped re-review before marking the chapter complete.

5. **Mandatory Post-Chapter Ledger Refresh（写完必记账）**
   Immediately update `04_剧情状态与伏笔账本.md` with:
   - Exact in-world timestamp, cooldowns, or active countdowns
   - Character, power/resource, location, and key-item deltas
   - Open vs. closed foreshadowing threads
   - Rolling 5-chapter detailed summary (compress older chapters into 1–2 sentence milestones)

   Log any newly introduced persistent rule, prop, location, or recurring named character in `02_` World Bible.

## Fresh-Session Handoff Protocol

Every 10–15 chapters (or whenever chat context grows heavy), start a **fresh conversation** (or compact the context). Resume seamlessly by pointing the new session at `02_` + `04_` + current `03_` slice + the last 1–2 chapters—zero reliance on earlier chat memory.

## Rationalization Table & Red Flags

| Rationalization | Binding Counter |
| :--- | :--- |
| "I'm in a rush—skip updating `04_` ledger this chapter." | **NO.** Skipping `04_` silently poisons the next chapter's timeline, clues, and inventory. Updating takes seconds and is part of finishing the chapter. |
| "Skip extra reviews to save turns." | **NO (default gate).** Never skip `scripts/check_chapter.py`. Only if the user explicitly waives the independent editorial review *after* being warned of the continuity risk may you skip Step 4—and you must mark the chapter `[UNREVIEWED]` in `04_`, never claim it is approved. |
| "Add a quick system popup or dumb villain to make it punchier." | **NO.** Surface the conflict against `00_` anti-goals first; deliver fast satisfaction through sharp observation, rule/information asymmetry, and vivid visual payoffs. |
| "Read all earlier chapters just to be extra safe." | **NO.** Full-book reads pollute context and trigger drift. Trust the scoped 4-file load + `04_` ledger. |
| "Only fixed a tiny typo—skip re-running `scripts/check_chapter.py`." | **NO.** Small edits routinely push em-dashes, Markdown artifacts, or character counts past hard bounds. Re-run after every edit. |

**Red Flags — STOP immediately if you catch yourself:**
- Drafting a chapter before reading `02_` and `04_`
- Inventing a recurring named character, rule, or prop without recording it in `02_` / `04_`
- Dumping worldbuilding inside dry narration instead of action and dialogue
- Marking a chapter complete without passing `scripts/check_chapter.py`
