# Traits, Z-Order & `SequenceEncoder` Codecs (VASSAL 3.8.4)

## 1. `SequenceEncoder` Escaping Layers

Always escape strictly at the layer that owns the delimiter — **never** pre-escape `/` inside BeanShell expressions.

| Layer | Delimiter | Helper (`scripts/vmod_codecs.py`) | Where Used |
| :--- | :--- | :--- | :--- |
| Outer piece command | `/` | `v_se_encode_list(['+', uid, t, s], '/')` | `AddPiece` (`+/uid/type/state`) |
| Decorator chain | `\t` | `vassal_wrap` / `vassal_unwrap_piece` | Stacking traits around `BasicPiece` |
| Trait fields | `;` | `se_join(fields, ';')` | All traits (`emb2`, `macro`, `report`, `PROP`, `setprop`) |
| Nested keystroke list | `,` | `v_se_encode_list(keys, ',')` | `report;` watchKeys, `macro;` actionKeys & watchKeys |
| Dynamic command list | `,` → `:` → `,` | `encode_dyn_cmds([(lbl, key, 'MODE,expr')])` | `PROP;` (`DynamicProperty`) & `setprop;` (`SetGlobalProperty`) |
| XML attribute quotes | `"` → `&quot;` | `xattr_esc(s)` / `xml_attr(d)` | **MANDATORY** whenever XML attrs contain `"` |

> **Critical**: `NamedKeyStroke` values like `57345,0,KEY` contain literal commas. `report;` and `macro;` MUST comma-escape each keystroke (`t_report()` and `t_trigger()` handle this automatically).

---

## 2. Z-Order Architecture (Outermost Draws ON TOP)

`vassal_build_piece(traits, bt, bs)` orders traits **OUTERMOST (`traits[0]`) → INNERMOST (`traits[-1]`) → `BasicPiece`**. VASSAL **draws innermost first, outermost last (on top)**.

### Mode A (From Scratch)
```text
[0] Obscurable (obs;)                  <-- Topmost: hides everything inside when masked
[1] Status / Combat Badges             <-- Disrupted / OOS / Isolated / hl_atk / hl_def
[2] Marker / CalcProp / DynProp / Triggers / SetGP / ReportState / SubMenu / SendTo / Delete
[3] StepLayer (emb2; 2-face or 4-face) <-- Main unit artwork (pass img0="" on BasicPiece!)
Bottom: BasicPiece (piece;;;;<name>)
```

### Mode B (Patching Existing `.vmod`)
```text
[0] Marker (injected unit stats)
[1] prototype;<Side>独立分配           <-- Only for Division=="Ind"
[2] prototype;<Side>迷雾               <-- Obscurable FoW cover (topmost visual!)
[3] prototype;战斗增强 / 炮兵增强      <-- MovementMarkable + Status Badges + CalcProps + Triggers
[4] StepLayer (ORIGINAL emb2; image)   <-- Preserved untouched!
[5] ORIGINAL base prototypes / selection halos / legacy menus (glow stays UNDER StepLayer!)
Bottom: ORIGINAL BasicPiece (preserve gpid & UID!)
```

---

## 3. Keystroke Encoding Table

| Shortcut | Code | Helper |
| :--- | :--- | :--- |
| `Ctrl+<X>` | `f"{ord(X)},130"` | `key_ctrl("F")` → `"70,130"` |
| `Alt+<X>` | `f"{ord(X)},520"` | `key_alt("1")` → `"49,520"` |
| `Ctrl+Shift+M` | `"77,195"` | Direct literal (e.g., `MassKeyCommand` `buttonHotkey`) |
| NamedKeyStroke | `f"57345,0,{NAME}"` | `named_key("CRT_RESOLVE_CLICK")` |

---

## 4. Complete 26 Trait Builders (`scripts/vmod_codecs.py`)

| Function | Prefix | Critical Notes |
| :--- | :--- | :--- |
| `t_marker(keys, vals)` | `mark;` | Comma-delimited keys & vals; `len(keys) == len(vals)` |
| `t_calc(name, expr, desc)` | `calcProp;` | Bare BeanShell expression (no `{}` wrapper) |
| `t_dyn(name, init, cmds, is_num, vmin, vmax, wrap)` | `PROP;` | Per-piece mutable state; `MODE` = `'P'` (set) or `'I'` (inc/dec) |
| `t_set_gp(name, cmds, is_num, vmin, vmax, wrap, level="Module")` | `setprop;` | Wrap BeanShell in `{...}`, e.g. `'I,{CurAtk}'`, `'P,{Random(6)}'` |
| `t_trigger(name, label, key, action_keys, match="", watch="")` | `macro;` | Comma-escapes `action_keys` & `watch_keys`; `match` uses `{expr}` |
| `t_report(watch_keys, fmt, desc, no_suppress)` | `report;` | Comma-escapes `watch_keys`; do NOT mix `$prop$` and `{expr}`; panel needs `changeFormat="$message$"` |
| `t_counter_gkc(cmd, key, global_key, filter)` | `globalkey;` | Default target uses **`COUNTER|false|MAP|||||0|0||false|||EQUALS||`** (NOT `PIECE|`) |
| `t_action_btn(key, w, h, desc)` | `button;` | Centered invisible hitbox matching `hb_WxH.png` |
| `t_immob(desc)` | `immob;;V;R;` | `V`=selectable (clicks fire!), `R`=never move |
| `t_label(expr, font_size, fg, bg, ...)` | `label;` | **Drawn text lives in `state`, NOT field 12** (`$pieceName$`) |
| `t_emb_flip(img1, img2, cmd, key, name, init_level, scale)` | `emb2;` | Exact **34 fields** |
| `t_emb_static(img, scale, name)` | `emb2;` | Exact **34 fields** |
| `t_emb_follow(img_list, prop_name, first_val, name, init_level, xoff, yoff)` | `emb2;` | Exact **34 fields**; prepend `""` for level 0 hidden badge |
| `t_submenu(menu_name, sub_cmds, desc)` | `submenu;` | Exact command label match required |
| `t_placemark(cmd, key, spec, gpid, xoff, yoff, placement)` | `placemark;` | Exact **16 fields** |
| `t_moved(icon, xoff, yoff, cmd, key)` | `markmoved;` | Corner badge cleared by `MassKeyCommand` |
| `t_footprint(key, menu)` | `footprint;` | Toggleable movement trail |
| `t_sendto_zone(cmd, key, map, board, zone, x, y)` | `sendto;` | `destType='Z'` |
| `t_sendto_loc(cmd, key, map, board, x, y)` | `sendto;` | `destType='L'` |
| `t_obscurable(back_img, side_name, key, hide_cmd, mask_name)` | `obs;` | `displayStyle='I'`; `access='sides:<ExactSide>'` |
| `t_aoe(radius, rgb, opacity, menu, key)` | `AreaOfEffect;` | Shaded hex range ring |
| `t_rotator(cw_key, ccw_key, cw_cmd, ccw_cmd, name, facings)` | `rotate;` | Exposes `<name>_Facing` (`"1"`=0°, `"2"`=90°, `"3"`=180°, `"4"`=270°) |
| `t_return_deck(cmd, key, deck_name)` | `return;` | Return pooled marker / night chit to deck |
| `t_clone` / `t_delete` | `clone;` / `delete;` | Standard marker/unit utilities |
| `t_proto_ref(name)` | `prototype;` | Links a `PrototypeDefinition` |

---

## 5. 4-Face Vehicle Pattern (`Full/Dmg × Combat/Move`)

```python
traits = [
    t_marker(["Nation", "Faction", "UnitType"], [nat, fac, "Arm"]),
    stat_marker,  # AtkFC/DefFC/MPFC, AtkFM/DefFM/MPFM, AtkDC/DefDC/MPDC, AtkDM/DefDM/MPDM
    t_calc("CurAtk", "(IsDamaged==0?(IsMoveMode==0?AtkFC:AtkFM):(IsMoveMode==0?AtkDC:AtkDM))"),
    t_calc("CurDef", "(IsDamaged==0?(IsMoveMode==0?DefFC:DefFM):(IsMoveMode==0?DefDC:DefDM))"),
    t_calc("CurMP", "(IsMoveMode==0?MPFC:MPFM)"),
    t_calc("CurSteps", "(IsDamaged==0?2:1)"),
    t_calc("InvStat", 'CurAtk+"-"+CurDef+"-"+CurMP'),
    t_proto_ref("CombatTally"),
    t_proto_ref("UnitCommon"),
    t_dyn("IsDamaged", "0", [("翻转受损/满编", key_ctrl("F"), "I,+1")], True, 0, 1, True),
    t_dyn("IsMoveMode", "0", [
        ("切换战斗/移动面", key_ctrl("G"), "I,+1"),
        ("", named_key("RESET_MOVE_MODE"), "P,0"),
    ], True, 0, 1, True),
    t_calc("StateIdx", "IsDamaged*2+IsMoveMode+1"),
    t_emb_follow([img_fc, img_fm, img_dc, img_dm], "StateIdx", first_val="1", name="StepLayer", init_level="1"),
]
```
Phase-recovery GKC firing `RESET_MOVE_MODE` restores every moved vehicle to combat mode in one click without touching `IsDamaged`.
