# 9 Proven VASSAL 3.8.4 Automation Recipes

Unified playbook distilled from `工团风暴_v1.0.vmod`, `比利时夏日_v1.2增强版.vmod`, and `功败垂成KV美工版3.0.vmod`.

---

## Recipe 1 — Right-Click Combat Participation Tally
Right-click any unit → `Alt+1/2/3/4` (Atk Full / Atk Half / Def Full / Def Half):
1. Lights up `hl_atk.png`/`hl_def.png` via `CombatRole`.
2. Increments `CRT_AtkStr` or `CRT_DefStr` via `t_set_gp(..., 'I,{CurAtk}')`.
3. Broadcasts live HTML ratio via `t_report(..., no_suppress="true")`.
4. Resets globally from `BTN_RESET` via `t_counter_gkc("", k_rst_clr, k_clr_ct, "{CombatRole>0}")` (`COUNTER|...`) + hidden listener piece `BTN_ZERO_TALLY` setting `CRT_AtkStr=0`, `CRT_DefStr=0`.

## Recipe 2 — Interactive CRT / Fire-Support / Air Combat Panel
Dedicated `<Map>` with background PNG + `panel_layout.json` (`{id, cx, cy, w, h, hb}`) + transparent `hb_WxH.png`:
- **CRITICAL**: Set `moveWithinFormat="" moveToFormat="" createFormat="" changeFormat="$message$"` on the panel `<Map>` so `ReportState` broadcasts fire cleanly!
- **Steppers**: `t_immob` + `t_action_btn` + `t_set_gp(..., "I,+step")` (`min/max` clamped). Non-linear steppers (e.g., `0 / 2 / 3`): `P,{Prop<=2?0:2}` and `P,{Prop==0?2:3}`.
- **Toggles**: `t_set_gp(..., "I,+1", wrap=True)` + `t_label('{Prop==0?"Off":"On"}')`.
- **Manual-override coupling**: When a stepper overrides an auto-scanned mode (`GA_ArmMode`), bind `SetGlobalProperty GA_ArmMode = 0` to the same stepper key.
- **Resolve button**: `t_trigger` fires `[k_roll, k_set_res, k_set_exp, k_rep]` in strict sequence. Mirror controls BOTH as `<SetupStack>` in `buildFile.xml` AND inside every `.vsav`!

## Recipe 3 — Balanced Binary-Search BeanShell Tables & Exact Arithmetic
Linear nested ternaries (`110` levels) hang BeanShell! Always use `balanced_le_tree` / `balanced_eq_tree` (depth `<= 4`):
- Split each CRT column into its own `CalculatedProperty` (`CRT_Col0..CRT_Col10`), then dispatch `CRT_EvalResult = balanced_eq_tree("CRT_FinalCol", col_names, 0)`.
- **Integer cross-multiplication for odds**: `CRT_AtkStr*2 >= CRT_DefStr*3` instead of `1.5` float division.
- **Tenths (`×10`) integer arithmetic for fractional modifiers**: Store `EffAtkTenths`, clamp non-zero modified strength with `Math.max(10, ...)` (`1.0` floor, NOT `1`!), sum across units, then `Math.floor(sum / 10.0)`.

## Recipe 4 — One-Click Map Tally, Pool Stats & VP Accounting
- **Always use 3-argument `Sum()` across maps**: `Sum("EffAtkTenths","{CombatRole==1||CombatRole==2}","地图")` (2-arg `Sum()` silently returns `0`!).
- **Zone pool tallies via `<DoActionButton>`** (use `xattr_esc()` so `"` becomes `&quot;`!):
  `CountZone("东线兵力池","战役地图","UnitType")` and `SumZone("CurAtk","东线兵力池","战役地图")`.
- **Dead-pool + on-map partial losses for VP**: `SumZone("LostSteps","DeadPool","DeadBoard") + Sum("MapLost","{MapLost>0}","MainMap")` (size GP `max` >= total steps, e.g., `200`).
- **Distinct division counting (no arrays)**: Append wrapped tokens `",3Pz,,4Pz,"` into a string GP:
  `{Divs.contains(","+EffDiv+",")?Divs:(Divs+","+EffDiv+",")}` -> count `(s==""?0:(s.length()-s.replace(",,","").length())/2+1)`.
- **Independent units (`Division=="Ind"`)**: Attach `AssignedDiv` `DynamicProperty`; compute `EffDiv = (Division=="Ind"?AssignedDiv:Division)`.
- **Remote vs direct combatants**: Never mix remote DRM/CR support roles into combat strength, armor/AT, engineer, or multi-division scans; isolate Air-only DRMs from artillery waves.

## Recipe 5 — Atomic Race-Free Conditional Toggle Triggers (`Prev*` Snapshot)
Two conditional `TriggerAction`s (`{X==0}` -> set `1`, `{X==1}` -> set `0`) fired by one keystroke **undo each other** sequentially!
Safe snapshot pattern (e.g., `OutOfAmmo` <-> 90° rotation):
1. Hidden `DynamicProperty` `PrevAmmo` with command `SavePrev` = `P,{OutOfAmmo}`.
2. Parent menu `TriggerAction` fires `[SavePrev, DoEmpty, DoFull]`.
3. `DoEmpty` checks `{PrevAmmo==0}` -> `[SetAmmo1, RotateCWIfZero]`.
4. `DoFull` checks `{PrevAmmo==1}` -> `[SetAmmo0, RotateCCWIfRot]`.
5. Compute `EffOutOfAmmo = (OutOfAmmo==1||Facing_Facing!=1?1:0)` so even manual rotation stays in sync.

## Recipe 6 — Anti-Leak Secret Operations & Single-Side FoW
- `GlobalOptions nonOwnerUnmaskable="Never"`.
- **PrivateMap per side**: `side="<ExactSide>" visible="false" moveWithinFormat="" moveToFormat="" createFormat="" changeFormat=""`.
- **Obscurable as outermost trait (`traits[0]`)**: `displayStyle='I'` (owner sees unit + badge; opponent sees only `backImg`), `access='sides:<ExactSide>'`.
- **Secret chits / mission markers**: Generic piece & mask names (NEVER put `0..6` or mission type in `BasicName`/`entryName`), **NO `FlipLayer` (`Ctrl+F`)**, and **`PanelWidget`** icon-only trays in `PieceWindow`.

## Recipe 7 — Exact Hex-Grid `LOS_Thread`
In VASSAL 3.8.4, `scale > 0` divides pixel distance (wrong for hexes!). Set **`scale="0"`** so VASSAL delegates to `HexGrid.range()`:
```xml
scale="0" snapStart="true" snapEnd="true" snapLOS="true" drawRange="true"
round="Nearest whole number" persistence="Ctrl-Click &amp; Drag" global="Always"
```

## Recipe 8 — `TurnTracker` Conditional Reminders & Phase Recovery GKCs
- Nest `<ListTurnLevel>` (`TurnName` → `PhaseName`).
- Guard conditional `<TurnGlobalHotkey>` reminders explicitly (e.g., `{TurnName.contains("AM")&&PhaseName=="指挥阶段(仅AM)"}` or `{TurnName.contains("[海]")&&PhaseName=="1. 管理阶段"}`).
- Group cleanup buttons inside `<ToolbarMenu>`: clear disrupted, reset vehicle move mode, clear air missions/restricted, recall deployed air units (filtering out destroyed/future-turn reinforcement pools), refill HQ ammo.

## Recipe 9 — Hybrid Custom Java Engine & Chit-Pull Fusion (Mode B)
1. Check `.class` compatibility with `javap` against target `Vengine.jar`; replace `BasicCommandEncoder` with engine encoder (e.g., `avl.AvlCommandEncoder`).
2. Copy `terrain.TerrainDefinitions` right after `PlayerRoster`, swap `HexGrid` -> `terrain.TerrainHexGrid`, copy `terrain.TerrainMapShader` entries.
3. Add a hidden `Turn` sync `Map` (`1: Turn` .. `N: Turn`) + `Turn Marker` `SetupStack` + `GlobalProperty` for turn-gated terrain rules.
4. Set faction hand windows to `PrivateMap` (`visible="false"`), `DrawPile faceDown="Always"`, wire `moveKey` for auto-activation, and add a `MassKeyCommand` to deactivate all active units.
