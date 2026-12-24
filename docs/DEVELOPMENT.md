# Developer notes

Paths and commands below are from the repository root.

## This fork

`yu-orz/ridetube-ja` is the Japanese fork of [JustAnotherPU/ridetube](https://github.com/JustAnotherPU/ridetube), based on upstream's `main` at f84f2f4. The repository is private: the car reads it with a GitHub token, and its catalog is the repository's GitHub release tagged `catalog`. What differs from upstream is in the [CHANGELOG](../CHANGELOG.md) and, in Japanese, in the [README](../README.md): the app id `jap_ridetube_ja`, Japanese as the default language (strings and fonts), the service `jap-ridetube-d` 0.5.16 (it knows both app ids) and the release tooling below. One default differs from upstream's: the Language setting starts on 日本語 instead of Auto. Every feature and every other default is as upstream's.

### Build and publish the catalog

Everything up to `publish.py --dry-run` below was run through on a development computer (Ubuntu 22.04, Python 3.12, Node 24, Docker). Nothing of this fork has been checked on a car yet.

```sh
mkdir -p oap-sdk && printf 'module.exports = {};\n' > oap-sdk/index.js && printf '{"name":"oap-sdk","version":"0.0.0-stub","main":"index.js"}\n' > oap-sdk/package.json   # throw-away, git-ignored, never commit a real SDK
python3.12 kit/tools/build.py jap_ridetube_ja
node kit/tools/test_runtime.js && node kit/tools/test_life.js && node kit/tools/test_parked.js && node kit/tools/test_qr.js && node kit/tools/test_ridetube.js
tools/check_node8.sh                       # Docker
python3 kit/tools/bake_japanese.py --check
(cd native/ytdec && make test && make target)                      # make target needs Docker
(cd native/jap-ridetube-d && MGU_STORE=<a clone of github.com/robertnisipeanu/mgu-store> PYTHON=python3.12 ./build.sh)
node <mgu-store clone>/deploy/hu artifact native/mgu-render-id7-touch --out native/mgu-render-id7-touch/dist
python3 tools/release.py                   # dist/release/
python3 tools/publish.py --dry-run && python3 tools/publish.py
```

- `oap-sdk`: `build.py` copies `oap-sdk/index.js` and `oap-sdk/package.json` into the package as `node_modules/oap-sdk`, so the folder has to be there. `release.py` strips that folder out of the published package and refuses a package that still has it. The stub is throw-away and git-ignored; never commit a real SDK.
- Why the stub is enough: the Store's documentation says that a repository ships no BMW SDK, and that a package whose code calls `require('oap-sdk')` without shipping the module has it generated on the head unit from a stock BMW app there (mgu-store: `docs/PUBLISHING.md`, "Rules for every layout"; `deploy/README.md`, "Packages built elsewhere"). So a real extracted SDK is not needed to build the publishable package here. That is an inference from the documentation and the code; the first install on the car is its proof.
- `build.sh` runs the service's tests. With Ubuntu 22.04's ffmpeg 4.4.2 two fetcher tests fail in `test_ytfetch.py` (`test_audio_flatten` and `test_fetch_matches_old_pipeline`): ffprobe reports the first AAC packet's duration as `N/A`. With a current static ffmpeg (BtbN n8.1; put its `bin` first in `PATH`) they pass.
- `release.py` refuses a `BUILT` in `ytd.js` later than today (UTC), so bump it on the day of the release. It takes `jap-node22` from `../mgu-apps/dist` or downloads the pinned mgu-apps artifact, strips the SDK out of the app package (the staged `dist/jap_ridetube_ja@<version>.tgz` and `.mgu` are removed once their stripped copy is in `dist/release/`), and needs `native/mgu-render-id7-touch/dist/`, since the catalog lists Full-width touch as an optional tool. Everything in `dist/release/` is uploaded.
- `publish.py` needs a `gh` login that can write to the repository. It creates or reuses the `catalog` release, uploads the assets, reads their API URLs with `gh api`, rewrites `dist/release/catalog.json` (`release.py --catalog-only --asset-urls`) and uploads `catalog.json` last. A private repository's assets are downloaded by the car with its token from their API URLs, not from the public download links (mgu-store: `docs/PUBLISHING.md`, the `artifact` row), so `--asset-urls` takes a JSON object mapping each asset name to `https://api.github.com/repos/yu-orz/ridetube-ja/releases/assets/<id>`. `--dry-run` prints that plan and stops. Keep tokens, and a `catalog.json` that names the assets, out of the repository and the docs.
- The same version, published again: `publish.py` uploads with `gh release upload --clobber`, so an asset whose name is already in the `catalog` release is replaced, and its GitHub API asset URL changes with it. If the run stops after that and before `catalog.json` is uploaded last, the published catalog points at assets that are gone until `publish.py` is run again. A new version leaves the old assets where they are, so that is safe. Bump the version whenever published content changes; if a same-version republish is interrupted, run it again.

### Syncing with upstream

`git fetch upstream && git merge upstream/main`. Conflicts are likely in `apps/jap_ridetube_ja/app.json`, `kit/tools/build.py`, `kit/tools/localize.py`, `kit/runtime/i18n.js`, `kit/runtime/fonts.js` and `kit/runtime/mgu.js`, the paths in `kit/tools/test_runtime.js`, `kit/tools/test_ridetube.js`, `native/jap-ridetube-d/test/test_ytd.js` and `tools/check_node8.sh`, in `native/jap-ridetube-d/ytd.js`, `tools/release.py`, `CHANGELOG.md` and the READMEs. New English strings from upstream need rows in `kit/runtime/locales/ja.json` and a rebake: `python3 kit/tools/bake_japanese.py` (Pillow), then `python3 kit/tools/bake_japanese.py --check`. `node kit/tools/test_runtime.js` fails on a missing row and on a glyph the atlas lacks.

## Layout

| Path | |
|---|---|
| `apps/jap_ridetube_ja` | the app (Node 8, the iDrive's own app runtime) |
| `kit/` | the idrive7-apps app kit, trimmed to the modules RideTube uses |
| `native/jap-ridetube-d` | the service on the car: player, fetcher, account, search, thumbnails |
| `native/ytdec` | the H.264 decoder that draws into the renderer's video layer |
| `native/mgu-render-id7-touch` | Full-width touch, the optional Store tool that gives apps the screen's left edge |
| `tools/release.py` | lays out the Store catalog (`catalog.json` and its assets) |

## Build and test on a computer

```sh
node kit/tools/test_runtime.js && node kit/tools/test_life.js && node kit/tools/test_parked.js \
  && node kit/tools/test_qr.js
(cd native/jap-ridetube-d && node test/test_ytd.js && node test/test_thumb.js && python3.12 -I test/test_ytfetch.py)
(cd native/ytdec && make test && make target)     # make target needs Docker
node tools/test_sequences.js --seed 1     # command sequences against the service (stop, quality, pause, seek during a start)
tools/check_node8.sh     # the car runs ytd.js and the app on Node 8: node --check in the node:8 image (Docker)
```

A release needs an `oap-sdk` folder: upstream's is extracted from a BMW app you own (`node kit/tools/extract_sdk.js
<javascript/app.js of a BMW app>`; never commit it); in this fork a throw-away stub is enough for the published
package (["This fork"](#this-fork)). Then:

```sh
python3 kit/tools/build.py jap_ridetube_ja && node kit/tools/test_ridetube.js
export MGU_STORE=<a clone of the MGU Store>
(cd native/jap-ridetube-d && ./build.sh)      # jap-node22 is built in github.com/JustAnotherPU/mgu-apps
python3 tools/release.py      # dist/release/ (with mgu-apps' jap-node22, sha256-pinned): upload every file to a GitHub release tagged "catalog"
```

The tests need Node 18 or newer, Python 3.12 and ffmpeg.

## Translations

`build.py` defaults to Japanese (`--language ja`), with no suffix on the package version. For
English HMI resources, pass `--language en`. Fresh installs start with Japanese selected in
RideTube's Language setting; select Auto to follow iDrive's language instead.

The app's menus come in the languages listed in the [README](../README.md). To add one:

1. Copy `kit/runtime/locales/fr.json` to `kit/runtime/locales/<code>.json`, where `<code>` is the two-letter
   language code (`sv` for Swedish, `pl` for Polish). Keep the keys, which are the English text, and translate
   the values.
2. Keep every `{placeholder}` as it is. A key with `|` in it is a plural: write the singular and the plural form,
   separated by `|`.
3. Keep the rail names (Home, Subs, Later, Playlists, History) short: each has about 90 pixels.
4. Add the language to the Language setting in `apps/jap_ridetube_ja/app.json`: its code and its own name
   (`["sv", "Svenska"]`).
5. Run `node kit/tools/test_runtime.js`. It checks that every string has a row, that the placeholders match and
   that the fonts have every letter.

Auto picks up the new catalog. The HMI menu uses the build's language; `--language en` also builds
translated HMI tables for the car languages with a catalog. To test that build, set
`RIDETUBE_BUILD_LANGUAGE=en` when running `test_runtime.js`. A language with different plural rules
or characters outside the existing fonts also needs runtime support.

After editing `ja.json`, run `python3 kit/tools/bake_japanese.py` (Pillow required) and
`python3 kit/tools/bake_japanese.py --check`. If the subset lacks a new glyph, regenerate it
with `--subset-from` and the matching Noto Sans CJK JP collection documented in `--help`
(fontTools required). The 32 px UI and common-kanji atlas and the 16 px JIS X 0208 fallback share a 3,472-row budget
(`ROW_BUDGET` in `bake_japanese.py`), the rows of upstream's two Chinese atlases. That is the budget of the Japanese pair alone: the package ships the Chinese and Korean atlases too, and a session that shows Japanese, Chinese and Korean titles loads all five, 9,916 rows against upstream's 6,448, plus the Latin atlases. That sum matters on an old mgu-render only: the 8,192 rows of two 1024 x 4096 columns that upstream's changelog describes belong to a renderer before 0.6.23, where an atlas that finds no room draws its lines blank. With mgu-render 0.6.23 or newer an app's glyphs are freed when it closes, and from 0.6.32 the app on screen gets room for all it draws; the shared pool for glyph atlases is 64 MiB (MGU Store: `native/mgu-render/CHANGELOG.md` and `PROTOCOL.md`). The catalog requires mgu-render 0.6.11 or newer; the version the car runs is not verified.
