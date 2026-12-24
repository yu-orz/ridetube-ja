#!/usr/bin/env python3
"""Bake RideTube's 32 px Japanese UI/common-title and 16 px JIS X 0208 atlases.

Run `python3 kit/tools/bake_japanese.py` with Pillow to rebake from the
included RideTubeJapanese-Regular.otf (SIL OFL 1.1). Use `--subset-from
/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc` with fontTools to
regenerate the subset from face 0 (Noto Sans CJK JP Regular, version 2.004,
Ubuntu fonts-noto-cjk 1:20220127+repack1-1). `--check` verifies existing atlases
without Pillow or fontTools.

japanese-common-kanji.txt is the selected set, in code-point order on one
line. To reproduce the selection, count occurrences of JIS X 0208 kanji
(U+4E00–U+9FFF) not already needed by the UI in the Japanese Wikipedia
article-title dump (main namespace, including redirects; 2026-12-01):
https://dumps.wikimedia.org/jawiki/20261201/jawiki-20261201-all-titles-in-ns0.gz
SHA-256: 643b29daf607edbdfb22444e339eaae2e8cda137e860cca770f8f287afb957c6
Rank by descending count, then ascending code point. Take the longest ranked
prefix that fits alongside the UI and the full 16 px atlas, using the
height-first shelf packing below. Only the selected characters are stored;
the title dump and its counts aren't needed to rebake.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import unicodedata
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'kit/localization/fonts'
FONT = OUT / 'RideTubeJapanese-Regular.otf'
APP = ROOT / 'apps/jap_ridetube_ja/app.json'
LOCALE = ROOT / 'kit/runtime/locales/ja.json'
COMMON_KANJI = OUT / 'japanese-common-kanji.txt'
SOURCE_SHA256 = 'b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a'
ROW_BUDGET = 3472
UI_SIZE = 32
TITLE_SIZE = 16


def jis_x_0208():
    chars = set()
    for row in range(0x21, 0x7f):
        for col in range(0x21, 0x7f):
            try:
                chars.add((b'\x1b$B' + bytes((row, col)) + b'\x1b(B').decode('iso2022_jp'))
            except UnicodeDecodeError:
                pass  # Unassigned position in the 94×94 table
    assert len(chars) == 6879
    return chars


def charsets():
    ui = set(''.join(json.loads(LOCALE.read_text(encoding='utf-8')).values()))
    settings = json.loads(APP.read_text(encoding='utf-8'))['settings']
    ui.update(dict(next(s for s in settings if s['key'] == 'language')['options'])['ja'])
    common = set(chr(c) for c in range(0x20, 0x7f))
    # Japanese punctuation, hiragana, katakana, extensions and half-width kana.
    for lo, hi in ((0x3000, 0x30ff), (0x31f0, 0x31ff), (0xff61, 0xff9f)):
        common.update(chr(c) for c in range(lo, hi + 1) if unicodedata.category(chr(c)) != 'Cn')
    common.update('·…–—’‘“”×→✓✕')
    ui |= common
    jis = jis_x_0208()
    line, = COMMON_KANJI.read_text(encoding='utf-8').splitlines()
    frequent = set(line)
    assert line == ''.join(sorted(frequent)), 'Expected one line of unique kanji in code-point order'
    assert frequent <= jis and all('\u4e00' <= ch <= '\u9fff' for ch in frequent), 'Expected only JIS X 0208 kanji'
    extras = len(frequent - ui)
    assert extras >= 500, 'The UI atlas must include at least 500 additional common kanji'
    return {'japanese': ui | frequent, 'japanese-titles': jis | common}, extras


def subset_font(source, chars):
    from fontTools import subset
    from fontTools.ttLib import TTFont

    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise SystemExit('Unexpected Noto Sans CJK collection; see the source version in --help.')
    font = TTFont(source, fontNumber=0, recalcTimestamp=False)
    # This edition contains the correct JIS symbol U+2252 at CID 858, but omits it from the cmap.
    # U+2715 is an app icon; map it to the multiplication sign as in bake_korean.py.
    for table in font['cmap'].tables:
        if table.isUnicode() and table.format in (4, 12):
            table.cmap[0x2252] = 'cid00858'
            table.cmap[0x2715] = table.cmap[0xd7]
    missing = chars - {chr(c) for c in font.getBestCmap()}
    if missing:
        raise SystemExit('Missing in the source face: ' + repr(''.join(sorted(missing))))

    subs = subset.Subsetter()
    subs.options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 14]
    subs.populate(text=''.join(sorted(chars)))
    subs.subset(font)
    # A modified font has its own family and PostScript names (OFL).
    names = {1: 'RideTube Japanese', 3: 'RideTubeJapanese-Regular;2.004',
             4: 'RideTube Japanese Regular', 6: 'RideTubeJapanese-Regular'}
    for name in font['name'].names:
        if name.nameID in names:
            name.string = names[name.nameID]
    cff = font['CFF '].cff
    cff.fontNames[0] = names[6]
    cff.topDictIndex[0].FamilyName = names[1]
    cff.topDictIndex[0].FullName = names[4]
    font.save(FONT)


def bake_atlases(sets):
    import bake_fonts as baker
    from PIL import ImageFont

    font_sha = hashlib.sha256(FONT.read_bytes()).hexdigest()
    def bake(name, size):
        font = ImageFont.truetype(str(FONT), size)
        missing = bytes(font.getmask('\uffff'))
        absent = [ch for ch in sorted(sets[name]) if not ch.isspace() and bytes(font.getmask(ch)) == missing]
        if absent:
            raise SystemExit('Missing in the subset: ' + repr(''.join(absent)))
        # Height-first shelf packing saves rows without shrinking the UI font.
        def order(ch):
            x0, y0, x1, y1 = font.getbbox(ch, anchor='ls')
            return (-(y1 - y0), -(x1 - x0), ch)
        baker.load = lambda _name, _var, _size: font
        return baker.bake(FONT.name, None, size, sorted(sets[name], key=order))

    ui = bake('japanese', UI_SIZE)
    titles = bake('japanese-titles', TITLE_SIZE)
    if ui['atlasH'] + titles['atlasH'] > ROW_BUDGET:
        raise SystemExit(f'Japanese atlases exceed the shared GPU row budget: {ui["atlasH"]} + {titles["atlasH"]}')
    for name, atlas in (('japanese', ui), ('japanese-titles', titles)):
        key = hashlib.sha256(json.dumps(atlas, separators=(',', ':')).encode()).hexdigest()[:16]
        data = {'family': name, 'source': FONT.name + ' (OFL-1.1)', 'fontSha256': font_sha,
                'cacheKey': key, 'sizes': [atlas]}
        (OUT / (name + '.json')).write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8')


def verify(sets, extras):
    rows = 0
    font_sha = hashlib.sha256(FONT.read_bytes()).hexdigest()
    for name, chars in sets.items():
        path = OUT / (name + '.json')
        data = json.loads(path.read_text(encoding='utf-8'))
        assert data['fontSha256'] == font_sha, name + ': not baked from the checked-in subset'
        atlas, = data['sizes']
        glyphs = atlas['glyphs']
        lost = [ch for ch in sorted(chars) if str(ord(ch)) not in glyphs]
        assert not lost, (name, lost)
        assert len(glyphs) == len(chars), name + ': atlas has unlisted glyphs; rebake it'
        stride = atlas['atlasW']
        pixels = zlib.decompress(base64.b64decode(atlas['alpha']))
        assert len(pixels) == stride * atlas['atlasH'], name + ': bad alpha dimensions'
        for ch in chars:
            if not ch.isspace():
                x, y, w, h, *_ = glyphs[str(ord(ch))]
                assert any(any(pixels[row * stride + x:row * stride + x + w])
                           for row in range(y, y + h)), (name, ch, 'blank glyph')
        assert atlas['atlasH'] <= 4096, name
        assert atlas['size'] == (UI_SIZE if name == 'japanese' else TITLE_SIZE), name
        rows += atlas['atlasH']
        common = f' ({extras} common kanji beyond the UI set)' if name == 'japanese' else ''
        print(f'{name}: {len(glyphs)} glyphs, {atlas["size"]} px, '
              f'{atlas["atlasW"]} x {atlas["atlasH"]}, {path.stat().st_size} bytes{common}')
    assert rows <= ROW_BUDGET, rows
    print(f'Total: {rows}/{ROW_BUDGET} rows; subset: {FONT.stat().st_size} bytes')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--subset-from', type=Path)
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    sets, extras = charsets()
    if args.subset_from:
        subset_font(args.subset_from, set.union(*sets.values()))
    if not args.check:
        bake_atlases(sets)
    verify(sets, extras)


if __name__ == '__main__':
    main()
