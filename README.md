# chinese-webnovel-skill

一套专为**中文长篇网文连载**与**短剧/漫剧改编向小说**打造的通用 Agent Skill（兼容 **Antigravity**、**Claude Code**、**Cursor**、**Codex** 等支持 `SKILL.md` 的 AI 助手）。

> **English Summary:** A reusable Agent Skill for long-form serialized Chinese web novels and short-drama-ready fiction. It prevents plot holes, context-compaction amnesia, flat villains, and AI clichés via disk-persisted Single Sources of Truth, scoped 4-file loading, an automated Python QA script (`scripts/check_chapter.py`), an independent editorial review gate, and mandatory post-chapter ledger updates.

---

## 解决什么痛点？

长篇 AI 写小说最容易翻车的 5 个地方：
1. **上下文满载后吃书、忘伏笔**：对话一长就被压缩，早先埋的线索、时间差、道具和冷却规则全丢。
2. **设定越来越乱、越写越飘**：把整本书塞给 AI 写下一章反而触发信息过载和人设漂移。
3. **反派降智、打脸干瘪**：没有前置伏笔和多层算计，全靠对手送人头。
4. **浓重 AI 味与弹窗腔**：满屏 `命运的齿轮开始转动`、`嘴角勾起一抹弧度`、`——` 破折号泛滥、Markdown 残留或未经授权的 `叮！` 系统播报。
5. **换对话就要从头交代**：不敢开新会话，只能硬着头皮在超长对话里越写越糊。

本 Skill 用一套**轻量可落盘的 5 步工程化流水线**解决上述全部问题，适用于玄幻/修仙、都市脑洞、悬疑推理、历史权谋、科幻末世等多种题材。

---

## 核心 5 步流水线

1. **轻量 4 文件定向投喂（防上下文污染）**：写第 `N` 章只读 `02_` 静态词典 + `04_` 动态账本 + `03_` 本章及后两章细纲 + 紧邻前 1–2 章正文，写到 500 章上下文负担依然恒定。
2. **谋略与去 AI 味创作**：动笔前强制对齐 `references/craft-and-review-rubric.md`（六大计谋法则：明局→暗局→反杀局、绝不降智反派、明牌伏笔、极限时间差、视觉名场面、赢后留新患）。
3. **自动质检硬门禁（`scripts/check_chapter.py`）**：一键校验纯汉字数、含标点总字数、手机端平均段长、破折号数量、Markdown 残留、违禁词/现实品牌、系统弹窗腔和常见 AI 陈词滥调。
4. **独立审稿编辑门禁**：另开只读审稿子代理（或独立会话）按 6 项清单核查时间线、规则边界、证据链、伏笔与人设口癖，修复全部 Critical/Important 后复审放行。
5. **写完必刷新动态账本（`04_剧情状态与伏笔账本.md`）**：更新精确时间、倒计时、人物/道具/能力变化、未回收伏笔与滚动 5 章细摘；每 10–15 章即可零成本开新对话无缝接棒。

---

## 目录结构

```text
chinese-webnovel-skill/
├── SKILL.md                               # Skill 主入口（YAML 元数据 + 5 步流程 + 反偷懒清单）
├── references/
│   └── craft-and-review-rubric.md         # 六大计谋法则 + 去 AI 味清单 + 独立审稿 6 项标准
├── scripts/
│   └── check_chapter.py                   # 零依赖 Python 3 章节自动质检脚本
├── templates/                             # 新开书直接复制的 4 份开荒模板
│   ├── 00_策划与设定总纲.template.md
│   ├── 02_世界观细则与词典.template.md
│   ├── 03_分卷细纲.template.md
│   └── 04_剧情状态与伏笔账本.template.md
├── tests/
│   └── test_check_chapter.py              # check_chapter.py 标准库单元测试
├── LICENSE                                # MIT
└── README.md
```

---

## 安装方式

### Antigravity（工作区或全局）
将本仓库放到你的创作工作区 `.agents/skills/writing-chinese-webnovel/` 下（或 `~/.gemini/config/skills/writing-chinese-webnovel/`）：
```bash
git clone https://github.com/<your-username>/chinese-webnovel-skill.git .agents/skills/writing-chinese-webnovel
```

### Claude Code
```bash
git clone https://github.com/<your-username>/chinese-webnovel-skill.git .claude/skills/writing-chinese-webnovel
```

### Cursor / Codex / 其他兼容 Harness
```bash
# 全局跨工具目录
git clone https://github.com/<your-username>/chinese-webnovel-skill.git ~/.agents/skills/writing-chinese-webnovel

# 或使用 skills CLI（仓库公开后）
npx skills add <your-username>/chinese-webnovel-skill
```

---

## 质检脚本 `scripts/check_chapter.py` 用法

纯 Python 3 标准库，无需安装任何第三方包。

```bash
# 使用平台预设（fanqie: 2000-3200 | qidian: 2800-4500 | short-drama: 1500-2500）
python3 scripts/check_chapter.py chapters/第001章.md --preset fanqie

# 加载项目违禁词/现实品牌列表（每行一个词或正则，# 开头为注释）
python3 scripts/check_chapter.py chapters/第001章.md --preset qidian --forbidden-file forbidden.txt

# 覆盖默认字数与破折号上限
python3 scripts/check_chapter.py chapters/第001章.md --min-chars 2800 --max-chars 3500 --max-emdash 12

# 系统流 / LitRPG 作品允许系统弹窗词（仅 WARN，不 FAIL）
python3 scripts/check_chapter.py chapters/第001章.md --allow-system-popup

# 输出 JSON（适合 CI 或 Agent 自动解析）
python3 scripts/check_chapter.py chapters/第001章.md --preset fanqie --json
```

**退出码**：`0` = 全部硬检查通过；`1` = 存在硬性失败（字数/破折号/Markdown 残留/违禁词/未经允许的系统弹窗）；`2` = 文件不存在或参数错误。

### 运行单元测试
```bash
python3 -m unittest discover -s tests -v
```

---

## License

[MIT](./LICENSE)
