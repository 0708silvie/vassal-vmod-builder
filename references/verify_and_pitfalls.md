# `VerifyVmod.java` Blueprint & Top 25 Real-World VASSAL 3.8.4 Pitfalls

## 1. Windows PowerShell 5.1 Compile & Run Commands

`Vengine.jar` bundles BeanShell (`bsh.Interpreter`). Always pass UTF-8 flags and **do NOT pass `-Djava.awt.headless=true`** (causes `HeadlessException` in `GameModule`).

```powershell
javac -encoding UTF-8 -cp "D:\VASSAL-3.8.4\lib\*" VerifyVmod.java
java "-Dfile.encoding=UTF-8" -cp ".;D:\VASSAL-3.8.4\lib\*" VerifyVmod "C:\path\to\Module.vmod"
```

---

## 2. Unified 10-Point `VerifyVmod.java` Checklist

Gate criteria: **`0` failures, exit code `0`**.

1. **MetaData**: `MetaDataFactory.buildMetaData(vmodFile)` matches `name`, `version`, `vassalVersion`.
2. **Real `GameModule.init()`**: Register stub `MenuManager` (`new JMenuBar()` + `new MenuBarProxy()`) before `GameModule.init(new GameModule(new DataArchive(vmodPath)))`.
3. **XML Tag & Attribute Reflection**: Parse `buildFile.xml`, instantiate every component class (skip `GameModule`, `PrototypeDefinition`, `PieceSlot`, `entry`), assert every attribute is in `((AbstractConfigurable) inst).getAttributeNames()`.
4. **`PlayerRoster` Sides**: Reflect `sides` field on `PlayerRoster`; assert exact side names loaded from `<entry>` children.
5. **Interactive Map Stacks & Privacy**: Verify EVERY `Map`/`PrivateMap` has all 9+ core interaction components (`PieceMover`, `KeyBufferer`, `MenuDisplayer`, `ForwardToKeyBuffer`, `Scroller`, `ForwardToChatter`, `StackExpander`, `MapCenterer`, `SelectionHighlighters`). Assert `PrivateMap`s and combat panels have `moveWithinFormat=""`, `moveToFormat=""`, `createFormat=""`, and panels have `changeFormat="$message$"`.
6. **Symmetric `SequenceEncoder` Unwrap & 3-Layer Decode** (essential in Mode B): `new SequenceEncoder.Decoder(str, '/')` yields **exactly 4 tokens** (`+`, `uid`, `types`, `states`); peel `\t` symmetrically (`states.size() == types.size() + 1`). Decode `PROP;` / `setprop;` (`,`:`:`,), assert balanced `()`/`{}`, no raw expression garbage in menu labels, and every `Sum(` has >= 2 commas.
7. **Z-Order & Anti-Leak Audit**: Confirm `obs < CombatBadge < StepLayer` on sampled units; verify secret markers have `Obscurable`, NO `FlipLayer`, and generic non-leaking names.
8. **Grids & Snaps**: Attach boards with `map.setBoards(Collections.singletonList(board))`, verify sample `HexGrid` coords and `RegionGrid` snaps (`+5,+5` offset snaps back to region name), assert `LOS_Thread scale="0"`, and verify zero duplicate `Region` names.
9. **Live Trait, Tally & Panel Execution**: Fire `keyEvent()` on `Inf2`/`Arm4` (check `Disrupted`, `SupplyState`, `StateIdx`), `PlaceMarker`, `SendToLocation` (`.execute()` command before `getPosition()`!). Evaluate `DoActionButton` `SumZone`/`CountZone` via `BeanShellExpression.createExpression(...).evaluate(null)` (pass `null`, NOT `true`!). Fire `BTN_RESOLVE` + Air/FS buttons and assert `Chatter.DisplayText` output. Test **100% of CRT cells** (`< 5000 ms`).
10. **`.vsav` Full Round-Trip**: Decode every `.vsav` (`!VCSK`), split on `\u001b`, call `gm.decode(cmd)` on every entry (`null == 0`), and verify distinct Turn/Weather marker coordinates.

---

## 3. Top 25 Real-World VASSAL 3.8.4 Pitfalls & Verified Fixes

| # | Symptom / Failure | Root Cause | Verified Fix |
| :--- | :--- | :--- | :--- |
| 1 | Maps load but nothing drags or right-clicks | Missing `PieceMover` / `MenuDisplayer` / `KeyBufferer` etc. | Inject `map_core_interaction_xml()` on **every** `Map` & `PrivateMap` |
| 2 | `PlayerRoster` has 0 sides (`sides=[]`) | Sides placed in attribute instead of `<entry>` children | Use `<entry>SideA</entry><entry>SideB</entry>` |
| 3 | `SAXParseException` on `DoActionButton`/`GlobalKeyCommand` | Python `xml_escape()` does **NOT** escape `"` | Use `xattr_esc(s) = xml_escape(s, {'"': '&quot;'})` |
| 4 | `ReportState`/`TriggerAction` skips or truncates keys | Literal commas inside `NamedKeyStroke` (`57345,0,KEY`) | Comma-escape via `v_se_encode_list(keys, ',')` (`t_report`, `t_trigger`) |
| 5 | `BTN_RESOLVE` / Air buttons run silently (no Chatter) | `changeFormat=""` on panel `<Map>` suppresses `ReportState` | Keep `move*/createFormat=""` and set **`changeFormat="$message$"`** on panels |
| 6 | `CounterGlobalKeyCommand` returns null / fails | Invalid `GKCtype` `PIECE|...` | Use **`COUNTER|false|MAP|||||0|0||false|||EQUALS||`** |
| 7 | `IllegalStateException: 特性没有状态=mark;...` | Unescaped `/` inside expressions split outer `+/uid/t/s`, or `mark;` used `;` | Escape `/` solely in `vassal_build_piece`; use `,` inside `mark;` |
| 8 | Right-click menu shows garbage (`EffAtk)}`, `"+Div+"`) | Missing 3-layer `,`/`:` escaping in `PROP;`/`setprop;` | Always encode via `encode_dyn_cmds()` |
| 9 | Panel `Labeler` renders blank | Put drawn expression in field 12 (`nameFormat`) instead of `state` | Pass drawn expression as `state` (2nd tuple item); field 12 = `$pieceName$` |
| 10 | Status badge stays visible when prop == `0` | Follow-prop `emb2;` lacked blank level 1 | Prepend `""` to `img_list` and set `first_val="0"` |
| 11 | `BasicPiece` artwork leaks around transparent corners | `img0` left non-empty when `StepLayer` draws full face | Pass `img0=""` whenever `StepLayer` (`emb2;`) is active |
| 12 | `Obscurable` fails to hide badges/missions | Placed inside `StepLayer` or badge traits | Place `Obscurable` as **outermost** trait (`traits[0]` or above badges) |
| 13 | Secret marker leaks value | Value in name, `FlipLayer` enabled, or `PrivateMap` reporting on | Generic name, NO `FlipLayer`, `PanelWidget`, silent `PrivateMap`, `nonOwnerUnmaskable="Never"` |
| 14 | `ClassNotFoundException` on `RegionGrid` / `Zone` | Wrong XML tag package | Use `...board.RegionGrid`, `...board.Region`, `...board.mapgrid.Zone` |
| 15 | Duplicate `Region` not cleaned by patch script | Searched wrong tag `board.mapgrid.RegionGrid` | Match `VASSAL.build.module.map.boardPicker.board.RegionGrid` |
| 16 | Initial Turn & Weather markers stack completely on top | Shared single region center | Split into `T1-回合`/`T1-天气`; offset co-located tokens by `±(10,6)` |
| 17 | BeanShell CRT hangs or StackOverflows | Linear nested ternary chain (depth 15–30+) | Use `balanced_le_tree` + `balanced_eq_tree` (depth `<= 4`) + per-col `calcProp` |
| 18 | Odds/ratios wrong (`1.5:1` / `3:2`) | Integer division truncates in BeanShell | Cross-multiply (`Atk*2 >= Def*3`) |
| 19 | `Sum()` / `VP_*` always returns `0` | Used 2-arg `Sum(prop, expr)` across windows | Always use 3-arg `Sum(prop, expr, "MapName")` or `SumZone(...)` |
| 20 | Toggle trigger flips then immediately flips back | Two conditional triggers reacted to same key sequentially | Snapshot `Prev*` first via `DynamicProperty` before conditional triggers |
| 21 | Rotating artillery 90° manually leaves AT active | `FreeRotator` decoupled from `OutOfAmmo` | Reference `<name>_Facing != 1` inside `EffOutOfAmmo` |
| 22 | `LOS_Thread` displays pixel distance instead of hexes | `scale > 0` divides pixels by scale | Set **`scale="0"`** so VASSAL delegates to `HexGrid.range()` |
| 23 | New features vanish in preset setups | Updated `buildFile.xml` but forgot `.vsav` | Run `refresh_vsav_bytes()` on **every** `.vsav` and inject panels before `end_save` |
| 24 | `emb2;` / `placemark;` corrupts piece on load | Missing trailing empty fields | Enforce exact **34 fields** (`emb2;`) and **16 fields** (`placemark;`) |
| 25 | `VerifyVmod.java` fails with `HeadlessException`, `SumZone==0`, or compile error | Used `-Djava.awt.headless=true`, omitted `setBoards()`, didn't `.execute()`, or passed `true` to `.evaluate()` | Omit headless flag; call `map.setBoards(...)` & `cmd.execute()`; pass `null` to `.evaluate(null)` |
