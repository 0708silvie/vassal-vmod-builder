# -*- coding: utf-8 -*-
"""
Unified VASSAL 3.8.4 SequenceEncoder codecs, piece wrap/unwrap, 26 verified trait
builders, balanced BeanShell tree generators, XML helpers, and .vsav (!VCSK)
builder + refresher for BOTH from-scratch builds and existing-module patches.

Verified end-to-end against real VASSAL 3.8.4 Vengine.jar (GameModule.init,
AbstractConfigurable reflection, live keyEvent/DisplayText, and .vsav decode).
"""
import io
import zipfile
from xml.sax.saxutils import escape as xml_escape


# --- XML Escaping Helpers ---

def xattr_esc(s: str) -> str:
    """Escape XML attribute value INCLUDING double quotes (standard xml_escape misses ")."""
    return xml_escape(str(s), {'"': '&quot;'})


def xml_attr(d: dict) -> str:
    """Serialize a dict of attributes into key="escaped_val" pairs."""
    return " ".join(f'{k}="{xattr_esc(v)}"' for k, v in d.items())


# --- Exact VASSAL 3.8.4 SequenceEncoder Codecs ---

def se_join(items, delim=';') -> str:
    """Join fields using VASSAL SequenceEncoder escaping for `delim`."""
    out = []
    for it in items:
        s = '' if it is None else str(it)
        out.append(s.replace(delim, '\\' + delim))
    return delim.join(out)


def v_se_encode_list(items, delim='/') -> str:
    """Exact port of VASSAL.tools.SequenceEncoder (escapes delim inside each item)."""
    return delim.join(str(x).replace(delim, '\\' + delim) for x in items)


def v_se_decode_list(s: str, delim='/'):
    """Exact port of VASSAL.tools.SequenceEncoder.Decoder."""
    tokens, buf = [], []
    for i, ch in enumerate(s):
        if ch == delim:
            if i > 0 and s[i - 1] == '\\' and buf:
                buf[-1] = delim
            else:
                tokens.append(''.join(buf))
                buf = []
        else:
            buf.append(ch)
    tokens.append(''.join(buf))
    return tokens


def vassal_wrap(outer_t: str, outer_s: str, inner_t: str, inner_s: str):
    """Wrap an inner piece/decorator inside an outer decorator using tab escaping."""
    return (
        outer_t.replace('\t', '\\\t') + '\t' + inner_t.replace('\t', '\\\t'),
        outer_s.replace('\t', '\\\t') + '\t' + inner_s.replace('\t', '\\\t'),
    )


def vassal_build_piece(traits, basic_type: str, basic_state: str, uid: str = 'null') -> str:
    """
    Build a full AddPiece command string (`+/uid/type/state`).
    `traits` is ordered OUTERMOST -> INNERMOST (first trait wraps all later traits,
    BasicPiece sits at the very bottom; VASSAL draws outermost LAST = on top!).
    """
    ct, cs = basic_type, basic_state
    for tt, ts in reversed(traits):
        ct, cs = vassal_wrap(tt, ts, ct, cs)
    return v_se_encode_list(['+', uid, ct, cs], '/')


def vassal_build_piece_slot(traits, basic_name: str, gpid, img_name: str = '', x: int = 0, y: int = 0) -> str:
    """Build a PieceSlot encoded command string."""
    basic_type = f'piece;;;{img_name};{basic_name}'
    basic_state = f'null;{x};{y};{gpid};1;ppScale;1.0'
    return vassal_build_piece(traits, basic_type, basic_state, 'null')


def vassal_unwrap_piece(encoded_after_slash: str):
    """
    Unwrap the `<types>/<states>` portion after `+/uid/` into:
      ([(trait_type, trait_state), ...], basic_type, basic_state)
    Preserves symmetric types <-> states while handling escaped `\\\t`.
    """
    parts = v_se_decode_list(encoded_after_slash, '/')
    if len(parts) != 2:
        raise ValueError(f'Expected 2 outer "/" parts, got {len(parts)}')
    ct, cs = parts

    def peel_tab(s):
        n = len(s)
        for idx in range(n):
            if s[idx] == '\t':
                bs = 0
                j = idx - 1
                while j >= 0 and s[j] == '\\':
                    bs += 1
                    j -= 1
                if bs % 2 == 0:
                    return s[:idx], s[idx + 1:].replace('\\\t', '\t')
        return s, None

    types, cur_t = [], ct
    while True:
        tok, rem = peel_tab(cur_t)
        if tok.startswith('piece;'):
            basic_type = tok
            break
        types.append(tok)
        if rem is None:
            raise ValueError('Missing piece; terminator')
        cur_t = rem

    states, cur_s = [], cs
    for _ in range(len(types)):
        st, rem_s = peel_tab(cur_s)
        states.append(st)
        cur_s = '' if rem_s is None else rem_s
    return list(zip(types, states)), basic_type, cur_s


def encode_dyn_cmds(cmds) -> str:
    """
    Encode 3-layer command lists for DynamicProperty (PROP;) and SetGlobalProperty (setprop;).
    Each entry is (menu_label, key_str, 'MODE,expr') where MODE is 'P' (set), 'I' (increment), or 'S' (prompt).
    """
    encoded = []
    for label, key_s, change in cmds:
        if '\\,' in change:
            mode, expr = change.split('\\,', 1)
        elif ',' in change:
            mode, expr = change.split(',', 1)
        else:
            raise ValueError(f"Invalid PropertyChanger: {change!r}")
        changer_str = v_se_encode_list([mode, expr], ',')
        cmd_str = v_se_encode_list([label, key_s, changer_str], ':')
        encoded.append(cmd_str)
    return v_se_encode_list(encoded, ',')


# --- .vsav (!VCSK XOR Hex) Codecs ---

def decode_vsav(raw_bytes: bytes):
    """Decode VASSAL !VCSK XOR-hex savedGame bytes -> (text, xor_key_or_None)."""
    if raw_bytes.startswith(b'!VCSK'):
        key = int(raw_bytes[5:7], 16)
        dec = bytes(int(raw_bytes[i:i + 2], 16) ^ key for i in range(7, len(raw_bytes), 2))
        return dec.decode('utf-8'), key
    return raw_bytes.decode('utf-8'), None


def encode_vsav(text: str, key: int = 0x52) -> bytes:
    """Encode a \\x1b-joined savedGame command stream into VASSAL !VCSK XOR-hex format."""
    raw = text.encode('utf-8')
    hex_chars = ''.join(f'{b ^ key:02x}' for b in raw)
    return f'!VCSK{key:02x}{hex_chars}'.encode('ascii')


# --- Keystroke Helpers ---

def named_key(name: str) -> str:
    return f"57345,0,{name}"


def key_ctrl(ch: str) -> str:
    return f"{ord(ch.upper())},130"


def key_alt(ch: str) -> str:
    return f"{ord(ch.upper())},520"


# --- Balanced Binary-Search BeanShell Trees (depth <= 4, avoids BeanShell hangs) ---

def balanced_le_tree(var_expr: str, pairs, fallback_expr: str) -> str:
    """Build a balanced ternary tree matching `var_expr <= b` for ascending (b, expr) pairs."""
    if not pairs:
        return fallback_expr
    if len(pairs) == 1:
        b, res = pairs[0]
        return f"({var_expr}<={b}?{res}:{fallback_expr})"
    mid = len(pairs) // 2
    b_mid, res_mid = pairs[mid - 1]
    left = balanced_le_tree(var_expr, pairs[:mid - 1], res_mid)
    right = balanced_le_tree(var_expr, pairs[mid:], fallback_expr)
    return f"({var_expr}<={b_mid}?({left}):({right}))"


def balanced_eq_tree(var_expr: str, expr_list, lo: int = 0) -> str:
    """Build a balanced ternary tree indexing integer `var_expr` into `expr_list`."""
    n = len(expr_list)
    if n == 1:
        return expr_list[0]
    mid = n // 2
    hi_left = lo + mid - 1
    return (
        f"({var_expr}<={hi_left}"
        f"?({balanced_eq_tree(var_expr, expr_list[:mid], lo)})"
        f":({balanced_eq_tree(var_expr, expr_list[mid:], lo + mid)}))"
    )


# --- 26 Verified VASSAL 3.8.4 Trait Builders ---

def t_marker(keys, vals):
    assert len(keys) == len(vals)
    return (f"mark;{','.join(keys)}", ','.join(str(v) for v in vals))


def t_calc(name: str, expr: str, desc: str = ""):
    return (se_join(["calcProp", name, expr, desc]), "")


def t_dyn(name: str, init_val, cmds, is_num: bool = False, vmin: int = 0, vmax: int = 99, wrap: bool = False, desc: str = ""):
    num_cfg = f"{str(is_num).lower()},{vmin},{vmax},{str(wrap).lower()}"
    cmd_str = encode_dyn_cmds(cmds)
    return (se_join(["PROP", name, num_cfg, cmd_str, desc]), str(init_val))


def t_set_gp(name: str, cmds, is_num: bool = True, vmin: int = 0, vmax: int = 200, wrap: bool = False, desc: str = "", level: str = "Module"):
    num_cfg = f"{str(is_num).lower()},{vmin},{vmax},{str(wrap).lower()}"
    cmd_str = encode_dyn_cmds(cmds)
    return (se_join(["setprop", name, num_cfg, cmd_str, desc, level, ""]), "")


def t_trigger(name: str, cmd_label: str, key_str: str, action_keys, match_expr: str = "", watch_keys=""):
    """TriggerAction (`macro;`). Comma-escapes EACH NamedKeyStroke inside actionKeys & watchKeys."""
    ak_str = v_se_encode_list(action_keys, ',') if isinstance(action_keys, (list, tuple)) else action_keys
    wk_str = v_se_encode_list(watch_keys, ',') if isinstance(watch_keys, (list, tuple)) else watch_keys
    fields = [
        "macro", name, cmd_label, key_str, match_expr, wk_str,
        ak_str, "false", "", "", "counted", "", "", "",
        "false", "", "1", "1"
    ]
    return (se_join(fields), "")


def t_report(watch_keys, fmt: str, desc: str = "Report", no_suppress: str = "false"):
    """ReportState (`report;`). Comma-escapes watch_keys; parent Map needs changeFormat='$message$'."""
    wk_list = watch_keys if isinstance(watch_keys, (list, tuple)) else [watch_keys]
    wk_str = v_se_encode_list(wk_list, ',')
    return (se_join(["report", wk_str, fmt, "", "", desc, no_suppress]), "")


def t_counter_gkc(cmd_name: str, key_str: str, global_key_str: str, prop_filter: str, desc: str = "",
                  target: str = "COUNTER|false|MAP|||||0|0||false|||EQUALS||"):
    """CounterGlobalKeyCommand (`globalkey;`). Uses GKCtype `COUNTER` (NOT `PIECE`)."""
    fields = [
        "globalkey", cmd_name, key_str, global_key_str, prop_filter,
        "false", "1", "true", "true", "", desc, "-1", target, "false", ""
    ]
    return (se_join(fields), "")


def t_action_btn(key_str: str, w: int, h: int, desc: str = ""):
    return (se_join(["button", key_str, str(-w // 2), str(-h // 2), str(w), str(h), desc, "false", "false", "0", "0"]), "")


def t_immob(desc: str = "Locked"):
    return ("immob;;V;R;" + desc, "")


def t_label(drawn_expr: str, font_size: int = 18, fg: str = "0,0,0", bg: str = "",
            vpos: str = "c", voff: int = 0, hpos: str = "c", hoff: int = 0,
            style: int = 1, prop_name: str = "", name: str = "label",
            font_name: str = "Microsoft YaHei"):
    spec = se_join([
        "label", "", "", str(font_size), bg, fg, vpos, str(voff), hpos, str(hoff),
        "c", "c", "$pieceName$", font_name, str(style), "0", prop_name, name, "true"
    ])
    return (spec, drawn_expr)


def t_delete(cmd: str = "删除", key: str = "68,130", desc: str = "删除"):
    return (se_join(["delete", cmd, key, desc]), "")


def t_clone(cmd: str = "复制", key: str = "67,130", desc: str = "复制"):
    return (se_join(["clone", cmd, key, desc]), "")


def t_footprint(key: str = "84,520", menu: str = "显示/隐藏移动轨迹"):
    return (f"footprint;{key};{menu};true;false;10;255,255,255;0,0,0;100;50;20;30;1.0;;;;;false", "false")


def t_sendto_zone(cmd: str, key: str, map_name: str, board_name: str, zone_name: str, x: int = 200, y: int = 260, desc: str = ""):
    return (se_join(["sendto", cmd, key, map_name, board_name, str(x), str(y), "", "", "0", "0", "1", "1", desc or cmd, "Z", zone_name, "", "", ""]), "")


def t_sendto_loc(cmd: str, key: str, map_name: str, board_name: str, x: int, y: int, desc: str = ""):
    return (se_join(["sendto", cmd, key, map_name, board_name, str(x), str(y), "", "", "0", "0", "1", "1", desc or cmd, "L", "", "", "", ""]), "")


def t_emb_flip(img1: str, img2: str, cmd: str = "翻转(受损/满编)", key: str = "70,130",
               name: str = "StepLayer", init_level: str = "1", scale: str = "1.0"):
    fields = [
        "emb2", "", "128", "", cmd, "128", "", "128", "", "128",
        "", "", "1", "false", "0", "0",
        f"{img1},{img2}", ",", "true", name,
        "", "", "false", "", "1", "1",
        "true", "", key, "", name, str(scale), "", "true"
    ]
    assert len(fields) == 34
    return (se_join(fields), init_level)


def t_emb_static(img: str, scale: str = "0.72", name: str = "StampLayer"):
    fields = [
        "emb2", "", "128", "", "", "128", "", "128", "", "128",
        "", "", "1", "false", "0", "0",
        img, "", "true", name,
        "", "", "false", "", "1", "1",
        "true", "", "", "", name, str(scale), "", "true"
    ]
    assert len(fields) == 34
    return (se_join(fields), "1")


def t_emb_follow(img_list, prop_name: str, first_val: str = "1", name: str = "StepLayer",
                 init_level: str = "1", xoff: int = 0, yoff: int = 0):
    imgs = ",".join(img_list)
    names = "," * (len(img_list) - 1)
    fields = [
        "emb2", "", "128", "", "", "128", "", "128", "", "128",
        "", "", "1", "false", str(xoff), str(yoff),
        imgs, names, "true", name,
        "", "", "true", prop_name, str(first_val), "1",
        "true", "", "", "", name, "1.0", "", "true"
    ]
    assert len(fields) == 34
    return (se_join(fields), init_level)


def t_submenu(menu_name: str, sub_cmds, desc: str = ""):
    return (se_join(["submenu", menu_name, ",".join(sub_cmds), desc or menu_name]), "")


def t_placemark(cmd_name: str, key_str: str, marker_spec: str, gpid, xoff: int = 0, yoff: int = 0,
                placement: int = 0, desc: str = ""):
    fields = [
        "placemark", cmd_name, key_str, marker_spec, "null",
        str(xoff), str(yoff), "false", "", desc or cmd_name,
        str(gpid), str(placement), "false", "false", "", "1"
    ]
    assert len(fields) == 16
    return (se_join(fields), "")


def t_moved(icon: str = "moved_badge.png", xoff: int = 32, yoff: int = -32,
            cmd: str = "清除已移动标记", key: str = "77,130", desc: str = "已移动"):
    return (se_join(["markmoved", icon, str(xoff), str(yoff), cmd, key, desc, "true", "", "", "", ""]), "false")


def t_obscurable(back_img: str, side_name: str, key: str = "72,130",
                 hide_cmd: str = "隐藏/揭示", mask_name: str = "已隐蔽", desc: str = "隐蔽"):
    return (se_join([
        "obs", key, back_img, hide_cmd, "I", mask_name, f"sides:{side_name}",
        "", desc, "false", "", ""
    ]), "null")


def t_aoe(radius: int = 6, rgb: str = "228,176,58", opacity: int = 22,
          menu: str = "显示指挥/炮击范围(6格)", key: str = "65,130", desc: str = "指挥范围"):
    return (se_join([
        "AreaOfEffect", rgb, str(opacity), str(radius), "false", menu, key,
        "", "true", "", menu, desc, "", "", "", "", "true"
    ]), "false")


def t_rotator(cw_key: str, ccw_key: str, cw_cmd: str = "顺时针旋转90°", ccw_cmd: str = "逆时针旋转90°",
              name: str = "Facing", facings: int = 4, desc: str = "朝向", init_state: str = "0"):
    """FreeRotator (`rotate;`). Exposes `<name>_Facing` ('1'=0°, '2'=90°, '3'=180°, '4'=270°)."""
    return (se_join([
        "rotate", str(facings), "", "", cw_key, ccw_key, cw_cmd, ccw_cmd,
        "", "", name, desc, "", "", "", "false"
    ]), init_state)


def t_return_deck(cmd: str, key_str: str, deck_name: str, desc: str = ""):
    """ReturnToDeck (`return;`). Works for pooled markers / night chits."""
    return (se_join(["return", cmd, key_str, deck_name, "", desc or cmd, "1", "false", ""]), "")


def t_proto_ref(name: str):
    return (f"prototype;{name}", "")


# --- XML & Archive Helpers ---

def map_core_interaction_xml(include_highlight_moved: bool = True) -> str:
    """Mandatory 10-component interactive stack required on EVERY Map and PrivateMap."""
    lines = [
        '    <VASSAL.build.module.map.ForwardToKeyBuffer/>',
        '    <VASSAL.build.module.map.Scroller/>',
        '    <VASSAL.build.module.map.ForwardToChatter/>',
        '    <VASSAL.build.module.map.MenuDisplayer/>',
        '    <VASSAL.build.module.map.MapCenterer/>',
        '    <VASSAL.build.module.map.StackExpander/>',
        '    <VASSAL.build.module.map.PieceMover/>',
        '    <VASSAL.build.module.map.KeyBufferer/>',
        '    <VASSAL.build.module.properties.GlobalProperties/>',
        '    <VASSAL.build.module.map.SelectionHighlighters/>',
    ]
    if include_highlight_moved:
        lines.append('    <VASSAL.build.module.map.HighlightLastMoved color="255,0,0" enabled="true" thickness="2"/>')
    return "\n".join(lines)


def region_grid_xml(regions, indent: str = "            ") -> str:
    """Build a VASSAL RegionGrid XML block from [(name, x, y), ...]."""
    lines = [f'{indent}<VASSAL.build.module.map.boardPicker.board.RegionGrid fontsize="9" snapto="true" visible="false">']
    for rname, rx, ry in regions:
        lines.append(
            f'{indent}  <VASSAL.build.module.map.boardPicker.board.Region '
            f'name="{xattr_esc(rname)}" originx="{int(round(rx))}" originy="{int(round(ry))}"/>'
        )
    lines.append(f'{indent}</VASSAL.build.module.map.boardPicker.board.RegionGrid>')
    return "\n".join(lines)


def zone_with_regions(zname: str, zpath: str, zregs) -> str:
    """Build a mapgrid.Zone wrapping a RegionGrid."""
    return (
        f'          <VASSAL.build.module.map.boardPicker.board.mapgrid.Zone '
        f'name="{xattr_esc(zname)}" locationFormat="$gridLocation$" path="{zpath}" useParentGrid="false">\n'
        f'{region_grid_xml(zregs, "            ")}\n'
        f'          </VASSAL.build.module.map.boardPicker.board.mapgrid.Zone>'
    )


def build_moduledata(name: str, version: str, vassal_ver: str, desc: str, date_ms: int = 1798004500000) -> bytes:
    xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<data version="1">
  <version>{xattr_esc(version)}</version>
  <extra1/>
  <extra2/>
  <VassalVersion>{xattr_esc(vassal_ver)}</VassalVersion>
  <dateSaved>{date_ms}</dateSaved>
  <description>{xml_escape(desc)}</description>
  <name>{xml_escape(name)}</name>
</data>
"""
    return xml.encode("utf-8")


def build_vsav_bytes(vsav_cmds, mod_name: str, mod_ver: str, vassal_ver: str,
                     desc: str = "T1 Setup", xor_key: int = 0x52, date_ms: int = 1798004500000) -> bytes:
    """Package savedGame (!VCSK), moduledata, and savedata into a .vsav ZIP byte blob."""
    saved_game_bytes = encode_vsav("\x1b".join(vsav_cmds), key=xor_key)
    moduledata_bytes = build_moduledata(mod_name, mod_ver, vassal_ver, desc, date_ms)
    savedata_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<data version="1">
  <version>{xattr_esc(mod_ver)}</version>
  <extra1/>
  <extra2/>
  <VassalVersion>{xattr_esc(vassal_ver)}</VassalVersion>
  <dateSaved>{date_ms}</dateSaved>
  <description>{xml_escape(desc)}</description>
  <moduleName>{xml_escape(mod_name)}</moduleName>
  <moduleVersion>{xattr_esc(mod_ver)}</moduleVersion>
</data>
"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zv:
        zv.writestr("savedGame", saved_game_bytes)
        zv.writestr("moduledata", moduledata_bytes)
        zv.writestr("savedata", savedata_xml.encode("utf-8"))
    return buf.getvalue()


def refresh_vsav_bytes(raw_vsav_zip_bytes: bytes, slot_lookup_by_gpid: dict, expand_traits_fn,
                       mod_name: str, mod_ver: str, vassal_ver: str,
                       extra_tail_cmds=None, step_layer_token: str = ";StepLayer;",
                       desc: str = "Refreshed Setup", date_ms: int = 1798004500000) -> bytes:
    """
    Mode B helper: Refresh an existing .vsav archive when PieceSlots/prototypes change.
    - Keeps every piece's original UID, BasicPiece state (map, x, y, gpid), and current StepLayer state.
    - Replaces traits with expanded traits from `slot_lookup_by_gpid[gpid]` = (traits, basic_name, img0).
    - Inserts `extra_tail_cmds` (e.g. new panel BoardPicker + SetupStack controls) right before `end_save`.
    - Bumps version & VassalVersion in both moduledata and savedata.
    """
    with zipfile.ZipFile(io.BytesIO(raw_vsav_zip_bytes), "r") as zin:
        raw_sg = zin.read("savedGame")
    text, xor_key = decode_vsav(raw_sg)
    if xor_key is None:
        xor_key = 0x52
    cmds = text.split("\x1b")

    new_cmds = []
    for cmd in cmds:
        if cmd == "end_save":
            if extra_tail_cmds:
                new_cmds.extend(extra_tail_cmds)
            new_cmds.append("end_save")
            continue

        if cmd.startswith("+/") and "piece;" in cmd:
            # Split only outer prefix `+/uid/rest`
            first_slash = cmd.index("/")
            second_slash = cmd.index("/", first_slash + 1)
            uid = cmd[first_slash + 1:second_slash]
            rest = cmd[second_slash + 1:]
            try:
                old_traits, old_bt, old_bs = vassal_unwrap_piece(rest)
            except ValueError:
                new_cmds.append(cmd)
                continue

            bs_fields = old_bs.split(";")
            gpid = bs_fields[3] if len(bs_fields) > 3 else ""
            if gpid in slot_lookup_by_gpid:
                slot_traits, _basic_name, _img0 = slot_lookup_by_gpid[gpid]
                # Capture old StepLayer (emb2) state so flipped/reduced units stay flipped
                old_step_state = None
                for tt, ts in old_traits:
                    if tt.startswith("emb2;") and step_layer_token in tt:
                        old_step_state = ts
                        break
                exp_traits = list(expand_traits_fn(slot_traits))
                if old_step_state is not None:
                    exp_traits = [
                        (tt, old_step_state if (tt.startswith("emb2;") and step_layer_token in tt) else ts)
                        for tt, ts in exp_traits
                    ]
                new_cmds.append(vassal_build_piece(exp_traits, old_bt, old_bs, uid))
                continue

        new_cmds.append(cmd)

    return build_vsav_bytes(new_cmds, mod_name, mod_ver, vassal_ver, desc=desc, xor_key=xor_key, date_ms=date_ms)
