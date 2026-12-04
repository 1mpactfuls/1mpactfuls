"""Rule-based production categories for each roster record (imported by roster_extract.py).

Inputs are ONLY the game fields extracted into record["game"]. Every derived field carries:
  value, rule (which rule fired), confidence (high|medium|low), needs_review (bool).
'high'   = a direct mapping of an explicit game field (look type, 3D power kind, f3look size).
'medium' = keyword match on the game's own text (origin / bio / powers).
'low'    = default fallback; always needs_review.
"""
import json
import os
import re
from collections import Counter, OrderedDict

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "category_overrides.json"), encoding="utf-8") as _f:
    OVR = json.load(_f)
REVIEW = "A1 review (category_overrides.json, not game data)"

REF_HEIGHT = 1.80          # metres: reference human for scale_factor
BASE_H = {"male": 1.690, "female": 1.639}   # Human Base Meshes realistic bodies (measured)

ANATOMY = ["human_male", "human_female", "giant_titan", "monstrous_brute", "robotic_armored", "alien_nonhuman",
           "animal_hybrid", "energy_elemental", "small_creature", "other"]

FEM = r"\b(she|her|hers|herself|woman|girl|princess|queen|goddess|witch|lady|female)\b"
MAL = r"\b(he|his|him|himself|man|boy|male)\b"

KIND_STYLE = {
    "punch": ["brawler"], "smash": ["tank", "grappler"], "claws": ["brawler", "martial_artist"],
    "disc": ["martial_artist", "tank"], "blades": ["swordsman", "martial_artist"], "arrows": ["marksman"],
    "guns": ["marksman", "tech"], "blast": ["blaster"], "optic": ["blaster"], "sonic": ["blaster"],
    "fire": ["blaster"], "ice": ["blaster"], "lightning": ["blaster"], "magic": ["mystic"], "hex": ["mystic"],
    "psychic": ["psychic"], "magnet": ["controller"], "force": ["controller"], "time": ["mystic"],
    "cosmic": ["cosmic_caster"], "dark": ["cosmic_caster"], "gauntlet": ["tank", "cosmic_caster"],
    "pencil": ["cosmic_caster"], "coins": ["cosmic_caster"], "cut": ["cosmic_caster"], "tether": ["acrobat"],
    "speed": ["speedster"], "teleport": ["stealth", "swordsman"], "shrink": ["stealth"], "stretch": ["grappler"],
    "tendrils": ["grappler", "brawler"], "cards": ["marksman"], "swarm": ["summoner"], "panel": ["acrobat"],
}
KIND_PS = {
    "punch": "physical", "smash": "physical", "claws": "weapon_based", "disc": "weapon_based", "blades": "weapon_based",
    "arrows": "weapon_based", "guns": "weapon_based", "blast": "energy_projection", "optic": "energy_projection",
    "sonic": "sonic", "fire": "fire", "ice": "ice", "lightning": "electric", "magic": "magic", "hex": "magic",
    "psychic": "telekinetic_psychic", "magnet": "magnetic", "time": "time", "cosmic": "cosmic", "dark": "darkness",
    "gauntlet": "cosmic", "pencil": "reality_meta", "coins": "reality_meta", "cut": "reality_meta", "panel": "reality_meta",
    "tether": "tech_armor", "speed": "speed", "teleport": "teleport", "shrink": "size_change", "stretch": "shapeshift",
    "tendrils": "shapeshift", "force": "force_field", "cards": "kinetic_charge", "swarm": "summon",
}
# secondary power systems from the game's own power text
PS_KEYWORDS = [
    (r"heal|regrow|can't stay dead|cannot die|immortal", "regeneration"), (r"\bfl(y|ies|ight)\b", "flight"),
    (r"armou?r|suit|android|robot|cyborg|tech\b|gadget", "tech_armor"), (r"shape ?shift|change his body|turns? into", "shapeshift"),
    (r"telepath|telekines|mind", "telekinetic_psychic"), (r"strength|strong", "physical"), (r"magic|sorcer|spell|hex|witch", "magic"),
    (r"lightning|storm|electric", "electric"), (r"fire|flame|hellfire|heat", "fire"), (r"cosmic|celestial|infinity|stone", "cosmic"),
    (r"\bice\b|freez|frost", "ice"), (r"energy|blast|beam|laser", "energy_projection"),
    (r"shield|sword|blade|claw|gun|arrow|hammer|spear|weapon|knife", "weapon_based"), (r"dark|shadow|symbiote", "darkness"),
]
KIND_VFX = {
    "disc": ["shield_throw_trail", "impact_spark", "shockwave_small"], "punch": ["impact_dust", "shockwave_small"],
    "smash": ["ground_crack", "shockwave_large", "debris"], "claws": ["slash_arc", "spark"], "blades": ["slash_arc", "spark"],
    "arrows": ["projectile_trail", "impact_spark"], "guns": ["muzzle_flash", "tracer", "impact_spark"],
    "blast": ["energy_beam", "charge_glow", "impact_burst"], "optic": ["energy_beam", "impact_burst"],
    "sonic": ["sonic_ring", "shockwave_large"], "fire": ["fire", "smoke", "heat_haze"], "ice": ["ice_shards", "frost_mist"],
    "lightning": ["lightning_branch", "electric_arc", "flash"], "magic": ["sigil_circle", "portal_ring", "spark"],
    "hex": ["hex_wisps", "sigil_circle"], "psychic": ["psychic_wave", "glow_eyes"], "magnet": ["field_lines", "metal_debris"],
    "force": ["force_bubble", "shockwave_small"], "time": ["time_rings", "afterimage"], "cosmic": ["cosmic_beam", "starfield_aura", "shockwave_large"],
    "dark": ["shadow_tendrils", "void_sphere"], "gauntlet": ["artifact_core_glow", "cosmic_beam", "gravity_shockwave"],
    "pencil": ["ink_strokes"], "coins": ["coin_burst"], "cut": ["film_cut"], "panel": ["panel_break"],
    "tether": ["web_line"], "speed": ["speed_trail", "afterimage"], "teleport": ["teleport_puff"], "shrink": ["size_shift_glow"],
    "stretch": ["impact_dust"], "tendrils": ["tendril_lash", "goo_splash"], "cards": ["charged_card_trail", "impact_burst"],
    "swarm": ["swarm_particles"],
}
LOOK_HOOK = {
    "helm": "full helmet", "mask": "full face mask", "cowl": "cowl with open lower face", "prong": "pronged crest / crown",
    "fins": "swept head fins", "robot": "robotic head", "doom": "hood over armoured mask", "titan": "massive head ridge / crown",
    "brute": "hunched mass, oversized forearms", "flame": "flame-wreathed head", "being": "luminous body, crown of light",
    "sym": "liquid black body, oversized eyes", "skull": "skull head", "tree": "bark body, branch growths",
    "raccoon": "small furred biped", "duck": "small feathered biped", "squirrel": "bushy tail", "eye": "single eye, tentacles",
    "modok": "huge head, hover chair", "face": "open face",
}
KIND_HOOK = {
    "disc": "defensive shield prop (our designs: non-circular)", "blades": "blade prop", "claws": "claws",
    "arrows": "bow and quiver", "guns": "firearms / holsters", "gauntlet": "oversized power artefact on the hand (never a gem gauntlet)",
    "tether": "wrist launchers", "lightning": "storm-channel motif", "magic": "casting hands, sigils",
    "cards": "thrown charged objects", "smash": "huge fists", "tendrils": "tendrils",
}
RIG_ADDON_RULES = [
    ("cape", "x_cape (6-bone chain from chest)"), ("long_hair", "x_hair (3-bone chain from head)"),
    ("horns", "x_horn.L/R (static)"),
]
KIND_PROP = {"disc": ["x_shield.L"], "blades": ["x_prop.R"], "arrows": ["x_prop.L"], "guns": ["x_prop.R"],
             "gauntlet": ["x_artifact.R"], "cards": ["x_prop.R"]}


def F(value, rule, conf, review=None):
    return {"value": value, "rule": rule, "confidence": conf, "needs_review": (conf == "low") if review is None else review}


def _text(g):
    parts = [g["origin"]["value"] or "", g["short_bio"]["value"] or ""] + (g["weaknesses"]["value"] or []) + \
        (g["feats"]["value"] or []) + (g["powers"]["value"] or [])
    return " ".join(parts)


def _powers_text(g):
    return " ".join((g["powers"]["value"] or []) + [g["short_bio"]["value"] or ""])


def sex_text(g):
    """Cross-check only: pronoun count in the game's own text."""
    t = _text(g)
    f = len(re.findall(FEM, t, re.I))
    m = len(re.findall(MAL, t, re.I))
    return ("female" if f > m else "male" if m > f else None), f, m


def sex_of(r):
    g = r["game"]
    guess, f, m = sex_text(g)
    slug = r["slug"]
    if slug in OVR["sex_needs_review"]:
        return guess, F(guess, "unresolved: " + OVR["sex_needs_review"][slug], "low")
    if slug in OVR["sex_female"]:
        v = "female"
    elif slug in OVR["sex_abstract"]:
        v = None
    else:
        v = "male"
    agree = (guess is None) or (guess == v) or v is None
    return v, F(v, "%s; text pronouns f=%d m=%d%s" % (REVIEW, f, m, "" if agree else " (DISAGREES)"), "medium", not agree)


def anatomy(r):
    g = r["game"]
    n, a = r["name"], g["look_type"]["value"]
    f3 = g["look_3d"]["value"]
    # anatomy keywords: only the character's own origin + short bio (+ powers), never feats/weaknesses about others
    t = " ".join([g["origin"]["value"] or "", g["short_bio"]["value"] or ""] + (g["powers"]["value"] or []))
    sex, sexf = sex_of(r)
    if r["slug"] in OVR["anatomy_class"]:
        v, why = OVR["anatomy_class"][r["slug"]]
        return F(v, REVIEW + ": " + why, "medium", False), sexf
    if n in ("Marvel Studios", "Disney"):
        return F("other", "corporate joke entry (no body)", "high", True), sexf
    if a in ("being", "flame"):
        return F("energy_elemental", "look_type=%s" % a, "high"), sexf
    if a == "skull":
        if n == "Death":
            return F("energy_elemental", "look_type=skull, cosmic being", "medium", True), sexf
        return F("human_male" if sex != "female" else "human_female", "look_type=skull on human body (fire skull head)", "medium", True), sexf
    if a == "eye":
        return F("alien_nonhuman", "look_type=eye (tentacled)", "high"), sexf
    if a == "modok":
        return F("other", "look_type=modok (head in hover chair)", "high", True), sexf
    if a in ("raccoon", "duck"):
        return F("small_creature", "look_type=%s" % a, "high"), sexf
    if a == "squirrel":
        return F("animal_hybrid", "look_type=squirrel (human with animal traits)", "high"), sexf
    if a == "tree":
        return F("alien_nonhuman", "look_type=tree (plant colossus)", "high"), sexf
    if a == "titan" or f3["size"] >= 1.45:
        return F("giant_titan", "look_type=titan or f3look size>=1.45 (%.2f)" % f3["size"], "high"), sexf
    if a in ("brute", "sym"):
        return F("monstrous_brute", "look_type=%s" % a, "high"), sexf
    if a in ("robot", "doom"):
        return F("robotic_armored", "look_type=%s" % a, "high"), sexf
    if re.search(r"\b(android|robot|AI\b|armou?r|power suit|suits? of armou?r|metal skin|turns to steel)", t, re.I):
        return F("robotic_armored", "text keyword (android/robot/armor)", "medium", True), sexf
    if re.search(r"made of sand|living planet|\bis made of|the cosmic being of|cosmic entity|\bwhole universe as a being", t, re.I):
        return F("energy_elemental", "text keyword (made of / cosmic being)", "medium", True), sexf
    if re.search(r"\b(Kree|Skrull|Shi'ar|alien|Celestial|Elder of the Universe|Flora colossus|Inhuman)\b", t):
        return F("alien_nonhuman", "text keyword (alien race)", "medium", True), sexf
    if g["skin_color_2d"]["rule"] == "SKINC":
        return F("alien_nonhuman", "non-human 2D skin colour (SKINC)", "medium", True), sexf
    if sex == "female":
        return F("human_female", "human default; sex from " + REVIEW, "medium", sexf["needs_review"]), sexf
    if sex == "male":
        return F("human_male", "human default; sex from " + REVIEW, "medium", sexf["needs_review"]), sexf
    return F("human_male", "fallback: sex unresolved", "low"), sexf


def body_and_scale(r, anat, sex):
    g = r["game"]
    st = g["stats"]["value"]
    f3 = g["look_3d"]["value"]
    a = anat["value"]
    base = "female" if sex == "female" else "male"
    if a == "small_creature":
        bt, h, rule = "compact", 1.05, "small creature"
    elif a == "energy_elemental":
        bt, h, rule = "amorphous_humanoid", 1.85 * f3["size"], "energy body, height = 1.85 m x game f3look size"
    elif a == "giant_titan":
        if f3["size"] >= 1.45:
            bt, h, rule = "colossal", 4.5, "colossal (game size>=1.45); capped at 4.5 m for street fights"
        else:
            bt, h, rule = "titanic", 2.75, "titan anatomy: 2.6-2.9 m band (A1 rule), game size %.2f" % f3["size"]
    elif a == "monstrous_brute":
        bt, h, rule = "hulking", 2.35 if f3["big"] >= 1.5 else 2.1, "brute: game f3look big=%.2f" % f3["big"]
    elif a == "other" and g["look_type"]["value"] == "modok":
        bt, h, rule = "oversized_head", 1.6, "head + chair"
    else:
        h = 1.83 if base == "male" else 1.70
        if st["strength"] >= 85 and st["durability"] >= 80:
            bt, rule = "heavy", "strength>=85 & durability>=80"
            h *= 1.05
        elif st["combat_skills"] >= 80 or st["speed"] >= 60:
            bt, rule = "athletic", "combat>=80 or speed>=60"
        elif st["strength"] <= 35:
            bt, rule = "slight", "strength<=35"
            h *= 0.98
        else:
            bt, rule = "average", "default human"
        if g["look_3d"]["value"]["size"] > 1.0:
            h *= min(1.25, g["look_3d"]["value"]["size"])
            rule += "; x game size %.2f" % g["look_3d"]["value"]["size"]
    h = round(h, 3)
    review = anat["needs_review"] or a in ("other",)
    return (F(bt, rule, "medium", review),
            F({"height_m": h, "scale_factor_vs_1p80": round(h / REF_HEIGHT, 3), "base_body": base,
               "base_mesh_scale": round(h / BASE_H[base], 3), "game_3d_size": f3["size"], "game_3d_bulk": f3["big"]},
              rule, "medium", review))


def styles(r, anat):
    g = r["game"]
    st = g["stats"]["value"]
    pk = g["power_3d"]["value"]["kind"]
    f3 = g["look_3d"]["value"]
    out = list(KIND_STYLE.get(pk, ["brawler"]))
    why = ["power_3d.kind=%s" % pk]

    def add(x, w):
        if x not in out:
            out.append(x)
            why.append(w)
    if st["combat_skills"] >= 88:
        add("martial_artist", "combat>=88")
    if st["speed"] >= 85:
        add("speedster", "speed>=85")
    if st["strength"] >= 88 and st["durability"] >= 85:
        add("tank", "strength>=88 & durability>=85")
    if f3["fly"]:
        add("flyer_aerial", "f3look fly")
    if anat["value"] == "robotic_armored" or "genius_planner" in (g["trait_flags"]["value"] or []) and pk in ("guns", "blast"):
        add("tech", "armored or genius planner with guns/blast")
    if anat["value"] == "monstrous_brute":
        add("brawler", "brute anatomy")
    return F({"primary": out[0], "secondary": out[1:]}, "; ".join(why), "high" if pk in KIND_STYLE else "low")


def power_system(r, anat):
    g = r["game"]
    pk = g["power_3d"]["value"]["kind"]
    prim = KIND_PS.get(pk, "physical")
    t = " ".join(g["powers"]["value"] or [])
    sec = []
    for pat, ps in PS_KEYWORDS:
        if re.search(pat, t, re.I) and ps != prim and ps not in sec:
            sec.append(ps)
    if anat["value"] == "robotic_armored" and "tech_armor" not in sec and prim != "tech_armor":
        sec.append("tech_armor")
    return F({"primary": prim, "secondary": sec}, "power_3d.kind=%s; secondary from INFO powers keywords" % pk,
             "high" if pk in KIND_PS else "low")


def hooks(r, anat, body):
    g = r["game"]
    f3 = g["look_3d"]["value"]
    fl = g["look_features"]["value"]
    pk = g["power_3d"]["value"]["kind"]
    seeds = [LOOK_HOOK.get(g["look_type"]["value"], g["look_type"]["value"])]
    if f3["cape"]:
        seeds.append("cape / cloak")
    if f3["horns"]:
        seeds.append("horned headgear")
    if f3["long_hair"]:
        seeds.append("long hair")
    for k in ("beard", "bald", "visor", "glasses"):
        if fl.get(k):
            seeds.append(k)
    if pk in KIND_HOOK:
        seeds.append(KIND_HOOK[pk])
    if f3["fly"]:
        seeds.append("flight-ready pose / flight hardware")
    if f3["aura"]:
        seeds.append("aura")
    seeds.append("body: " + body["value"])
    return F({"seeds_from_game": seeds, "design": None}, "look_type, FL features, f3look, power kind; 'design' is filled per character spec", "high", False)


def palette(r):
    g = r["game"]
    p2 = g["palette_2d"]["value"]
    pc = g["power_3d"]["value"]["color"]
    return F({"primary": p2["base"], "secondary_dark": p2["dark"], "secondary_light": p2["light"],
              "energy_accent": pc, "skin_2d": g["skin_color_2d"]["value"]},
             "game colour + game mix(-.45/+.4) + 3D power colour", "high")


def rig(r, anat):
    g = r["game"]
    a = anat["value"]
    f3 = g["look_3d"]["value"]
    pk = g["power_3d"]["value"]["kind"]
    look = g["look_type"]["value"]
    tmpl = {"human_male": "humanoid_std", "human_female": "humanoid_std", "robotic_armored": "humanoid_std",
            "alien_nonhuman": "humanoid_std", "animal_hybrid": "humanoid_std", "giant_titan": "humanoid_giant",
            "monstrous_brute": "humanoid_brute", "energy_elemental": "humanoid_float", "small_creature": "creature_small",
            "other": "special"}[a]
    if look == "eye":
        tmpl = "tentacle_mass"
    elif look == "modok":
        tmpl = "hover_chair"
    elif look == "tree":
        tmpl = "humanoid_brute"
    elif a == "giant_titan" and f3["size"] >= 1.45:
        tmpl = "humanoid_colossal"
    addons = [txt for key, txt in RIG_ADDON_RULES if f3.get(key)]
    addons += KIND_PROP.get(pk, [])
    if look in ("raccoon", "squirrel") or a == "animal_hybrid" or re.search(r"\btail\b", " ".join(g["powers"]["value"] or []), re.I):
        addons.append("x_tail (5-bone chain)")
    if re.search(r"\bwing", " ".join(g["powers"]["value"] or []) + (g["origin"]["value"] or ""), re.I):
        addons.append("x_wing.L/R chains")
    if pk == "tendrils":
        addons.append("x_tendril_* chains")
    if tmpl in ("humanoid_giant", "humanoid_colossal", "humanoid_brute"):
        addons.append("x_pauldron.L/R (shoulder mass)")
    return F({"template": tmpl, "addons": addons}, "anatomy_class + look_type + power kind", "high" if tmpl != "special" else "low",
             tmpl == "special" or anat["needs_review"])


def vfx(r):
    g = r["game"]
    pk = g["power_3d"]["value"]["kind"]
    f3 = g["look_3d"]["value"]
    sysl = list(KIND_VFX.get(pk, ["impact_dust"]))
    if f3["fly"]:
        sysl.append("flight_wake")
    if f3["aura"]:
        sysl.append("aura")
    if g["look_type"]["value"] in ("flame",) and "fire" not in sysl:
        sysl.append("fire")
    return F({"systems": sysl, "energy_color": g["power_3d"]["value"]["color"]}, "power kind + f3look fly/aura", "high")


def derive(r):
    anat, sexf = anatomy(r)
    body, scale = body_and_scale(r, anat, sexf["value"])
    d = OrderedDict()
    d["sex_from_text"] = sexf
    d["anatomy_class"] = anat
    d["body_type"] = body
    d["scale"] = scale
    d["fighting_style"] = styles(r, anat)
    d["power_system"] = power_system(r, anat)
    d["silhouette_hooks"] = hooks(r, anat, body)
    d["palette"] = palette(r)
    d["rig"] = rig(r, anat)
    d["vfx"] = vfx(r)
    d["needs_review_fields"] = [k for k, v in d.items() if isinstance(v, dict) and v.get("needs_review")]
    return d


RULES_DOC = {
    "anatomy_class": "order: corporate->other; look being/flame->energy; skull->human w/ fire head (Death->energy); eye->alien; modok->other; "
                     "raccoon/duck->small_creature; squirrel->animal_hybrid; tree->alien; titan or f3 size>=1.45->giant_titan; brute/sym->monstrous_brute; "
                     "robot/doom->robotic_armored; text android/robot/armor->robotic_armored; text made of/cosmic being->energy; "
                     "alien keywords or SKINC->alien_nonhuman; else bio pronouns -> human_male/female; else human_male (low).",
    "body_type/scale": "see categorize.body_and_scale: human 1.83/1.70 m, heavy x1.05, titan 2.75 m, colossal 4.5 m (capped), brute 2.1-2.35 m, small 1.05 m.",
    "fighting_style": "power kind map + stat thresholds (combat>=88, speed>=85, str>=88&dur>=85) + fly + armored/genius.",
    "power_system": "power kind map; secondary from INFO powers keywords.",
    "rig_template": "humanoid_std | humanoid_giant | humanoid_colossal | humanoid_brute | humanoid_float | creature_small | tentacle_mass | hover_chair | special; addons from cape/hair/horns/props/tail/wings.",
    "confidence": "high = direct game-field mapping, medium = keyword on game text, low = fallback (needs_review).",
}


def summary(recs):
    c = lambda key: dict(Counter((r["derived"][key]["value"] if not isinstance(r["derived"][key]["value"], dict) else
                                  r["derived"][key]["value"].get("template") or r["derived"][key]["value"].get("primary"))
                                 for r in recs).most_common())
    return {
        "anatomy_class": c("anatomy_class"), "body_type": c("body_type"), "rig_template": c("rig"),
        "fighting_style_primary": c("fighting_style"), "power_system_primary": c("power_system"),
        "needs_review_any": sum(1 for r in recs if r["derived"]["needs_review_fields"]),
        "needs_review_anatomy": sum(1 for r in recs if r["derived"]["anatomy_class"]["needs_review"]),
    }


# ------------------------------------------------------------------------------------------ batch plan
DONE = {"captain_america", "thanos"}
TEMPLATE_ORDER = ["humanoid_std", "humanoid_brute", "humanoid_giant", "humanoid_float", "humanoid_colossal",
                  "creature_small", "tentacle_mass", "hover_chair", "special"]


def batch_plan(recs, lo=8, hi=12):
    """Group remaining characters by (rig template, anatomy class); split groups into batches of lo..hi,
    merge leftovers into a mixed batch of the same template, then a final 'specials' batch."""
    todo = [r for r in recs if r["slug"] not in DONE]
    groups = OrderedDict()
    for tmpl in TEMPLATE_ORDER:
        for an in ANATOMY:
            members = [r for r in todo if r["derived"]["rig"]["value"]["template"] == tmpl and r["derived"]["anatomy_class"]["value"] == an]
            if members:
                groups[(tmpl, an)] = members
    batches, leftovers = [], OrderedDict()
    for (tmpl, an), members in groups.items():
        # within a group: strongest first-party roles first (movie entries first, then by game order)
        members = sorted(members, key=lambda r: (r["game"]["tag"]["value"] != "F", r["index"]))
        n = len(members)
        if n < lo:
            leftovers.setdefault(tmpl, []).extend(members)
            continue
        k = max(1, -(-n // hi))
        size = -(-n // k)
        for i in range(0, n, size):
            batches.append({"template": tmpl, "anatomy": [an], "members": members[i:i + size]})
    for tmpl, members in leftovers.items():
        # attach small leftover groups to the last batch of the same template when it stays <= hi
        same = [b for b in batches if b["template"] == tmpl]
        while members:
            tgt = next((b for b in same if len(b["members"]) < hi), None)
            if tgt is not None and len(members) <= hi - len(tgt["members"]):
                tgt["members"].extend(members)
                tgt["anatomy"] = sorted(set(tgt["anatomy"]) | set(r["derived"]["anatomy_class"]["value"] for r in members))
                members = []
            else:
                chunk, members = members[:hi], members[hi:]
                b = {"template": tmpl, "anatomy": sorted(set(r["derived"]["anatomy_class"]["value"] for r in chunk)), "members": chunk}
                batches.append(b)
                same.append(b)
    # final pass: batches smaller than lo are merged (in template order) into mixed batches of <= hi
    big = [b for b in batches if len(b["members"]) >= lo]
    small = [b for b in batches if len(b["members"]) < lo]
    cur = None
    for b in small:
        if cur is None or len(cur["members"]) + len(b["members"]) > hi:
            cur = {"template": b["template"], "anatomy": [], "members": [], "parts": []}
            big.append(cur)
        cur["members"].extend(b["members"])
        cur["parts"].append(b["template"])
        cur["anatomy"] = sorted(set(cur["anatomy"]) | set(b["anatomy"]))
        cur["template"] = " + ".join(dict.fromkeys(cur["parts"]))
    return big


def write_categories_md(db, path):
    recs = db["characters"]
    S = db["meta"]["derived_summary"]
    L = []
    L.append("# Roster categories and batch plan (A1)\n")
    L.append("Generated by `characters/roster_extract.py` (rules in `characters/categorize.py`) from `draft-duel/game.html` "
             "(sha256 `%s`). Do not edit by hand; edit the rules and re-run.\n" % db["meta"]["source_sha256"][:16])
    L.append("Roster: **%d** characters (%s).\n" % (len(recs), ", ".join("%s: %d" % kv for kv in db["meta"]["count_by_tag"].items())))
    L.append("## Data coverage\n")
    allmiss = Counter(m for r in recs for m in r["missing"])
    L.append("- Every character has a RAW row (colour, tag, 7 stats), an INFO row (origin, powers, weaknesses) and a PROFILE row "
             "(overall, scale level, short bio, feats).")
    L.append("- Game fields that are empty for some characters: " + (", ".join("`%s` (%d)" % kv for kv in allmiss.most_common()) or "none") + ".")
    L.append("- Never in the game for anyone (null in the DB): sex/gender, height, hero/villain side (only a `TAG.evil` set exists), era, costume description. "
             "Sex comes from an explicit A1 review table (`category_overrides.json`, labelled as not game data) cross-checked against bio pronouns; height is derived by rule.\n")
    for key, title in (("anatomy_class", "Anatomy class"), ("body_type", "Body type"), ("rig_template", "Rig template"),
                       ("fighting_style_primary", "Primary fighting style"), ("power_system_primary", "Primary power system")):
        L.append("## %s\n" % title)
        L.append("| value | count |\n|---|---|")
        for k, v in S[key].items():
            L.append("| %s | %d |" % (k, v))
        L.append("")
    L.append("Characters with at least one `needs_review` derived field: **%d**; anatomy needs review: **%d**.\n" %
             (S["needs_review_any"], S["needs_review_anatomy"]))
    L.append("## Rig templates needed\n")
    L.append("All templates keep the STANDARDS core skeleton (same bone names); differences are proportions and `x_` extras. See `RIG_SPEC.md`.\n")
    desc = {
        "humanoid_std": "core skeleton on the realistic male/female base mesh; proportion morphs only.",
        "humanoid_brute": "core skeleton, brute morphs (2.1-2.35 m), x_pauldron.L/R for shoulder mass; wider hip/shoulder joint spacing.",
        "humanoid_giant": "core skeleton built at real size (2.6-2.9 m), x_pauldron.L/R, rig props `sd_height_m`/`sd_scale` for root-motion scaling.",
        "humanoid_colossal": "giant template at 4.5 m cap; slow-motion timing; mostly VFX-driven.",
        "humanoid_float": "core skeleton, legs mostly unused (floating), x_aura bones for energy bodies.",
        "creature_small": "core skeleton at ~1.05 m with digitigrade-capable foot/toe, x_tail chain, x_ear.L/R.",
        "tentacle_mass": "core root/hips/chest/head only + x_tentacle_<n>_1..6 chains (non-humanoid).",
        "hover_chair": "core upper body + x_chair (hover chair prop) - legs vestigial.",
        "special": "no body (corporate joke entries): needs a concept decision from the lead.",
    }
    for k, v in S["rig_template"].items():
        L.append("- `%s` (%d): %s" % (k, v, desc.get(k, "")))
    L.append("")
    L.append("## Proposed batch plan (remaining %d characters)\n" % (len(recs) - len(DONE)))
    L.append("Prototypes done in Phase 1: `captain_america` (humanoid_std), `thanos` (humanoid_giant). "
             "Batches are grouped by shared rig template and anatomy so each batch reuses one rig/morph setup; "
             "movie entries first inside each group. Not built yet.\n")
    for i, b in enumerate(batch_plan(recs), 1):
        L.append("### Batch %d - `%s` / %s (%d)\n" % (i, b["template"], ", ".join(b["anatomy"]), len(b["members"])))
        L.append(", ".join("%s (`%s`)" % (r["name"], r["slug"]) for r in b["members"]) + "\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
