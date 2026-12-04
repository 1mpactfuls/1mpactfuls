#!/usr/bin/env python3
"""SUPERPOWER SHOWDOWN - A1 roster extractor.

Parses the read-only game file /home/user/1mpactfuls/draft-duel/game.html deterministically and writes
characters/roster_db.json: one record per roster character (all of them, in game order).

Every game-data field records where it came from (`src`: table name + line number in game.html).
Fields the game does not have are null and listed in the record's `missing` list.
Derived production fields (anatomy class, fighting style, ...) live under `derived` and are produced by the
rule functions in categorize.py, which record `confidence` and `needs_review` per field.

Usage:  python3 roster_extract.py [--game PATH] [--out PATH]
No third-party dependencies. Re-running on the same game.html gives byte-identical output.
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = "/home/user/1mpactfuls/draft-duel/game.html"


# --------------------------------------------------------------------------- helpers
def line_of(src, pos):
    return src.count("\n", 0, pos) + 1


def find_block(src, start_marker, end_marker, start_at=0):
    """Return (text, start_pos) of the text between start_marker and end_marker."""
    a = src.index(start_marker, start_at) + len(start_marker)
    b = src.index(end_marker, a)
    return src[a:b], a


def js_regex_at(s, i):
    """s[i] == '/' starts a JS regex literal; return (pattern, flags, index after literal)."""
    assert s[i] == "/", s[i:i + 20]
    j, in_cls = i + 1, False
    while True:
        ch = s[j]
        if ch == "\\":
            j += 2
            continue
        if ch == "[":
            in_cls = True
        elif ch == "]":
            in_cls = False
        elif ch == "/" and not in_cls:
            break
        j += 1
    pat = s[i + 1:j]
    k = j + 1
    while k < len(s) and s[k].isalpha():
        k += 1
    return pat, s[j + 1:k], k


def js_strings(s):
    """All single-quoted JS string literals in s, unescaped."""
    return [m.group(1).replace("\\'", "'") for m in re.finditer(r"'((?:[^'\\]|\\.)*)'", s)]


def js_test(pat, text):
    """JS RegExp.test semantics for the patterns used in game.html (Python re is compatible for them)."""
    return re.search(pat, text) is not None


def js_hash(s):
    """game.html: const hash=s=>{let h=7;for(const ch of s)h=(h*31+ch.charCodeAt(0))>>>0;return h}"""
    h = 7
    for ch in s:
        cu = ord(ch)
        if cu > 0xFFFF:  # charCodeAt(0) of an astral code point = high surrogate
            cu = 0xD800 + ((cu - 0x10000) >> 10)
        h = (h * 31 + cu) & 0xFFFFFFFF
    return h


def js_mix(hexcol, f):
    """game.html: mix(hex,f) lightens (f>0) or darkens (f<0) a #rrggbb colour."""
    n = int(hexcol[1:], 16)
    t = 0 if f < 0 else 255
    p = abs(f)
    out = []
    for v in (n >> 16, (n >> 8) & 255, n & 255):
        x = v + (t - v) * p
        # JS Math.round: round half up
        out.append("%02x" % int(x + 0.5 if x >= 0 else x - 0.5))
    return "#" + "".join(out)


def snake(name):
    s = name.lower().replace("’", "").replace("'", "")
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def game_slug(name):
    """game.html: const slug=n=>n.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')"""
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", name.lower()))


def S(src_name, line, note=None):
    d = {"table": src_name, "line": line}
    if note:
        d["note"] = note
    return d


# --------------------------------------------------------------------------- parse
def parse(src):
    out = {}

    # ---- RAW roster: Name|hex|tag|7 stats
    raw, p = find_block(src, "const RAW=`", "`;")
    base_line = line_of(src, p)
    roster = []
    for k, l in enumerate(raw.strip("\n").split("\n")):
        n, c, s, v = l.split("|")
        roster.append({"n": n, "c": "#" + c, "s": s, "st": [int(x) for x in v.split(",")], "line": base_line + k})
    out["RAW"] = roster

    # ---- stat labels and weights
    stats_txt, p = find_block(src, "const STATS=[", "];")
    out["STATS"] = js_strings(stats_txt)
    out["STATS_line"] = line_of(src, p)
    wt, p = find_block(src, "const WT=[", "];")
    out["WT"] = [float(x) for x in wt.split(",")]
    out["WT_line"] = line_of(src, p)

    # ---- INFO: Name|origin|powers;..|weaknesses;..
    info, p = find_block(src, "const INFO={};`", "`.split")
    base_line = line_of(src, p)
    INFO = {}
    for k, l in enumerate(info.strip("\n").split("\n")):
        n, o, pw, w = l.split("|")
        INFO[n] = {"o": o, "p": pw.split(";"), "w": w.split(";"), "line": base_line + k}
    out["INFO"] = INFO

    # ---- SCN / SCD scale names
    t, p = find_block(src, "const SCN=[", "];")
    out["SCN"] = js_strings(t)
    out["SCN_line"] = line_of(src, p)
    t, p = find_block(src, "const SCD=[", "];")
    out["SCD"] = js_strings(t)

    # ---- PROFILE block: Name|ovr|scale|flags|short bio|feats;..|fan debate   (starts right after SCD)
    scd_end = src.index("];", p)
    a = src.index("`", scd_end) + 1
    b = src.index("`.split('\\n').forEach(l=>{const[n,o,sc,fl,sh,ft,db]", a)
    base_line = line_of(src, a)
    PROF = {}
    for k, l in enumerate(src[a:b].strip("\n").split("\n")):
        parts = l.split("|")
        while len(parts) < 7:
            parts.append("")
        n, o, sc, fl, sh, ft, db = parts[:7]
        PROF[n] = {"o": int(o), "sc": int(sc), "fl": fl, "sh": sh, "ft": ft.split(";") if ft else [], "db": db,
                   "line": base_line + k}
    out["PROF"] = PROF
    out["PROF_parse_line"] = line_of(src, b)

    # ---- LOOK (2D/3D look classifier): [[/re/,'type'],...]
    t, p = find_block(src, "const LOOK=[", "]];")
    out["LOOK_line"] = line_of(src, p)
    LOOK = []
    i = 0
    while True:
        i = t.find("[/", i)
        if i < 0:
            break
        pat, _, j = js_regex_at(t, i + 1)
        m = re.match(r",'([^']*)'", t[j:])
        LOOK.append((pat, m.group(1)))
        i = j
    out["LOOK"] = LOOK

    # ---- FL feature regexes {key:/re/,...}
    t, p = find_block(src, "const FL={", "};")
    out["FL_line"] = line_of(src, p)
    FL = {}
    for m in re.finditer(r"(\w+):/", t):
        pat, _, _ = js_regex_at(t, m.end() - 1)
        FL[m.group(1)] = pat
    out["FL"] = FL

    # ---- HAIRC / SKINC colour overrides, SKIN / HAIR palettes
    for key in ("HAIRC", "SKINC"):
        t, p = find_block(src, "const %s={" % key, "};")
        out[key] = dict(re.findall(r"'((?:[^'\\]|\\.)*)':'(#[0-9a-fA-F]+)'", t))
        out[key + "_line"] = line_of(src, p)
    t, p = find_block(src, "const SKIN=[", "]")
    out["SKIN"] = js_strings(t)
    t2, _ = find_block(src, "HAIR=[", "]", p)
    out["HAIR"] = js_strings(t2)
    out["SKIN_line"] = line_of(src, p)

    # ---- TAG sets
    t, p = find_block(src, "const TAG={", "};\nconst CTR")
    out["TAG_line"] = line_of(src, p)
    TAG = {}
    for m in re.finditer(r"(\w+):T\(([^)]*)\)", t):
        TAG[m.group(1)] = js_strings(m.group(2))
    out["TAG"] = TAG

    def set_expr(e):
        e = e.strip()
        if e.startswith("TAG."):
            return TAG[e[4:]]
        m = re.match(r"T\((.*)\)$", e, re.S)
        return js_strings(m.group(1))

    # ---- CTR counters [[A,B,n,'why'],...]
    t, p = find_block(src, "const CTR=[", "]];")
    out["CTR_line"] = line_of(src, p)
    CTR = []
    for m in re.finditer(r"\[((?:TAG\.\w+)|(?:T\([^)]*\))),((?:TAG\.\w+)|(?:T\([^)]*\))),(\d+),'([^']*)'\]", t):
        CTR.append({"a": set_expr(m.group(1)), "b": set_expr(m.group(2)), "v": int(m.group(3)), "why": m.group(4)})
    out["CTR"] = CTR

    # ---- GROUPS (team synergies)
    t, p = find_block(src, "const GROUPS=[", "]];")
    out["GROUPS_line"] = line_of(src, p)
    GROUPS = []
    for m in re.finditer(r"\['([^']*)',((?:TAG\.\w+)|(?:T\([^)]*\)))\]", t):
        GROUPS.append((m.group(1), set_expr(m.group(2))))
    out["GROUPS"] = GROUPS

    # ---- ARENAS names + descriptions (bonus functions are hand-ported below)
    t, p = find_block(src, "const ARENAS=[", "];\nfunction ctr")
    out["ARENAS_line"] = line_of(src, p)
    out["ARENAS"] = re.findall(r"\{n:'([^']*)',d:'([^']*)'", t)
    t, p = find_block(src, "const ARB={", "};")
    out["ARB"] = dict(re.findall(r"'([^']*)':'([^']*)'", t))
    out["ARB_line"] = line_of(src, p)

    # ---- PW 3D power map [[/re/,'kind',0xRRGGBB|null],...]
    t, p = find_block(src, "const PW=[", "]];")
    out["PW_line"] = line_of(src, p)
    PW = []
    i = 0
    while True:
        i = t.find("[/", i)
        if i < 0:
            break
        pat, _, j = js_regex_at(t, i + 1)
        m = re.match(r",'([^']*)',(0x[0-9a-fA-F]+|null)", t[j:])
        col = None if m.group(2) == "null" else "#%06x" % int(m.group(2), 16)
        PW.append((pat, m.group(1), col))
        i = j
    out["PW"] = PW
    t, p = find_block(src, "const MELEE=new Set([", "])")
    out["MELEE"] = js_strings(t)
    t, _ = find_block(src, "ERASE=new Set([", "])", p)
    out["ERASE"] = js_strings(t)

    # ---- f3look (3D proportions) - regex constants inside the function
    i = src.index("function f3look(i)")
    out["f3look_line"] = line_of(src, i)
    body = src[i:src.index("async function f3fighter", i)]
    m = body.index("if(/^(Galactus")
    out["F3_COLOSSAL"], _, _ = js_regex_at(body, m + 3)
    m = body.index("fly=c.sc>=4||/")
    out["F3_FLY"], _, _ = js_regex_at(body, m + len("fly=c.sc>=4||"))

    # ---- emblem(n): which names get a 2D chest/belt emblem (reference only: never reproduced in 3D)
    i = src.index("function emblem(n)")
    out["emblem_line"] = line_of(src, i)
    body = src[i:src.index("return''}", i)]
    pats = []
    for m in re.finditer(r"if\(\(?/", body):
        pat, _, _ = js_regex_at(body, m.end() - 1)
        pats.append(("re", pat))
    for m in re.finditer(r"if\(n==='([^']*)'\)", body):
        pats.append(("eq", m.group(1)))
    pats.append(("tag", "ff"))
    out["EMBLEM"] = pats
    out["whoHTML_line"] = line_of(src, src.index("function whoHTML("))
    out["portrait_line"] = line_of(src, src.index("function portrait("))
    return out


# --------------------------------------------------------------------------- game-logic ports
def ovr_of(st, wt):
    # const ovrOf=st=>Math.round(st.reduce((a,x,i)=>a+x*WT[i],0));
    x = sum(a * b for a, b in zip(st, wt))
    return int(x + 0.5)


def fallback_sc(o):
    # CH.forEach(c=>{if(c.sc==null){c.sc=c.o>=97?6:c.o>=90?5:c.o>=84?4:c.o>=76?3:c.o>=62?2:c.o>=46?1:0 ...
    return 6 if o >= 97 else 5 if o >= 90 else 4 if o >= 84 else 3 if o >= 76 else 2 if o >= 62 else 1 if o >= 46 else 0


def look_type(D, n):
    for pat, v in D["LOOK"]:
        if js_test(pat, n):
            return v
    return "face"


def f3look(D, c, a):
    """Port of game.html f3look(i)."""
    n, st = c["n"], c["st"]
    big = 1.55 if a == "brute" else 1.35 if a == "titan" else 1.22 if st[5] >= 92 else 0.92 if st[5] <= 35 else 1
    size = 1.28 if a == "titan" else 1.2 if a == "brute" else 1
    if js_test(D["F3_COLOSSAL"], n):
        size = 1.6
    elif c["sc"] >= 7:
        size = 1.45
    elif c["sc"] >= 5:
        size = max(size, 1.15)
    if a in ("raccoon", "duck", "squirrel"):
        size = 0.72
    ghost = a == "being" or c["sc"] >= 7
    fly = c["sc"] >= 4 or js_test(D["F3_FLY"], n)
    # head kit piece used by the game's 3D kit
    if re.match(r"^(titan|doom|prong|fins|being|flame)$", a) or c["sc"] >= 6:
        hk = "head_crown"
    elif re.match(r"^(robot|helm|brute|tree)$", a):
        hk = "head_helm"
    else:
        hk = "head_cowl"
    return {"look": a, "big": big, "size": size, "ghost": ghost, "fly": fly, "head_kit": hk,
            "cape": js_test(D["FL"]["cloak"], n), "long_hair": js_test(D["FL"]["long"], n),
            "horns": js_test(D["FL"]["horns"], n), "aura": ghost or c["sc"] >= 5}


def f3pow(D, c):
    """Port of game.html f3pow(i)."""
    own = c["c"]
    for pat, k, col in D["PW"]:
        if js_test(pat, c["n"]):
            return {"kind": k, "color": own if col is None else col, "rule": "PW"}
    if c["st"][4] >= 82:
        return {"kind": "blast", "color": own, "rule": "fallback st[4]>=82"}
    return {"kind": "punch", "color": "#ffffff", "rule": "fallback"}


def arena_bonus(D, idx_by_name, c):
    """Hand port of ARENAS[*].f(i) (game.html). Returns {arena: bonus} for non-zero bonuses."""
    T = {k: set(v) for k, v in D["TAG"].items()}
    n, o = c["n"], c["o"]
    f = {
        "Asgard": 4 if n in T["god"] else 0,
        "Atlantis": 8 if n == "Namor" else -5 if n in T["fire"] else 0,
        "Deep space": -4 if o < 56 else 2 if o >= 84 else 0,
        "New York rooftops": 4 if n in T["spider"] else 3 if n in T["street"] else 0,
        "Sanctum Sanctorum": 4 if n in T["magic"] else 0,
        "Wakanda": 5 if n in T["wakanda"] else 0,
        "Danger Room": 3 if n in T["mutant"] else 0,
        "Dark Dimension": 8 if n == "Dormammu" else 2 if n in T["magic"] else 0,
        "Negative Zone": 8 if n == "Annihilus" else 3 if n in T["ff"] else 0,
        "Mephisto’s realm": 5 if (n in T["demon"] or re.search("Ghost Rider", n)) else 0,
        "Sakaar": 4 if n in T["hulk"] else 3 if re.match(r"^(Korg|Valkyrie)$", n) else 0,
        "Battleworld": 0,
    }
    names = [a for a, _ in D["ARENAS"]]
    assert set(names) == set(f), ("ARENAS changed in game.html; update the port", names)
    return {a: v for a, v in f.items() if v}


def has_emblem(D, n):
    for kind, v in D["EMBLEM"]:
        if kind == "re" and js_test(v, n):
            return True
        if kind == "eq" and n == v:
            return True
        if kind == "tag" and n in D["TAG"][v]:
            return True
    return False


# --------------------------------------------------------------------------- build records
def build(src):
    D = parse(src)
    STAT_KEYS = ["iq", "battle_iq", "combat_skills", "speed", "powers", "strength", "durability"]
    assert D["STATS"] == ['IQ', 'BIQ', 'Combat Skills', 'Speed', 'Powers', 'Strength', 'Durability'], D["STATS"]
    roster = D["RAW"]
    idx_by_name = {c["n"]: i for i, c in enumerate(roster)}
    recs = []
    slugs = {}
    for i, c in enumerate(roster):
        n = c["n"]
        o_calc = ovr_of(c["st"], D["WT"])
        prof = D["PROF"].get(n)
        info = D["INFO"].get(n)
        c["o"] = prof["o"] if prof else o_calc
        c["sc"] = prof["sc"] if prof else fallback_sc(c["o"])
        a = look_type(D, n)
        f3 = f3look(D, c, a)
        pw = f3pow(D, c)
        h = js_hash(n)
        brute = a in ("brute", "titan")
        skin = D["SKINC"].get(n) or (c["c"] if brute else D["SKIN"][h % 5])
        skin_src = "SKINC" if n in D["SKINC"] else ("game colour (brute/titan rule)" if brute else "SKIN[hash%5]")
        hair = D["HAIRC"].get(n) or D["HAIR"][(h >> 4) % 5]
        hair_src = "HAIRC" if n in D["HAIRC"] else "HAIR[(hash>>>4)%5]"
        st = c["st"]
        slug = snake(n)
        assert slug not in slugs, ("slug collision", n, slugs.get(slug))
        slugs[slug] = n

        rec = {
            "index": i,
            "name": n,
            "slug": slug,
            "game_slug": game_slug(n),
            "game": {
                "color": {"value": c["c"], "src": S("RAW", c["line"])},
                "tag": {"value": c["s"], "meaning": "Movie" if c["s"] == "F" else "Comic" if c["s"] == "C" else None,
                        "src": S("RAW", c["line"], "F=Movie, C=Comic (badge code: c.s==='F'?'Movie':'Comic')")},
                "stats": {"value": dict(zip(STAT_KEYS, st)), "src": S("RAW", c["line"], "order = STATS line %d" % D["STATS_line"])},
                "ui_grades": {"value": {"Strength": st[5], "Toughness": st[6], "Speed": st[3], "Powers": st[4],
                                        "Fighting": st[2], "Smarts": int((st[0] + st[1]) / 2 + 0.5)},
                              "src": S("whoHTML grade table", D["whoHTML_line"], "Strength=st[5], Toughness=st[6], Speed=st[3], Powers=st[4], Fighting=st[2], Smarts=round((st[0]+st[1])/2)")},
                "overall": {"value": c["o"], "computed_ovrOf": o_calc,
                            "src": S("PROFILE" if prof else "ovrOf(st) WT line %d" % D["WT_line"], prof["line"] if prof else None,
                                     None if prof else "no PROFILE row: overall = weighted stats")},
                "scale_level": {"value": c["sc"], "name": D["SCN"][c["sc"]], "description": D["SCD"][c["sc"]],
                                "derived_by_game_fallback": prof is None,
                                "src": S("PROFILE" if prof else "fallback rule on overall", prof["line"] if prof else D["PROF_parse_line"] + 1)},
                "trait_flags": {"value": [{"h": "reality_mind_magic", "b": "genius_planner", "r": "heals_and_returns"}[x] for x in prof["fl"]] if prof else None,
                                "raw": prof["fl"] if prof else None, "src": S("PROFILE", prof["line"]) if prof else None},
                "short_bio": {"value": prof["sh"] or None if prof else None, "src": S("PROFILE", prof["line"]) if prof else None},
                "feats": {"value": prof["ft"] or None if prof else None, "src": S("PROFILE", prof["line"]) if prof else None},
                "fan_debate": {"value": (prof["db"] or None) if prof else None, "src": S("PROFILE", prof["line"]) if prof else None},
                "origin": {"value": info["o"] if info else None, "src": S("INFO", info["line"]) if info else None},
                "powers": {"value": info["p"] if info else None, "src": S("INFO", info["line"]) if info else None},
                "weaknesses": {"value": info["w"] if info else None, "src": S("INFO", info["line"]) if info else None},
                "look_type": {"value": a, "src": S("LOOK", D["LOOK_line"], "first matching regex, default 'face'")},
                "look_features": {"value": {k: js_test(p, n) for k, p in D["FL"].items()}, "src": S("FL", D["FL_line"])},
                "skin_color_2d": {"value": skin, "rule": skin_src, "src": S(skin_src.split("[")[0], D["SKINC_line"] if n in D["SKINC"] else D["SKIN_line"])},
                "hair_color_2d": {"value": hair, "rule": hair_src, "src": S(hair_src.split("[")[0], D["HAIRC_line"] if n in D["HAIRC"] else D["SKIN_line"])},
                "palette_2d": {"value": {"base": c["c"], "dark": js_mix(c["c"], -.45), "light": js_mix(c["c"], .4)},
                               "src": S("portrait()", D["portrait_line"], "dk=mix(col,-.45), lt=mix(col,.4)")},
                "look_3d": {"value": f3, "src": S("f3look()", D["f3look_line"])},
                "power_3d": {"value": dict(pw, melee=pw["kind"] in D["MELEE"], erase=pw["kind"] in D["ERASE"]),
                             "src": S("PW / f3pow()", D["PW_line"])},
                "tags": {"value": sorted(k for k, v in D["TAG"].items() if n in v), "src": S("TAG", D["TAG_line"])},
                "groups": {"value": [g for g, s in D["GROUPS"] if n in s], "src": S("GROUPS", D["GROUPS_line"])},
                "counters": {"value": {
                    "strong_against": [{"targets": [x for x in r["b"] if x != n], "bonus": r["v"], "why": r["why"]} for r in D["CTR"] if n in r["a"]],
                    "weak_against": [{"by": [x for x in r["a"] if x != n], "bonus": r["v"], "why": r["why"]} for r in D["CTR"] if n in r["b"]]},
                    "src": S("CTR", D["CTR_line"])},
                "arena_bonus": {"value": arena_bonus(D, idx_by_name, c), "src": S("ARENAS (hand-ported f)", D["ARENAS_line"])},
                "emblem_2d": {"value": has_emblem(D, n), "src": S("emblem()", D["emblem_line"], "2D reference only; 3D designs never reproduce emblems")},
            },
        }
        # 'missing': game fields with no data for this character
        missing = [k for k, v in rec["game"].items() if v.get("value") in (None, [], "")]
        # fields the game never has for anyone
        missing_always = ["sex_or_gender", "height_m", "team_side_hero_or_villain", "era", "costume_description"]
        rec["missing"] = sorted(missing)
        rec["missing_not_in_game_for_anyone"] = missing_always
        recs.append(rec)

    meta = {
        "source_file": GAME,
        "source_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),
        "count": len(recs),
        "count_by_tag": {"F (Movie)": sum(1 for c in roster if c["s"] == "F"), "C (Comic)": sum(1 for c in roster if c["s"] == "C")},
        "tables": {
            "RAW": "Name|hexcolor|tag|IQ,BIQ,Combat Skills,Speed,Powers,Strength,Durability (line %d)" % D["RAW"][0]["line"],
            "INFO": "Name|origin|powers;..|weaknesses;.. (%d rows)" % len(D["INFO"]),
            "PROFILE": "Name|overall|scale level (SCN index)|trait flags h/b/r|short bio|feats;..|fan debate (%d rows)" % len(D["PROF"]),
            "STATS": D["STATS"], "WT": D["WT"], "SCN": D["SCN"],
            "trait_flags": {"h": "Reality, mind or magic powers", "b": "Genius planner", "r": "Heals and comes back"},
            "LOOK_types": sorted(set(v for _, v in D["LOOK"])) + ["face (default)"],
            "PW_kinds": sorted(set(k for _, k, _ in D["PW"])) + ["blast (fallback st[4]>=82)", "punch (fallback)"],
            "ARENAS": D["ARENAS"], "arena_backdrops": D["ARB"],
            "not_in_game": ["sex/gender (derived from bio pronouns, flagged)", "height", "hero/villain side (only TAG.evil exists)",
                            "era", "costume description"],
        },
        "unmatched_info_rows": sorted(set(D["INFO"]) - set(c["n"] for c in roster)),
        "unmatched_profile_rows": sorted(set(D["PROF"]) - set(c["n"] for c in roster)),
    }
    return meta, recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default=GAME)
    ap.add_argument("--out", default=os.path.join(HERE, "roster_db.json"))
    ap.add_argument("--categories-md", default=os.path.join(HERE, "CATEGORIES.md"))
    a = ap.parse_args()
    with open(a.game, encoding="utf-8") as f:
        src = f.read()
    meta, recs = build(src)
    sys.path.insert(0, HERE)
    import categorize
    for r in recs:
        r["derived"] = categorize.derive(r)
    meta["derived_rules"] = categorize.RULES_DOC
    meta["derived_summary"] = categorize.summary(recs)
    db = {"meta": meta, "characters": recs}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=1, ensure_ascii=False, sort_keys=False)
        f.write("\n")
    categorize.write_categories_md(db, a.categories_md)
    print("wrote", a.out, len(recs), "characters;", a.categories_md)


if __name__ == "__main__":
    main()
