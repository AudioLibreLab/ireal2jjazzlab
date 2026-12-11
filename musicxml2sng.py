#!/usr/bin/env python3
"""Convert MusicXML files produced by ireal2musicxml.cjs into JJazzLab .sng songs.

Usage: python3 musicxml2sng.py <xml_dir> <sng_dir>

For each <title>.musicxml (plus its <title>.json metadata):
- the written chart is split into sections (rehearsal marks, repeats, alternate
  endings, segno/coda, time signature changes);
- the played form (repeats, 1st/2nd endings, D.C., D.S., To Coda, Fine) becomes
  the JJazzLab song structure: a sequence of song parts pointing to those sections;
- the JJazzLab rhythm is chosen from the iReal style and the time signature.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

TS_NAMES = {(2, 4): "TWO_FOUR", (3, 4): "THREE_FOUR", (4, 4): "FOUR_FOUR", (5, 4): "FIVE_FOUR",
            (6, 4): "SIX_FOUR", (7, 4): "SEVEN_FOUR", (6, 8): "SIX_EIGHT", (12, 8): "TWELVE_EIGHT"}

# iReal chord qualities that JJazzLab cannot parse -> closest accepted equivalent
KIND_FIX = {"°7": "dim7", "°": "dim", "7b9#9": "7b9", "7susadd3": "7sus", "7susb13": "7sus",
            "madd b6": "m#5", "mM7b5": "mM7"}

# (iReal style keywords, time signature) -> (rhythm id, rhythm name, default tempo)
def pick_rhythm(style, ts):
    s = style.lower()
    if ts == (3, 4):
        if "slow" in s or "ballad" in s:
            return "JazzWaltzSlow.S423.prs-ID", "JazzWaltzSlow", 100
        if "up" in s or "fast" in s:
            return "JazzWaltzFast.S499.sty-ID", "JazzWaltzFast", 200
        return "JazzWaltzMed.S351.sst-ID", "JazzWaltzMed", 150
    if ts == (5, 4):
        return "Five-Four.S725.prs-ID", "Five-Four", 170
    if ts != (4, 4):
        return "", "", None  # JJazzLab falls back to its default rhythm for this time signature
    if "bossa" in s:
        return "BossaNova2.S469.prs-ID", "BossaNova2", 140
    if "samba" in s:
        return "Samba_3.S506.STY-ID", "Samba_3", 180
    if "latin" in s or "afro" in s or "mambo" in s or "cha" in s:
        return "BossaNova2.S469.prs-ID", "BossaNova2", 180
    if "ballad" in s:
        return "CoolJazzBallad.S738.prs-ID", "CoolJazzBallad", 70
    if "funk" in s:
        return "JazzFunk.STY-ID", "JazzFunk", 100
    if "shuffle" in s:
        return "SimpleShuffle.S643.bcs-ID", "SimpleShuffle", 110
    if "even" in s or "rock" in s or "pop" in s or "8th" in s:
        return "Cool8Beat.S737.sst-ID", "Cool8Beat", 120
    tempo = 130
    if "slow" in s:
        tempo = 100
    elif "medium up" in s:
        tempo = 180
    elif "up" in s or "fast" in s:
        tempo = 230
    return "jjSwing-ID", "jjSwing", tempo


ALTER = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}


def note_name(el, step_tag, alter_tag):
    step = el.findtext(step_tag)
    alter = int(float(el.findtext(alter_tag) or 0))
    return step + ALTER.get(alter, "")


def chord_name(h):
    kind = h.find("kind")
    text = kind.get("text", "") if kind is not None else ""
    if text == "N.C." or (kind is not None and kind.text == "none"):
        return None
    root = h.find("root")
    if root is None:
        return None
    name = note_name(root, "root-step", "root-alter") + KIND_FIX.get(text, text)
    bass = h.find("bass")
    if bass is not None:
        name += "/" + note_name(bass, "bass-step", "bass-alter")
    return name


def parse_measures(path):
    """Written measures with their chords and form markers."""
    root = ET.parse(path).getroot()
    part = root.find("part")
    divisions, ts = 768, (4, 4)
    out = []
    for m in part.findall("measure"):
        info = {"ts": None, "chords": [], "rehearsal": None, "fwd": False, "bwd": None,
                "ending": None, "ending_stop": False, "segno": False, "coda": False,
                "tocoda": False, "dacapo": False, "dalsegno": False, "fine": False}
        pos = 0
        for el in m:
            tag = el.tag
            if tag == "attributes":
                d = el.findtext("divisions")
                if d:
                    divisions = int(d)
                t = el.find("time")
                if t is not None:
                    ts = (int(t.findtext("beats")), int(t.findtext("beat-type")))
            elif tag == "harmony":
                name = chord_name(el)
                if name:
                    off = int(el.findtext("offset") or 0)
                    beat = (pos + off) / divisions * (ts[1] / 4)
                    info["chords"].append((round(beat * 4) / 4, name))
            elif tag == "note":
                if el.find("chord") is None and el.find("grace") is None:
                    pos += int(el.findtext("duration") or 0)
            elif tag == "backup":
                pos -= int(el.findtext("duration") or 0)
            elif tag == "forward":
                pos += int(el.findtext("duration") or 0)
            elif tag == "barline":
                rep = el.find("repeat")
                if rep is not None:
                    if rep.get("direction") == "forward":
                        info["fwd"] = True
                    else:
                        info["bwd"] = int(rep.get("times") or 2)
                end = el.find("ending")
                if end is not None:
                    if end.get("type") == "start":
                        info["ending"] = {int(n) for n in re.findall(r"\d+", end.get("number", "1"))}
                    else:
                        info["ending_stop"] = True
            elif tag == "direction":
                r = el.findtext("direction-type/rehearsal")
                if r and r.strip():
                    info["rehearsal"] = r.strip()
                if el.find("direction-type/segno") is not None:
                    info["segno"] = True
                if el.find("direction-type/coda") is not None:
                    info["coda"] = True
            if tag in ("direction", "sound"):
                snd = el if tag == "sound" else el.find("sound")
                if snd is not None:
                    if snd.get("segno"):
                        info["segno"] = True
                    if snd.get("coda"):
                        info["coda"] = True
                    if snd.get("tocoda"):
                        info["tocoda"] = True
                    if snd.get("dacapo") == "yes":
                        info["dacapo"] = True
                    if snd.get("dalsegno"):
                        info["dalsegno"] = True
                    if snd.get("fine") == "yes":
                        info["fine"] = True
        info["ts"] = ts
        out.append(info)
    # measures inside an alternate ending inherit its numbers
    cur = None
    for info in out:
        if info["ending"] is not None:
            cur = info["ending"]
        info["in_ending"] = cur
        if info["ending_stop"] or info["bwd"]:
            cur = None
    return out


def play_order(ms):
    """Measure indices in playing order (repeats, endings, D.C./D.S., coda, fine).
    After a D.C./D.S. jump, repeats are no longer taken and the last ending is played."""
    n = len(ms)
    # highest ending number of each group of consecutive endings
    k = 0
    while k < n:
        if ms[k]["in_ending"]:
            j = k
            while j < n and ms[j]["in_ending"]:
                j += 1
            top = max(max(ms[t]["in_ending"]) for t in range(k, j))
            for t in range(k, j):
                ms[t]["group_max"] = top
            k = j
        else:
            k += 1
    order = []
    i, rep_start, npass, jumped = 0, 0, 1, False
    back = False
    segno = next((k for k, m in enumerate(ms) if m["segno"]), 0)
    coda = next((k for k, m in enumerate(ms) if m["coda"]), None)
    while i < n and len(order) < 3000:
        m = ms[i]
        if m["fwd"] and not back:
            rep_start, npass = i, 1
        back = False
        cur = m["in_ending"]
        if cur:
            wanted = m["group_max"] if jumped else npass
            if wanted not in cur:
                while i < n and ms[i]["in_ending"] == cur:
                    i += 1
                continue
        order.append(i)
        if jumped and m["fine"]:
            break
        if jumped and m["tocoda"] and coda is not None and coda > i:
            i = coda
            continue
        if m["bwd"] and not jumped:
            maxpass = max(m["bwd"], (max(cur) + 1) if cur else 0)
            if npass < maxpass:
                npass += 1
                i, back = rep_start, True
                continue
            npass = 1
        if (m["dacapo"] or m["dalsegno"]) and not jumped:
            jumped = True
            i = segno if m["dalsegno"] else 0
            back = True
            continue
        i += 1
    return order


def split_sections(ms, order):
    """Section boundaries, compatible with every jump of the playing order."""
    n = len(ms)
    starts = {0}
    for k, m in enumerate(ms):
        if m["rehearsal"] or m["fwd"] or m["ending"] is not None or m["segno"] or m["coda"]:
            starts.add(k)
        if k > 0 and m["ts"] != ms[k - 1]["ts"]:
            starts.add(k)
        if (m["bwd"] or m["ending_stop"] or m["tocoda"] or m["dacapo"] or m["dalsegno"] or m["fine"]) and k + 1 < n:
            starts.add(k + 1)
    # every discontinuity of the playing order must fall on a boundary
    for a, b in zip(order, order[1:]):
        if b != a + 1:
            starts.add(b)
            if a + 1 < n:
                starts.add(a + 1)
    if order:
        starts.add(order[0])
        if order[-1] + 1 < n:
            starts.add(order[-1] + 1)
    return sorted(starts)


def section_label(raw):
    raw = raw.lstrip("*").strip()
    return {"i": "Intro", "v": "Verse"}.get(raw, raw) or "A"


def build_song(title, style, bpm, ms, out_path):
    order = play_order(ms)
    starts = split_sections(ms, order)
    bounds = list(zip(starts, starts[1:] + [len(ms)]))
    # unique section names
    names, used, label = [], {}, "A"
    for a, _ in bounds:
        if ms[a]["rehearsal"]:
            label = section_label(ms[a]["rehearsal"])
        if ms[a]["coda"]:
            label = "Coda"
        nm = label
        if nm in used:
            used[nm] += 1
            nm = f"{label}{used[label]}"
        else:
            used[nm] = 1
        names.append(nm)
    start_to_sec = {a: k for k, (a, _) in enumerate(bounds)}
    # song parts = sections in playing order
    parts, k = [], 0
    while k < len(order):
        sec = start_to_sec.get(order[k])
        if sec is None:
            raise ValueError(f"jump to a non-section boundary (measure {order[k]})")
        a, b = bounds[sec]
        length = b - a
        if order[k:k + length] != list(range(a, b)):
            raise ValueError(f"section {names[sec]} only partially played")
        parts.append(sec)
        k += length
    if not parts:
        raise ValueError("empty form")

    rhythms = {}
    for a, _ in bounds:
        rhythms[a] = pick_rhythm(style, ms[a]["ts"])
    main = pick_rhythm(style, ms[bounds[parts[0]][0]]["ts"])
    tempo = bpm if bpm and bpm > 0 else (main[2] or 120)

    L = []
    w = L.append
    w(f'<Song resolves-to="SongSP" spName={quoteattr(title)} spTempo="{int(tempo)}">')
    w('  <spVERSION>4</spVERSION>')
    w(f'  <spComments>{escape("Converted from iReal Pro (" + style + ")")}</spComments>')
    w('  <spTags/>')
    w('  <spChordLeadSheet class="ChordLeadSheetImpl" resolves-to="ChordLeadSheetImplSP">')
    w('    <spVERSION>3</spVERSION>')
    w('    <spItems>')
    for sec, (a, b) in enumerate(bounds):
        w(f'      <CLI__SectionImpl resolves-to="CLI_SectionImplSP" spName={quoteattr(names[sec])} '
          f'spTs="{TS_NAMES.get(ms[a]["ts"], "FOUR_FOUR")}" spBarIndex="{a}">')
        w('        <spVERSION>4</spVERSION>')
        w('        <spClientProperties>')
        w('          <owner class="CLI_SectionImpl" reference="../.."/>')
        w('        </spClientProperties>')
        w('      </CLI__SectionImpl>')
        for bar in range(a, b):
            seen = set()
            for beat, name in ms[bar]["chords"]:
                if beat in seen:
                    continue
                seen.add(beat)
                bs = str(int(beat)) if beat == int(beat) else f"{beat:g}"
                w('      <CLI__ChordSymbolImpl resolves-to="CLI_ChordSymbolSP">')
                w('        <spVERSION>3</spVERSION>')
                w(f'        <spChord resolves-to="ExtChordSymbolSP" spName={quoteattr(name)} spOriginalName={quoteattr(name)}>')
                w('          <spVERSION>3</spVERSION>')
                w('          <spRenderingInfo resolves-to="ChordRenderingInfoSP" serialization="custom">')
                w('            <ChordRenderingInfoSP>')
                w('              <int>3</int>')
                w('              <enum-set enum-type="Feature"></enum-set>')
                w('              <null/>')
                w('            </ChordRenderingInfoSP>')
                w('          </spRenderingInfo>')
                w('        </spChord>')
                w(f'        <spPos resolves-to="PositionSP" spVERSION="2" spPos="[{bar}:{bs}]"/>')
                w('        <spClientProperties>')
                w('          <owner class="CLI_ChordSymbolImpl" reference="../.."/>')
                w('        </spClientProperties>')
                w('      </CLI__ChordSymbolImpl>')
    w('    </spItems>')
    w(f'    <spSize>{len(ms)}</spSize>')
    w('  </spChordLeadSheet>')
    w('  <spSongStructure class="SongStructureImpl" resolves-to="SongStructureImplSP">')
    w('    <spVERSION>3</spVERSION>')
    w('    <spSpts>')
    pos = 0
    for sec in parts:
        a, b = bounds[sec]
        rid, rname, _ = rhythms[a]
        ts = TS_NAMES.get(ms[a]["ts"], "FOUR_FOUR")
        ref = "../../../../spChordLeadSheet/spItems/CLI__SectionImpl" + (f"[{sec + 1}]" if sec else "")
        variation = "Main B-1" if names[sec].startswith("B") else "Main A-1"
        w(f'      <SongPartImpl resolves-to="SongPartImplSP" spRhythmId={quoteattr(rid)} spRhythmTs="{ts}" '
          f'spStartBarIndex="{pos}" spName={quoteattr(names[sec])} spNbBars="{b - a}">')
        w('        <spVERSION>3</spVERSION>')
        w(f'        <spRhythmName>{escape(rname)}</spRhythmName>')
        w(f'        <spParentSection class="CLI_SectionImpl" reference="{ref}"/>')
        w('        <spClientProperties>')
        w('          <owner class="SongPartImpl" reference="../.."/>')
        w('        </spClientProperties>')
        w('        <spHashMapRpIdValue>')
        w('          <entry>')
        w('            <string>rpVariationID</string>')
        w(f'            <string>{variation}</string>')
        w('          </entry>')
        w('        </spHashMapRpIdValue>')
        w('      </SongPartImpl>')
        pos += b - a
    w('    </spSpts>')
    w('    <spParentCls class="ChordLeadSheetImpl" reference="../../spChordLeadSheet"/>')
    w('    <spKeepUpdated>false</spKeepUpdated>')
    w('  </spSongStructure>')
    w('  <spMapUserPhrases/>')
    w('  <spClientPropertiesV3>')
    w('    <properties/>')
    w('    <owner class="Song" reference="../.."/>')
    w('  </spClientPropertiesV3>')
    w('</Song>')
    out_path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return [names[s] for s in parts], {rhythms[bounds[s][0]][1] for s in parts}


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    ok, ko = 0, []
    report = []
    for x in sorted(src.glob("*.musicxml")):
        meta = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
        try:
            ms = parse_measures(x)
            form, rh = build_song(meta["title"], meta["style"], meta.get("bpm"), ms, dst / (x.stem + ".sng"))
            report.append(f'{meta["title"]}\t{meta["style"]}\t{",".join(sorted(r or "?" for r in rh))}\t{" ".join(form)}')
            ok += 1
        except Exception as e:  # noqa: BLE001
            ko.append(f"{x.stem}: {e}")
    (dst / "_report.tsv").write_text("title\tiReal style\tJJazzLab rhythm\tform\n" + "\n".join(report) + "\n", encoding="utf-8")
    print(f"{ok} .sng files written, {len(ko)} failures")
    for e in ko:
        print("  FAILED", e)


if __name__ == "__main__":
    main()
