# Mode B — Modify, Localize, Enhance or Fuse an Existing `.vmod`

Use this playbook when starting from an **existing `.vmod`** (community module, English original, or legacy version) and upgrading it with localization, automation, CRT panels, FoW, TurnTracker, bug fixes, or custom Java engine fusion.

---

## 7-Stage Patching Pipeline

### Stage 1 — Unpack & Inventory (Never Modify Blindly)
Unpack the source `.vmod` read-only into a scratch folder and record:
- `buildFile.xml`: `VassalVersion`, exact `PlayerRoster` `<entry>` side strings (**DO NOT rename sides** without updating every `Obscurable` and `PrivateMap`!), `GlobalOptions`, `PrototypesContainer`, `GlobalProperties`, all `Map`/`PrivateMap` windows, `ZonedGrid`/`HexGrid`/`RegionGrid` XML tags.
- `PieceSlot` catalog: **every existing `gpid`**, `entryName`, `emb2;` step layers (exact name token like `;StepLayer;`), base prototype chains, marker types (`AS`/`PA`/`TA`/`HQ`, etc.).
- Existing `.vsav` predefined setups: check `!VCSK` XOR-hex encoding, existing UIDs, map names, and board names.
- Custom Java classes (if any): list non-standard `.class` packages inside the `.vmod` ZIP and check `BasicCommandEncoder` subclasses.
- **Scanned PDF rulebooks**: Render pages via PyMuPDF (`dpi=130`) into PNGs rather than reading raw PDFs in one call.

### Stage 2 — Structured Unit Database (`units_db.json`, keyed by `gpid`)
Extract unit stats keyed by existing **`gpid`**:
- Fields: `gpid`, `entryName`, `Side`, `Division`, `Regiment`, `UnitSize`, `UnitType`, `MaxSteps`, `AtkFull`/`AtkRed`, `DefFull`/`DefRed`, `AtkArmor`/`DefArmor`, `ATVal`, `AtkQ`/`DefQ`, `MoveFull`/`MoveRed`, special ratings (`ArtRange`, `ArtBarrage`, etc.).
- **Visually inspect edge-case counter images** from `images/` inside the `.vmod` (e.g., blank left quality box -> **no Attack Quality** -> `AtkQ = 0`; `5 | 6` AT unit -> `AtkQ = 5`).
- Strictly separate distinct unit classes per rulebook (`ARec != AFV`, `HQ != AFV`, `88AA != AA`).

### Stage 3 — Architecture Selection

| Enhancement Goal | Recommended Path |
| :--- | :--- |
| CRT / Fire-Support / Air panel, combat tally, FoW, Hex LOS, TurnTracker, VP stats, localization | **Pure XML + BeanShell** (zero Java class injection; best cross-version portability) |
| Auto movement/supply hex shading, custom `TerrainHexGrid`, chit-pull auto-activation | **Hybrid Java Engine Fusion** — verify target `Vengine.jar` API compatibility with `javap` BEFORE porting `.class` files |

### Stage 4 — Idempotent Read-Only-Source `patch_vmod.py`
Never overwrite the source `.vmod` in place. Each run reads the original `.vmod` and writes a new versioned output `.vmod`:
1. **Preserve ALL existing `gpid`s!** Assign new IDs strictly from `max(existing_gpid) + 1`, and update root `nextPieceSlotId`.
2. **Preserve existing assets & classes**: Copy untouched `images/*`, HTML, and donor `.class` files verbatim (`ZIP_STORED` for PNGs).
3. Update root `version`, `VassalVersion`, `description`, `GlobalOptions` (`chatterHTMLSupport="Always"`, `hotKeysOnClosedWindows="Always"`, `nonOwnerUnmaskable="Never"`).
4. Ensure every `Map`/`PrivateMap` has the full 10-component interactive stack (`map_core_interaction_xml()`), clean broken menus/dice buttons, and deduplicate `Region` entries using exact tag `VASSAL.build.module.map.boardPicker.board.RegionGrid`.
5. Register new `GlobalProperty` nodes with exact `isNumeric`, `min`, `max` (size VP/tally counters >= total possible steps, e.g., `200`, not `99`!), `wrap`, `initialValue`.
6. **Inject OUTER overlay prototypes (do NOT rip out base prototypes or `StepLayer`)**:
   - Unwrap existing slot via `vassal_unwrap_piece()`.
   - Prepend `Marker` stats + `<Side>独立分配` + `<Side>迷雾` (`Obscurable`) + `战斗增强` / `炮兵增强` **OUTSIDE** the original `StepLayer`, leaving legacy selection halos and base prototypes **inside** `StepLayer` (see Z-order diagram in [traits_and_codecs.md](./traits_and_codecs.md)).
   - Re-wrap via `vassal_build_piece()` and update `PieceSlot`.
7. Add any new panel `Map` (`changeFormat="$message$"`!), `SetupStack` controls, `TurnTracker`, `LOS_Thread` (`scale="0"`), and `ToolbarMenu` GKCs.
8. Update `moduledata` inside the output `.vmod`.

### Stage 5 — Synchronize EVERY Bundled `.vsav` Setup
Changing `PieceSlot`s or prototypes does **NOT** automatically update pieces already instantiated inside `.vsav` files!
Use `refresh_vsav_bytes()` from `scripts/vmod_codecs.py`:
- Decodes `!VCSK` XOR-hex `savedGame`.
- For every `+/UID/...` piece whose `gpid` (field index `3` of `BasicPiece` state) exists in your updated `slot_lookup_by_gpid`:
  - Recursively expands all `prototype;` references (`.vsav` stores **expanded** traits, not bare prototype refs!).
  - Preserves original `uid`, map/x/y (`old_bs`), and existing `emb2;` `StepLayer` state (so damaged/flipped opening units stay damaged/flipped!).
- Appends any new panel `<PanelName>BoardPicker\t<PanelName>\t0\t0` + control pieces right before `end_save`.
- Bumps `version` and `VassalVersion` in both `moduledata` and `savedata`.

### Stage 6 — Optional Hybrid Java Engine Fusion Checklist
When porting a custom Java engine (e.g., AVL terrain/activation engine):
1. Check `.class` bytecode compatibility against target `Vengine.jar` using `javap`.
2. Replace `<BasicCommandEncoder/>` with the engine's encoder (e.g., `avl.AvlCommandEncoder`) and copy `.class` packages.
3. Import `terrain.TerrainDefinitions` right after `PlayerRoster`; replace `HexGrid` with `terrain.TerrainHexGrid` (with calibrated `dx/dy/x0/y0`); copy `terrain.TerrainMapShader` entries.
4. Add a hidden `Turn` sync `Map` (`1: Turn` .. `N: Turn`) + `Turn Marker` `SetupStack` + `GlobalProperty` so turn-gated terrain rules trigger automatically.
5. Convert hand windows to `PrivateMap` (`visible="false"`), set `DrawPile faceDown="Always"`, wire `moveKey` on chit-pull & main maps, and add `MassKeyCommand` to reset `Active_Active=="true"`.

### Stage 7 — Real `Vengine.jar` Verification & Rulebook Audit
Run `VerifyVmod.java` ([verify_and_pitfalls.md](./verify_and_pitfalls.md)) checking ALL original + patched `PrototypeDefinition`s, `PieceSlot`s, Z-order (`obs < Badge < StepLayer`), live BeanShell CRT evaluations, and **every** `.vsav` (`null=0`). Then run a chapter-by-chapter rulebook audit (floors, caps, exemptions, rounding, `TurnTracker` wording, `补员` vs `增援`).
