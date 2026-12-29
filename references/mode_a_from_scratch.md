# Mode A — Build a VASSAL 3.8.4 `.vmod` From Scratch

Use this playbook when starting from a **rulebook + map + counter artwork/data** (no existing `.vmod`).

---

## 7-Stage Pipeline

### Stage 0 — Rulebook & Requirements Inventory
Read `.docx` XML (`word/document.xml`) or render multi-page scanned PDFs to PNG via PyMuPDF (`dpi=130`). Before writing code, lock down:
- **Exact playable side names** (e.g., `["帝国公约", "第三国际"]`) — used identically by `PlayerRoster`, `PrivateMap`, and `Obscurable`.
- **Windows / Maps**: Main map, per-side `PrivateMap` (if hidden allocation exists), Reinforce/Dead Pool board, Combat Panel, optional Air/Fire-Support Panel.
- **Unit & Marker Taxonomy**: `Inf1`, `Inf2` (2-face), 4-face vehicles (`Full/Dmg × Combat/Move`), `HQ` (`Ammo` + `AoE`), `Air`, global/track markers, status badges, optional units, secret markers.
- **Tables & Automation Scope**: CRT matrix, modifier caps/floors, air/artillery formulas, TurnTracker phases & conditional reminders, pool tally zones, recovery GKCs.

### Stage 1 — Visual Assets & Exact Coordinate Spec (`assets/images/`)
- **Main map (`150–200 DPI`, e.g. `4677×6622`)**: Derive `GRID_X0`, `GRID_Y0`, `GRID_DX`, `GRID_DY` mathematically from your map generator (never eyeball).
- **Consistent sizing**: Land `96×96`, Air `74×74`, Markers `68×68`, overlay badges `<= 32px` offset to corners so they never cover combat/movement numbers.
- **Secret backs & hitboxes**: Neutral faction-only back PNGs (`mk_<side>_back.png`), `hl_atk.png`/`hl_def.png`, transparent panel hitboxes `hb_WxH.png`.
- **Panel layouts**: Render `combat_panel.png` / `air_panel.png` programmatically and export `panel_layout.json` (`{id, cx, cy, w, h, hb}`) so button XML never drifts from artwork.
- **Player Aid Charts & Help**: `chart_01..0N.png` + `Intro.html`.

### Stage 2 — Structured Counter & Setup Database (`inventory.json`)
- `land[]`: `name`, `faction`, `nation_code`, `nation_zh`, `army`, `unit_type`, `faces`, `stats` (`atk_fc..mp_dm`, `hq_range`).
- `air[]`: `faction`, `nation`, `aircraft`, `role`, `full_stats`, `dmg_stats`, `img_full`, `img_dmg`, `start_qty`, `reinf` (`{"T2": 1, ...}`).
- `markers[]`: `id`, `title`, `category` (`global`/`ground`/`status`/`air`/`air_mission`/`cas_pool`/`artillery`), `img`, `is_back`, `pair_back`, `px`.

### Stage 3 — Complete `buildFile.xml` Skeleton

```xml
<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<VASSAL.build.GameModule name="MyGame" version="1.0" VassalVersion="3.8.4"
  description="Module description" nextPieceSlotId="2000">
  <VASSAL.build.module.BasicCommandEncoder/>
  <VASSAL.build.module.Documentation>
    <VASSAL.build.module.documentation.HelpFile fileName="Intro.html" fileType="archive" title="Quick Start"/>
    <VASSAL.build.module.documentation.AboutScreen fileName="combat_panel.png" title="About"/>
  </VASSAL.build.module.Documentation>
  <VASSAL.build.module.GlobalOptions autoReport="Always" chatterHTMLSupport="Always"
    hotKeysOnClosedWindows="Always" nonOwnerUnmaskable="Never"
    playerIdFormat="$PlayerName$" promptString="Opponents can unmask my pieces"/>
  <!-- CRITICAL: sides MUST be <entry> children, NOT an attribute! -->
  <VASSAL.build.module.PlayerRoster buttonIcon="" buttonKeyStroke="" buttonText="Switch Side" buttonToolTip="Choose side">
    <entry>SideA</entry>
    <entry>SideB</entry>
  </VASSAL.build.module.PlayerRoster>
  <VASSAL.build.module.Chatter/>
  <VASSAL.build.module.KeyNamer/>
  <VASSAL.build.module.properties.GlobalProperties>...</VASSAL.build.module.properties.GlobalProperties>
  <VASSAL.build.module.PrototypesContainer>...</VASSAL.build.module.PrototypesContainer>
  <!-- Maps, PrivateMaps, PieceWindow, TurnTracker, ChartWindow, Inventory, ToolbarMenu, DiceButton, PredefinedSetup -->
</VASSAL.build.GameModule>
```

#### Mandatory 10-Component Interactive Stack on EVERY `<Map>` & `<PrivateMap>`
Call `map_core_interaction_xml()` from `scripts/vmod_codecs.py`:
`ForwardToKeyBuffer`, `Scroller`, `ForwardToChatter`, `MenuDisplayer`, `MapCenterer`, `StackExpander`, `PieceMover`, `KeyBufferer`, `GlobalProperties`, `SelectionHighlighters` (+ `HighlightLastMoved` except on button panels).

Recommended main map utilities: `ImageSaver` (`icon="/images/camera.gif"` built into `Vengine.jar`), `HidePiecesButton`, `GlobalMap` (`scale="0.06"`), `Flare` (`flareKey="keyAlt"`), `Zoomer`, `LOS_Thread` (`scale="0"`), `CounterDetailViewer`, `MassKeyCommand`.

#### Reporting Format Matrix (Critical!)

| Window Type | `moveWithinFormat` | `moveToFormat` | `createFormat` | `changeFormat` |
| :--- | :--- | :--- | :--- | :--- |
| Main Map / Reinforce-Dead Board | `"$pieceName$ 移动: $previousLocation$ → $location$"` | `"$pieceName$ 进入: $previousLocation$ → $location$"` | `"$pieceName$ 部署于 $location$"` | *(omit)* |
| **PrivateMap** (anti-leak) | `""` | `""` | `""` | `""` |
| **Combat / Air Panel** | `""` | `""` | `""` | **`"$message$"`** *(REQUIRED for `ReportState`!)* |

#### Exact `HexGrid`, `ZonedGrid`, and `RegionGrid` Tags & Math
- Zone: `VASSAL.build.module.map.boardPicker.board.mapgrid.Zone`
- HexGrid: `VASSAL.build.module.map.boardPicker.board.HexGrid`
- HexGridNumbering: `VASSAL.build.module.map.boardPicker.board.mapgrid.HexGridNumbering`
- RegionGrid: `VASSAL.build.module.map.boardPicker.board.RegionGrid` *(NOT `mapgrid.RegionGrid`!)*
- Region: `VASSAL.build.module.map.boardPicker.board.Region`

Flat-top scaling from high-res render `(W_high, H_high)` -> VMOD `(W_vmod, H_vmod)` (`SX = W_vmod/W_high`, `SY = H_vmod/H_high`):
- `dx = 1.5 * R_HEX * SX`, `dy = sqrt(3) * R_HEX * SY`, `x0 = GRID_X0_HIGH * SX`, `y0 = GRID_Y0_HIGH * SY`
- Split multi-marker track cells (`T1-回合` at `0.30*col_w`, `T1-天气` at `0.70*col_w`) so markers never overlap.

### Stage 4 — `PieceWindow`, `TurnTracker`, `ChartWindow`, `Inventory`
- Use `TabWidget` -> `ListWidget` for normal units; use **`PanelWidget`** (`fixed="true" nColumns="4"`) for secret markers so players pick by icon without leaking text names.
- Nest `<ListTurnLevel>` (Turn -> Phase) inside `<TurnTracker>`, plus `<TurnGlobalHotkey>` conditional reminders.
- `Inventory`: `leafFormat="$BasicName$ [$InvStat$]"` driven by a `CalculatedProperty` `InvStat`.
- `PredefinedSetup`: always include both a blank setup (`useFile="false"`) and `T1_setup.vsav` (`useFile="true"`).

### Stage 5 — Moderate Automation Layer
Apply recipes from [automation_recipes.md](./automation_recipes.md) (Combat Tally, CRT/Air Panel, Anti-Leak Boards, Recovery GKCs, `SumZone`/`CountZone` tallies).

### Stage 6 — Generate `T1_setup.vsav` & Package `.vmod`
- Build `vsav_cmds`: `"begin_save"`, `"<MapName>BoardPicker\t<BoardName>\t0\t0"`, expanded pieces (via `expand_traits()`), panel `BoardPicker` + `SetupStack` controls, `"end_save"`.
- Encode via `build_vsav_bytes()`. Offset intentionally co-located markers (e.g., `vp_tens` `(-10,-6)`, `vp_ones` `(+10,+6)`).
- Package `.vmod` ZIP: **`ZIP_STORED`** for `images/*`; **`ZIP_DEFLATED`** for `buildFile.xml`, `moduledata`, `T1_setup.vsav`, `Intro.html`.

### Stage 7 — Verify & Polish
Run `VerifyVmod.java` ([verify_and_pitfalls.md](./verify_and_pitfalls.md)) until `0` failures, exit code `0`, then spot-check visual layout and terminology.
