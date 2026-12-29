# vassal-vmod-builder

A dual-mode Antigravity skill for building complete, moderately automated **VASSAL 3.8.4** wargame modules (`.vmod` and `.vsav`) **from scratch**, OR modifying, localizing, automating, fixing, refreshing `.vsav` setups, fusing custom Java engines, and auditing **existing `.vmod` modules**.

一套双模式 **VASSAL 3.8.4** 兵棋模组（`.vmod` / `.vsav`）工程化 Antigravity Skill：支持**从零构建**完整且适度自动化的模组，也支持对**现有 `.vmod`** 进行修改、汉化、自动化增强、`.vsav` 初设刷新、Java 引擎融合与真机审计。

---

## Dual-Mode Overview / 双模式总览

- **Mode A — Build From Scratch（从零构建）**: Rulebook + map image/data + counter artwork/stats → deterministic `inventory.json` + `panel_layout.json` + `build_vmod.py` → verified `.vmod` & `.vsav`.
- **Mode B — Modify / Enhance Existing `.vmod`（魔改/增强现有模组）**: Read-only source `.vmod` + idempotent `patch_vmod.py` preserving all existing `gpid`s, images, HTML, and custom `.class` packages → outer overlay prototypes + refreshed `.vsav` setups + real `Vengine.jar` verification.

---

## Repository Structure / 文件结构

```text
vassal-vmod-builder/
├── README.md
├── SKILL.md                               # Main skill manifest & dual-mode router
├── references/
│   ├── mode_a_from_scratch.md             # Mode A 7-stage build playbook & XML skeleton
│   ├── mode_b_modify_existing.md          # Mode B patching, GPID preservation & .vsav refresh
│   ├── traits_and_codecs.md               # Escaping layers, Z-order diagrams & 26 trait builders
│   ├── automation_recipes.md              # 9 unified automation recipes (CRT/air panels, GKCs, FoW, LOS)
│   └── verify_and_pitfalls.md             # VerifyVmod.java blueprint & 25 VASSAL 3.8.4 pitfalls
├── scripts/
│   └── vmod_codecs.py                     # Exact VASSAL 3.8.4 SequenceEncoder codecs & .vsav builder/refresher
└── vassal-vmod-builder-skill.zip          # Ready-to-extract skill bundle
```

---

## Installation / 安装方法

### Option 1: Clone directly / 直接克隆

```bash
git clone https://github.com/0708silvie/vassal-vmod-builder.git ~/.gemini/config/skills/vassal-vmod-builder
```

On Windows PowerShell:

```powershell
git clone https://github.com/0708silvie/vassal-vmod-builder.git "$HOME\.gemini\config\skills\vassal-vmod-builder"
```

### Option 2: Extract ZIP / 解压安装包

Download [`vassal-vmod-builder-skill.zip`](vassal-vmod-builder-skill.zip) and extract it into `~/.gemini/config/skills/` so `SKILL.md` lives at `~/.gemini/config/skills/vassal-vmod-builder/SKILL.md`.

---

## Companion Skill / 配套技能

- **[`vassal-wargame-ai`](https://github.com/0708silvie/vassal-wargame-ai)** — Game-agnostic engineering guide for adding embedded Java solo-play AI opponents, rulebook-first sandbox strategy co-tuning, bidirectional human-vs-AI workflows, and `Vengine.jar` regression tests inside any VASSAL 3.8.x `.vmod`.
