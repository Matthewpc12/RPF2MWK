#!/usr/bin/env python3
"""Lighter-graphics settings made from the player's own RomFS, for a gsys / agl game whose LOD, shadow, effect and grass settings are values in a BYML parameter archive
(game.tsv lite_archive and lite_cut rows, dm/games/README.md). Each lite_cut row names its group (detail: textures, scenery draw distance; light: shadows and lights;
grass: grass and foliage draw distance; model: mesh LOD distances; polygon: the mesh LOD offset and the busy-scene GPU tiers; far: far models and the horizon; vfx: effects' draw distance and
the ambient effects' range and count; racers: the karts' and drivers' own LOD), members of the archive (a regular
expression searched in the member's name), a key path under them and one value per level (lite, low, ultra, extreme): a factor 0.05 to 1 (a float multiplied, an integer
multiplied and rounded, never under 1 where it was 1 or more: 0 may mean no limit), or +n (an integer added, n 0 to 4). The player picks a level per group; every word changes in place, so the members, the SARC and the decompressed archive keep their sizes (the
game's resource size table holds them).

The pack step (scripts/pack_android.py lite_overlays, on the phone or the PC) writes the table into the pack: <pack>/lite/base.sarc (the archive decompressed) and
<pack>/lite/words.tsv (each word's offset, group and the 4 bytes each level writes there), listed in pack.tsv's lite_table row (VERSION, then the folder). At a start the launcher (LiteMod.java)
writes the chosen combination as a RomFS overlay, the archive in a zstd frame of raw blocks (compose and raw_frame here are its model; the game reads the frame's content,
which is what the resource size table checks), and passes it as DM_ROMFS_OVERLAY before the player's mods. This command writes zips for the Mods row instead:
<out>/<game name>-<name>.zip laid out as romfs/<archive path>, compressed, one combination (--detail … --far) or every group at each level. Nothing of the game is in this
repository: all of it is made from the player's dump and stays with it.

Usage: lite_mod.py <romfs> <out dir> [--game ID] [--show] [--detail L] [--model L] [--polygon L] [--far L]   (L: off, lite, low, ultra, extreme)
  <romfs>: a RomFS folder, a RomFS image, or a .nup's <file>.nup:update/<version>/romfs (dm/tools/romfs.py). --show lists every word and what each level writes. Exit 1 on error."""
import argparse, os, re, struct, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'dm/tools')); sys.path.insert(0, str(HERE.parent / 'dm/games'))
import romfs, nup, scene_res as sr   # noqa: E402
import game   # noqa: E402

LEVELS = ('lite', 'low', 'ultra', 'extreme')   # extreme: Ultra performance, for the weakest devices: every distance at its least (shadows only beside the camera)
GROUPS = ('detail', 'light', 'grass', 'model', 'polygon', 'far', 'vfx', 'racers')   # LiteMod.GROUPS in the launcher, in this order
TABLE, BASE = 'words.tsv', 'base.sarc'
VERSION = 12   # pack.tsv's lite_table row; LiteMod.VERSION: a pack with another asks for Prepare again
RAW_BLOCK = 128 * 1024   # zstd's largest block


def value(text, row):
    """A lite_cut value: ('mul', factor) or ('add', n)"""
    try:
        if text.startswith('+'):
            n = int(text[1:])
            if 0 <= n <= 4: return ('add', n)
        else:
            f = float(text)
            if 0.05 <= f <= 1: return ('mul', f)
    except ValueError: pass
    raise sr.Error(f'lite_cut {row}: {text!r} is neither a factor 0.05 to 1 (a cut, never more than the game\'s own) nor +0 to +4')


def rows(g):
    """→ (archive path, [(group, member regex, [key path parts], {level: (op, value)})]) from the profile"""
    arch = g.get('lite_archive')
    if not arch: raise sr.Error(f'{g.id}: the profile has no lite_archive row')
    cuts = []
    for r in g.values('lite_cut'):
        if len(r) != 3 + len(LEVELS) or r[0] not in GROUPS: raise sr.Error(f'lite_cut {r}: a group ({", ".join(GROUPS)}), member regex, key path, then a value for each of {", ".join(LEVELS)}')
        v = {lv: value(x, r) for lv, x in zip(LEVELS, r[3:])}
        if len({op for op, _ in v.values()}) != 1: raise sr.Error(f'lite_cut {r}: all factors or all +n')
        cuts.append((r[0], re.compile(r[1]), r[2].split('/'), v))
    if not cuts: raise sr.Error(f'{g.id}: the profile has no lite_cut row')
    return arch, cuts


def words(byml, parts, kinds):
    """[(offset, value)] of the words under the key path of these kinds (0xD2 float, 0xD1 integer): a part is a key, alternatives a|b, or * (any key or index); a path
    that is not there gives nothing"""
    out, seen = [], set()
    def walk(off, i):
        for k, t, v, at in byml.children(off):
            if parts[i] != '*' and k not in parts[i].split('|'): continue
            if i == len(parts) - 1:
                if t not in kinds: raise sr.Error(f'{byml.label}: {"/".join(parts)} at {at:#x} is of type {t:#x}, not {" or ".join("a float" if k == 0xD2 else "an integer" for k in kinds)}')
                if at not in seen: seen.add(at); out.append((at, struct.unpack_from('<f' if t == 0xD2 else '<i', byml.b, at)[0]))
            elif t in (0xC0, 0xC1, 0x20): walk(v, i + 1)
    walk(byml.root, 0)
    return out


def plan(sarc, arch, cuts):
    """→ [(absolute offset, group, {level: the 4 bytes it writes}, member, path, old value)]; a word two rows reach takes the first row's"""
    out, taken = [], set()
    for name, s, e in sr.sarc_members(sarc, arch):
        b = None
        for grp, rx, parts, v in cuts:
            if not rx.search(name): continue
            if b is None:
                if sarc[s:s + 2] != b'YB': break
                b = sr.Byml(sarc[s:e], f'{arch}/{name}')
            add = v[LEVELS[0]][0] == 'add'
            for at, old in words(b, parts, (0xD1,) if add else (0xD2, 0xD1)):
                if s + at in taken: continue
                taken.add(s + at)
                new = {lv: struct.pack('<i', old + n) if add else struct.pack('<i', max(1, round(old * n)) if old >= 1 else old) if isinstance(old, int) else struct.pack('<f', sr.f32(old * n)) for lv, (_, n) in v.items()}
                out.append((s + at, grp, new, name, '/'.join(parts), old))
    return out


def compose(sarc, plan_, choice):
    """The archive with each group at its chosen level (choice: {group: level}; a group not in it, or 'off', stays as shipped)"""
    new = bytearray(sarc)
    for at, grp, new4, *_ in plan_:
        lv = choice.get(grp, 'off')
        if lv != 'off': new[at:at + 4] = new4[lv]
    return bytes(new)


def raw_frame(data):
    """One zstd frame of raw blocks holding data, as the launcher writes it (LiteMod.frame): single segment, a 4-byte content size, no checksum"""
    out = bytearray(b'\x28\xb5\x2f\xfd') + bytes([0xA0]) + struct.pack('<I', len(data))
    for i in range(0, max(len(data), 1), RAW_BLOCK):
        part = data[i:i + RAW_BLOCK]; last = i + RAW_BLOCK >= len(data)
        out += (len(part) << 3 | int(last)).to_bytes(3, 'little') + part
    return bytes(out)


def load(root, g):
    """→ (archive path, its zstd frame header, its dictionary or None, the decompressed SARC, the plan) from this RomFS; Error when the rows do not fit it (another build)"""
    arch, cuts = rows(g); z = nup.zstd()
    src = os.path.join(root, arch)
    if not romfs.exists(src): raise sr.Error(f'{src}: missing (the profile\'s lite_archive names it; another build?)')
    raw = romfs.open(src, 'rb').read(); head = sr.frame_header(raw); zdict = None
    if head['dict_id']:
        dicts = sr.dictionaries(root, z)
        if head['dict_id'] not in dicts: raise sr.Error(f'{arch}: its frame needs zstd dictionary {head["dict_id"]}, which {sr.ZSDIC} does not have')
        zdict = z.ZstdDict(dicts[head['dict_id']])
    sarc = z.decompress(raw, zstd_dict=zdict) if zdict else z.decompress(raw)
    p = plan(sarc, arch, cuts)
    for grp in GROUPS:
        if any(c[0] == grp for c in cuts) and not any(w[1] == grp for w in p): raise sr.Error(f'{arch}: no lite_cut row of group {grp} reaches a word (another build?)')
    return arch, head, zdict, sarc, p


def make(root, out, g):
    """The table for the pack (scripts/pack_android.py): <out>/base.sarc and <out>/words.tsv → {group: words}"""
    arch, _, _, sarc, p = load(root, g)
    out = Path(out)
    sr.write_atomic(out / BASE, sarc)
    lines = [f'# scripts/lite_mod.py: offset, group, then the 4 bytes (hex) each level writes: {", ".join(LEVELS)}\n', f'archive\t{arch}\n', f'size\t{len(sarc)}\n']
    lines += [f'{at}\t{grp}\t' + '\t'.join(new4[lv].hex() for lv in LEVELS) + '\n' for at, grp, new4, *_ in p]
    sr.write_atomic(out / TABLE, ''.join(lines).encode())   # last: a folder without it is unfinished
    return {grp: sum(1 for w in p if w[1] == grp) for grp in GROUPS}   # words each group reaches (a +0 or ×1 level writes them as they are)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('romfs'); ap.add_argument('out'); ap.add_argument('--game'); ap.add_argument('--show', action='store_true')
    for grp in GROUPS: ap.add_argument(f'--{grp}', choices=('off',) + LEVELS)
    a = ap.parse_args()
    try:
        g = game.load(a.game); arch, head, zdict, sarc, p = load(a.romfs, g)
        if a.show:
            for at, grp, new4, m, path, old in p: print(f'{grp}\t{m}\t{path}\t{old:g} -> ' + ' / '.join(f'{struct.unpack("<f" if isinstance(old, float) else "<i", new4[lv])[0]:g}' for lv in LEVELS))
        picked = {grp: getattr(a, grp) for grp in GROUPS if getattr(a, grp)}
        combos = [(('-'.join(picked.get(grp, 'off') for grp in GROUPS)), picked)] if picked else [(lv, {grp: lv for grp in GROUPS}) for lv in LEVELS]
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        base = re.sub(r'[^A-Za-z0-9]+', '', g.get('name', g.id)); z = nup.zstd()
        for name, choice in combos:
            data = compose(sarc, p, choice)
            P = z.CompressionParameter
            packed = z.compress(data, options={P.compression_level: sr.LEVEL, P.content_size_flag: 1, P.dict_id_flag: int(bool(head['dict_id']))}, **({'zstd_dict': zdict} if zdict else {}))
            if (z.decompress(packed, zstd_dict=zdict) if zdict else z.decompress(packed)) != data: raise sr.Error(f'{arch}: the new archive does not decompress to the rewritten bytes')
            zp = out / f'{base}-{name}.zip'; tmp = zp.with_name(zp.name + '.partial')
            with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED) as zf: zf.writestr('romfs/' + arch, packed)
            os.replace(tmp, zp)
            print(f'{zp}: {sum(1 for at, grp, new4, *_ in p if choice.get(grp, "off") != "off" and new4[choice[grp]] != sarc[at:at + 4])} values changed')
    except (sr.Error, struct.error, IndexError, KeyError, ValueError, OSError) as e:
        sys.exit(f'[RED] {e}')


if __name__ == '__main__':
    main()
