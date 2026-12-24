# RideTube 日本語版

[English（上流の README）](README.en.md) · [简体中文](README.zh-CN.md) · [ガイド](docs/GUIDE.md) · [CHANGELOG](CHANGELOG.md) · [開発者向けメモ](docs/DEVELOPMENT.md)

**BMW iDrive 7（MGU）で YouTube を再生する非公式クライアント、RideTube の日本語フォークです。** アプリ ID は `jap_ridetube_ja` で、初期状態で日本語になります。既定値を変えたのは「言語」だけで、Auto から日本語になっています。機能と、それ以外の設定の既定値は上流のままです。このフォークはまだ車で確認していません（[車での確認チェックリスト](#車での確認チェックリスト)）。

RideTube は車のヘッドユニット上で動き、車自身のインターネット接続を使います。ホーム、登録チャンネル、後で見る、履歴、再生リスト、検索、チャンネル、チャプターがあり、音声は車のメディアプレーヤーから出ます。機能の詳細は[ガイド](docs/GUIDE.md)（英語）にあります。

上流は [JustAnotherPU/ridetube](https://github.com/JustAnotherPU/ridetube)（`main` の f84f2f4 時点）で、ライセンスは GPL-3.0-or-later です。このリポジトリ `yu-orz/ridetube-ja` は非公開です。MGU Store から読むには、読み取り権限のある GitHub トークンが要ります。

> [!IMPORTANT]
> RideTube は無料です。商用目的では使わないでください。販売する、インストール料を取る、有料の製品に同梱することはしないでください。

> [!WARNING]
> **実験的な非公式ソフトです。** RideTube は YouTube の非公式クライアントで、Google および YouTube とは提携も承認も後援も受けていません。利用は自己責任です。YouTube の利用規約と地域の法令を守り、安全に使う責任は利用者にあります。既定では、映像は停車中だけ表示されます。

## 上流との違い

| 項目 | 上流 | このフォーク |
|---|---|---|
| アプリ ID | `jap_ridetube` | `jap_ridetube_ja`（`apps/jap_ridetube_ja/`） |
| アプリ名、バージョン、`loggingId` | RideTube、0.7.4、`OAA6` | 同じ |
| 既定の言語 | Auto（車の言語。なければ英語） | 日本語。新規インストールで「言語」に「日本語」が選ばれる |
| 選べる言語 | Auto と、英語を含む 11 言語 | 同じ 11 言語はそのまま。日本語を追加（Auto を含め 13 択） |
| 文言 | 英語を含む 11 言語 | 日本語を追加。`kit/runtime/locales/ja.json`（323 行）と、スマホリモコンのページの 32 文言 |
| フォント | ラテン文字、キリル文字、中国語、韓国語のアトラス | 日本語のアトラス 2 枚を追加（既存のものも同梱） |
| 再生サービス `jap-ridetube-d` | 0.5.15 | 0.5.16。`jap_ridetube_ja.json` を先に探し、次に `jap_ridetube.json` を探す |
| リリースの手順 | `tools/release.py`（公開リポジトリ向け） | `tools/release.py` と `tools/publish.py`（非公開リポジトリ向け） |

サービスの ID、パス、ソケット（`/run/jap-ridetube-d/ctl.sock`）、systemd unit は上流と同じです。MainApp のレジストリ（車が持つアプリの一覧）を信頼できるかの確認、uid の範囲、ソケットのパーミッションも変えていません。`state/app-uid.json` は `{uid, appId}` を保存するようになり、以前のキャッシュは上流版として扱われます。詳しくは [jap-ridetube-d の README](native/jap-ridetube-d/README.md#security-notes)（英語）にあります。

既定値は「言語」以外そのままなので、「走行中の映像表示」はオフで、映像は停車中だけ表示されます（走行中は音声のみです）。この設定は停車中に変えたものだけ有効になり、その前に免責の確認画面が表示されます。

### 日本語のフォント

車にはシステムフォントがなく、文字はあらかじめ画像にした字形（アトラス）で描きます。日本語には、Noto Sans CJK JP Regular 2.004 から必要な字だけを抜いたフォントを「RideTube Japanese」という名前で同梱しています（SIL OFL 1.1、`kit/runtime/fonts/OFL-NotoSansJP.txt`）。アトラスは次の 2 枚です。

| アトラス | サイズ | 字形数 | 行数 | 入っている字 |
|---|---|---|---|---|
| `japanese` | 32 px | 1,533 | 1,483 | `ja.json` の全文字、ASCII、かな、日本語の約物、よく使う漢字 837 字 |
| `japanese-titles` | 16 px | 7,112 | 1,985 | JIS X 0208 の全文字（タイトルの補助） |

2 枚で 3,468 行で、上流の中国語アトラス 2 枚（3,472 行）と同じ大きさです。その分パッケージは大きくなり、アプリは約 5.2 MB です（上流の英語版は約 3.7 MB）。中国語と韓国語のアトラスも同梱したままで、CJK のアトラスはパッケージに 5 枚入っています。5 枚全部が GPU に載る場合の行数は、[既知の制限](#フォント)に書いてあります。

よく使う漢字 837 字は、日本語版 Wikipedia の記事名への出現回数で選びました（2026-12-01 のダンプ。同順ならコードポイント順）。一覧は `kit/localization/fonts/japanese-common-kanji.txt` にあり、再生成にネットワークは要りません。

## 車へのインストール

前提は上流と同じです。iDrive 7（MGU、ID7）の BMW に MGU Store が入っていて、Store のアップリンク（`mgu-uplink`。RideTube にインターネット接続を渡すツール）で車がオンラインにつながっていることが必要です（[上流の README](README.en.md#requirements)）。このフォークは非公開リポジトリなので、さらに読み取り権限のある GitHub トークンが要ります。

以下の画面名は MGU Store の日本語 UI のものです。

### 1. トークンを登録する

1. github.com で fine-grained の personal access token を作ります。
   - Resource owner: `yu-orz`
   - Repository access: 「Only select repositories」で `ridetube-ja` のみ
   - Permissions: Contents を Read-only にする
   - 有効期限：No expiration（期限があると、切れたときに車が読めなくなります）
2. 車の Store で「設定」→「アカウント」→「トークンを追加」から入力します。スマホのページからでも登録できます。パソコンからなら、MGU Store のクローンで `node mgu-install.js token --identity <key>` です（車の root の SSH 鍵を指定します）。

「GitHub でサインイン」でも読めますが、その場合は mgu-store の GitHub App をリポジトリにインストールしておく必要があります。トークンはリポジトリにもスクリーンショットにも入れないでください。

### 2. 既存の RideTube を削除する（入れている場合）

上流版も簡体中文版も、アプリ ID は `jap_ridetube` で、再生サービス `jap-ridetube-d` を別のソースから入れています。そのままではこのフォークのサービスを入れられないので、先に削ります。

1. 古い RideTube でログアウトします。上流の[アンインストール手順](docs/GUIDE.md#uninstall)と同じです。
2. Store で RideTube（アプリ）を削除してから、`jap-ridetube-d` を削除します。
3. `jap-node22` とほかのツールは残します。

理由は 2 つあります。1 つは MGU Store の仕組みです。コンポーネント ID は車全体で一意で、入っているものは入れたソースからしか更新できず、別のソースの同じ ID はブロックされて選べません。もう 1 つは、古いデーモンが `jap_ridetube_ja` を知らないため、新しいアプリが接続できないことです。

アプリの設定は引き継がれません（アプリ ID が違います）。サービスを削除するとき、ログイン情報、視聴位置、ダウンロードした動画が残るかどうかは未確認です。残したいものがあれば、削除前に確かめておいてください。

### 3. ソースを追加してインストールする

1. 「ソース」→「ソースを追加」で `yu-orz/ridetube-ja` と入力します。`owner/repo` の形だけにします（末尾に `:releases` を付けると拒否されます）。
2. 種類は「リリース」を選びます。カタログは `catalog` というタグの GitHub リリースです。
3. RideTube をインストールします。Store が、再生サービス `jap-ridetube-d`（プレーヤー、yt-dlp の取得部、映像のデコーダー）と `jap-node22` も一緒に入れます。

依存するツールのバージョンは上流と同じです。`mgu-render` 0.6.11 以上、`mgu-deploy` 0.7.0、`mgu-python` 1.0.2、`mgu-inputgate` 1.0.0 です。上流版で動いていた車なら、そのまま使えます。

アプリを開くと日本語になっています。あとは[車での確認チェックリスト](#車での確認チェックリスト)の順に確かめてください。

任意：画面の端までタッチできるようにする `mgu-render-id7-touch`（Full-width touch）も、同じソースにあります（[ガイド](docs/GUIDE.md#install-notes)）。

## 車での確認チェックリスト

パソコン上で確認できたのは、ビルド、テスト一式、パッケージの中身までです。次は車でしか確認できません。2026-12-24 時点ですべて未確認です。初回インストールのあと、上から順に見てください。

| # | 確認すること | よい状態 | 状態 |
|---|---|---|---|
| 1 | 表示言語 | アプリの各画面、車のアプリメニュー、設定画面が日本語 | 未確認 |
| 2 | 文字 | ホーム、検索結果、プレーヤー、設定、スマホリモコンのページで、かなと漢字が抜けずに表示される | 未確認 |
| 3 | タイトルの鮮明さ | よく使う漢字だけのタイトルはくっきり。837 字に入らない漢字を含むタイトル（例：「鸚鵡」）は少しソフトだが、最後まで表示される | 未確認 |
| 4 | 走行中 | プレーヤーに「走行中・音声のみ」と出て、映像は表示されない | 未確認 |
| 5 | 設定の既定値 | インストール直後、「設定」の「走行中の映像表示」がオフ | 未確認 |
| 6 | 基本動作 | ログイン、検索、再生ができる | 未確認 |
| 7 | サービスのログとレジストリ | `ctl.sock: app uid <n> only (0600)` の `<n>` が日本語版アプリの uid。レジストリの項目の所有者が MainApp（uid 12201）か root で、group にも other にも書き込み権限がない | 未確認 |
| 8 | 言語の切り替え | 「言語」を English、中文、한국어 に変えると表示が変わり、「日本語」に戻せる | 未確認 |
| 9 | アトラスの収まり | 日本語のタイトルの一覧、次に中国語のタイトルの一覧、次に韓国語のタイトルの一覧を、この順で開く。ほかのカスタムアプリも入れた状態で行う。空白の行も抜けている文字もない | 未確認 |

4 と 5 は、運転者が運転中に操作しない形で確認してください。

9 で空白の行が出たら、全アプリ共通の GPU の領域が満杯で、そのアトラスを置く場所がなかったことを意味します。どのアトラスが空白になるかは、タイトルが出てくる順番で変わります。これが出るのは、古い mgu-render（0.6.23 より前）の車です。0.6.23 以降はアプリが閉じるとそのアプリの字形が解放されます。利用者の車でどのバージョンが動いているかは、実車では未確認です（[既知の制限](#フォント)）。

7 は root で確認します。ログは `journalctl -u jap-ridetube-d` です。項目の所有者とモードは、`stat -c '%U:%G %a' /var/opt/public/oap/oap_12201/data/apps/jap_ridetube_ja.json` で見られます。

デーモンが項目を信頼するのは、次の 3 つをすべて満たすときです。

- `oap_12201` から項目までの各部分がシンボリックリンクでない
- 所有者が MainApp か root である
- other に書き込み権限がない

group への書き込み権限は見ていません。車上での実際の所有者とモードは未確認です。

上流の動作確認は BMW X5 xDrive45e（G05）1 台です（[上流の README](README.en.md#tested-on)）。

## 既知の制限

### フォント

- 文字列は 1 本のアトラスからまとめて描きます。日本語の UI 用アトラスは 32 px の 1 サイズしかないため、それより大きい文字は拡大して描きます。ログイン画面の見出し（44 px）や一部の案内文（34 px）が該当し、少しソフトに見えます。
- よく使う漢字 837 字に入らない漢字を含むタイトルは、文字列全体を 16 px のアトラスから拡大して描きます。JIS X 0208 の範囲なら最後まで表示されますが、輪郭は甘くなります。
- JIS X 0208 にも UI 用の文字セットにも無い文字は、中国語のアトラスがその文字列全体をカバーしている場合だけそこから描き、そうでなければ表示されません。絵文字、一部の記号、希少な漢字が該当します。
- 車の GPU にアトラスが収まるかは、実車では未確認です。mgu-render は、アプリが読み込んだアトラスを全アプリ共通の領域に置きます。日本語の UI と日本語のタイトルだけなら 2 枚で 3,468 行で、上流の中国語版が常に読み込む中国語の 2 枚（3,472 行）と同じです。
- 同じセッションで日本語、中国語、韓国語のタイトルが出てくると、5 枚全部が読み込まれることがあります。その場合は 9,916 行で、上流（6,448 行）より 3,468 行多いです。ラテン文字のアトラス（1 系統で約 700〜1,400 行）も別に載ります。
- この行数が問題になるのは、古い mgu-render の車です。上流の変更履歴にある「2 列、各 1024 × 4096（8,192 行）」という上限は 0.6.23 より前の renderer のもので、収まらなければ余地がなかったアトラスの文字列は空白で描かれ、ほかの文字はそのまま表示されます。
- 新しい mgu-render では扱いが変わります。MGU Store の変更履歴（[mgu-store の `native/mgu-render/CHANGELOG.md`](https://github.com/robertnisipeanu/mgu-store/blob/main/native/mgu-render/CHANGELOG.md)）によると、0.6.23 以降はアプリが閉じるとそのアプリの字形が解放され、0.6.32 以降は画面に出ているアプリが、ほかのアプリの保持分に関係なく描くもの全部の領域を確保します。プロトコルの説明（[同じディレクトリの `PROTOCOL.md`](https://github.com/robertnisipeanu/mgu-store/blob/main/native/mgu-render/PROTOCOL.md)）では、字形アトラスの共有プールは 64 MiB です。MGU Store の mgu-render はこの文書を書いた時点で 0.8.4 ですが、このフォークのカタログが要求するのは 0.6.11 以上なので、古い renderer の車もあり得ます。利用者の車でどのバージョンが動いているかは、実車では未確認です。

### 上流版アプリとの共存

アプリ ID が違うので、上流版アプリ `jap_ridetube` と日本語版アプリ `jap_ridetube_ja` は両方インストールできる見込みですが、これは未確認です。両方入っているとき、サービス 0.5.16 は日本語版アプリの uid にソケットを開くので、上流版アプリは日本語版を削除するまで接続できません。

両方入っている車では、もう 1 つ知っておくべき動作があります。日本語版アプリのレジストリの項目が一時的に読めなくなることがあります（日本語版を再インストールしている間など）。その間はソケットが上流版アプリの uid のものに変わり、上流版アプリが接続できます。デーモンは 5 秒ごとに項目を見直していて、所有者が変わるたびに、つながっていたアプリを一度切断します。日本語版の項目が戻ればソケットは日本語版に戻り、日本語版アプリは 2 秒ごとに再接続するので、その後つながります。これはコードとテストで確認した動作で、車では未確認です。

### 未確認のこと

- 車での動作すべて（上のチェックリスト）。
- 非公開リポジトリのカタログから、車がアセットをダウンロードできるか。
- SDK を除いた公開用パッケージが、車でインストールできるか（[ビルドとリリース](#ビルドとリリース)参照）。

上流の既知の制限（yt-dlp がときどき壊れる、AV1 や HDR の動画は再生できない、など）はそのままです。一覧は[上流の README](README.en.md#known-limits)と[ガイド](docs/GUIDE.md#known-limits)にあります。

## ビルドとリリース

開発用パソコンで通した手順の概要です。注意点は[開発者向けメモ](docs/DEVELOPMENT.md#this-fork)の「This fork」の節にあります。車ではまだ確認していません。

```sh
python3.12 kit/tools/build.py jap_ridetube_ja
node kit/tools/test_runtime.js && node kit/tools/test_life.js && node kit/tools/test_parked.js && node kit/tools/test_qr.js && node kit/tools/test_ridetube.js
(cd native/ytdec && make test && make target)                      # Docker が必要
(cd native/jap-ridetube-d && MGU_STORE=<MGU Store のクローン> ./build.sh)
node <MGU Store のクローン>/deploy/hu artifact native/mgu-render-id7-touch --out native/mgu-render-id7-touch/dist   # Full-width touch のキット。release.py に必要
python3 tools/release.py                                            # dist/release/
python3 tools/publish.py --dry-run
```

- `build.py` には `oap-sdk/` が必要です。`release.py` は公開用パッケージから `node_modules/oap-sdk` を取り除くので、公開用パッケージを作るだけなら中身が空のスタブで足ります。本物の BMW の SDK は commit しないでください。車が純正の BMW アプリから SDK を生成する、という MGU Store の説明とコードからの推論です。車での初回インストールがその証明になります（未確認）。
- `build.py` に `--language en` を付けると英語の HMI リソースになり、パッケージのバージョンは `0.7.4-en.1` のように接尾辞が付きます。
- `publish.py` は、`catalog` というタグのリリースにアセットと `catalog.json` をアップロードします。`--dry-run` は計画を表示するだけです。実行には、リポジトリに書き込める `gh` のログインが要ります。公開する内容を変えたらバージョンを上げてください。同じバージョンで公開し直すときはアセットが置き換わるので、途中で止めたら最後までやり直します。

## ライセンスとクレジット

GPL-3.0-or-later、Copyright (c) 2026 JustAnotherPU（[LICENSE](LICENSE)）。このフォークも同じライセンスです。一部は他のライセンスのコードから来ています（アプリキット: MIT、`native/ytdec` の一部: GPL-3.0-or-later、yt-dlp: Unlicense（ビルド時に取得）、SponsorBlock のデータ: CC BY-NC-SA 4.0）。詳細は[THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES)にあります。フォントは Ubuntu Font Licence 1.0 と SIL Open Font License 1.1（Noto Sans SC、Noto Sans CJK KR、Noto Sans CJK JP）です。

コードのライセンスは GPL-3.0-or-later です。冒頭の「商用目的では使わないでください」という願いは、著者の要望であって、ライセンスとは別のものです。RideTube は Google LLC、YouTube、BMW と提携も承認も後援も受けていません。

### 貢献者

RideTube のコードを提供してくれた方々です（上流の一覧を日本語にしたものです）。

- @cars-done: レールに並ぶ再生リスト、キリル文字の表示、タッチでのシーク、クラスタとメディア画面への動画のタイトルと画像の表示、ステアリングの次へ・前へボタン、リピート
- @alexarghir98: ルーマニア語の ș ț、およびフォントに無いアクセント付きの文字を基の文字で描く処理
- @marilykinson-glitch: 履歴と高評価のフィード、関連動画、Shorts の扱い、切断からの復旧、コマンド列のテスト（フォークから）
- @JackieZ123430（小白151）: 簡体中文訳
- @Asksket: Close で動画を終えて一覧に戻る
- @istt1899: MGU Store のプロキシで使う HTTP と SOCKS5 のトンネル（フォークから）
- @7amoody1985: 再生に追従するウィンドウでの動画のストリーミング、現在位置から始まるシークと再開（#20）
- @jaimeen77-cmyk: 韓国語訳、ハングルのフォント、車の GPU での韓国語表示（#28）
- @robertnisipeanu: 車の 0〜100 の音量スケールに合わせた音量の表示（#27）
- @youuseph: ポーランド語訳（#31）

簡体中文版の案内は [README.zh-CN.md](README.zh-CN.md) にあります。翻訳は 小白151（抖音「小白科技杂物社」・BiliBili「小白151」・GitHub [JackieZ123430](https://github.com/JackieZ123430)）です。
