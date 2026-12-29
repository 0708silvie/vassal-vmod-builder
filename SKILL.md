---
name: vassal-vmod-builder
description: >-
  Dual-mode VASSAL 3.8.4 wargame module (.vmod and .vsav) engineering skill: build complete,
  moderately automated modules FROM SCRATCH out of a rulebook, map, and counter artwork/data,
  OR modify, localize, automate, fix, refresh .vsav setups, fuse custom Java engines, and audit
  EXISTING .vmod modules. Uses deterministic Python builders, exact SequenceEncoder codecs,
  interactive BeanShell CRT/air/fire-support panels, anti-leak FoW/private boards, TurnTracker,
  GKC recovery/VP tallies, and real Vengine.jar end-to-end verification.
---

# VASSAL `.vmod` All-in-One Builder & Enhancer

A complete, self-contained engineering kit for **both creating VASSAL 3.8.4 modules from zero AND upgrading/patching existing `.vmod` archives**. Distilled from production builds of **`工团风暴_v1.0.vmod`** (from-scratch full module, `492/492` engine checks), **`比利时夏日_v1.2增强版.vmod`** (pure XML + BeanShell full enhancement), and **`功败垂成KV美工版3.0.vmod`** (hybrid Java engine fusion).

## Mode Router — Pick Your Path First

| Scenario | What You Have | Follow This Manual |
| :--- | :--- | :--- |
| **Mode A — Build From Scratch** | Rulebook (`.docx`/PDF) + map image/data + counter artwork/stats | [references/mode_a_from_scratch.md](./references/mode_a_from_scratch.md) |
| **Mode B — Modify / Enhance Existing `.vmod`** | Existing `.vmod` (plus optional updated rulebook or donor Java engine `.vmod`) | [references/mode_b_modify_existing.md](./references/mode_b_modify_existing.md) |

---

## Core Engineering Principles

1. **Deterministic Python builds (never hand-edit raw XML or piece strings)**:
   - Mode A: single-source `inventory.json` + `panel_layout.json` + `build_vmod.py`.
   - Mode B: read-only source `.vmod` + idempotent `patch_vmod.py` preserving all existing `gpid`s, images, HTML, and custom `.class` packages.
2. **Exact VASSAL 3.8.4 codecs**: Import [scripts/vmod_codecs.py](./scripts/vmod_codecs.py) for `xattr_esc` (escaping `"` as `&quot;`), symmetric `SequenceEncoder` wrap/unwrap, 34-field `emb2`, 16-field `placemark`, comma-escaped `report`/`macro` keystrokes, `COUNTER|` target GKCs, and `!VCSK` `.vsav` encode/decode/refresh.
3. **Interaction stack first, automation second**: Every `Map` / `PrivateMap` MUST carry the full 10-component interactive stack (`map_core_interaction_xml()`), or drag/drop, right-click menus, stack expand, and panel `ActionButton`s silently fail.
4. **Moderate, high-ROI automation**: Automate repetitive bookkeeping (combat participation tally, balanced BeanShell CRT/FS/air panels, anti-leak secret boards, recovery GKCs, `SumZone`/`CountZone` tallies) while keeping board state transparent and manually overridable.
5. **Mandatory real-engine verification**: Never ship an unverified `.vmod`. Compile and run `VerifyVmod.java` against the target `Vengine.jar` (`0` failures, exit code `0`).
6. **Rulebook compliance audit**: Cross-check every CRT cell, modifier cap/floor, exception, rounding rule, and turn reminder against the official rulebook and player aid charts.

---

## Quick-Start Overview

### Mode A — From Scratch (7 Stages)
1. **Inventory rulebook** -> sides, maps, unit types, markers, CRT/tables, secret info, automation scope.
2. **Prepare assets & exact coordinates** -> 150–200 DPI map + exact `GRID_X0/Y0/DX/DY`, uniform counter/marker PNGs, badges, `combat_panel.png`/`air_panel.png` + `panel_layout.json`, charts, `Intro.html`.
3. **Build `inventory.json`** -> land, air (`start_qty`/`reinf`), and markers (`is_back`/`pair_back`).
4. **Assemble `build_vmod.py`** using `scripts/vmod_codecs.py` (`PlayerRoster` `<entry>` sides, mandatory map stack, `ZonedGrid`+`HexGrid`+`RegionGrid`, `PrototypesContainer`, `PieceWindow`, `TurnTracker`, `ChartWindow`, `Inventory`, `ToolbarMenu`, `PredefinedSetup`).
5. **Wire automation recipes** from [references/automation_recipes.md](./references/automation_recipes.md).
6. **Generate `T1_setup.vsav`** via `build_vsav_bytes()` (include panel `BoardPicker` + control pieces; offset co-located markers).
7. **Verify & polish** via `VerifyVmod.java` ([references/verify_and_pitfalls.md](./references/verify_and_pitfalls.md)).

### Mode B — Modify / Enhance Existing `.vmod` (7 Stages)
1. **Unpack & inspect** -> exact `PlayerRoster` sides, `max(gpid)`, existing `emb2`/`StepLayer`, prototype chains, `ZonedGrid`/`RegionGrid`, `.vsav` `!VCSK` format, scanned PDFs via PyMuPDF (`dpi=130`).
2. **Model `units_db.json` keyed by `gpid`** -> visually verify edge-case counter art (e.g., blank `AtkQ` = `0`).
3. **Choose architecture** -> Pure XML + BeanShell enhancement vs Hybrid Java engine fusion (`javap` API check first).
4. **Write idempotent `patch_vmod.py`** -> keep ALL existing `gpid`s intact (`nextPieceSlotId = max + 1`); inject **outer overlay prototypes** outside original `StepLayer`; preserve donor images/classes; inject new panels/menus/GKCs.
5. **Refresh every bundled `.vsav`** via `refresh_vsav_bytes()` -> preserve UID, position, and current `StepLayer` flip state while upgrading expanded traits and injecting new panel `BoardPicker`s before `end_save`.
6. **Verify in real `Vengine.jar`** -> symmetric unwrap, 3-layer `PROP`/`setprop`, Z-order (`obs < Badge < StepLayer`), live BeanShell CRT + `.vsav` `gm.decode()` (`null=0`).
7. **Rulebook compliance audit** -> check floors (`10` tenths = `1.0`), caps, exemptions, TurnTracker wording, and re-verify to exit code `0`.

---

## Bundled Files
- [scripts/vmod_codecs.py](./scripts/vmod_codecs.py) — Self-contained VASSAL 3.8.4 `SequenceEncoder` wrap/unwrap, 26 verified trait builders, balanced BeanShell trees, XML helpers, and `.vsav` `!VCSK` builder + refresher.
- [references/mode_a_from_scratch.md](./references/mode_a_from_scratch.md) — Complete from-scratch playbook, `buildFile.xml` skeleton, `HexGrid`/`RegionGrid` math, window configs, and ZIP packaging.
- [references/mode_b_modify_existing.md](./references/mode_b_modify_existing.md) — Complete existing-module patching playbook, GPID preservation, outer-prototype injection, `.vsav` refresh, and Java engine fusion.
- [references/traits_and_codecs.md](./references/traits_and_codecs.md) — Escaping layers, Mode A & Mode B Z-order diagrams, keystroke table, all 26 trait builders, and 4-face vehicle pattern.
- [references/automation_recipes.md](./references/automation_recipes.md) — 9 unified automation recipes (Combat Tally, CRT/Air Panels, Balanced Trees, Map Tally/VP, Atomic `Prev*` Triggers, Anti-Leak/FoW, Hex `LOS_Thread`, `TurnTracker`/GKCs, Java Engine/Chit-Pull).
- [references/verify_and_pitfalls.md](./references/verify_and_pitfalls.md) — Unified 10-point `VerifyVmod.java` blueprint, PowerShell 5.1 commands, and 25 real-world VASSAL 3.8.4 pitfalls & fixes.
