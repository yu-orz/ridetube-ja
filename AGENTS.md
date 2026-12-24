# RideTube 日本語版の引き継ぎ

`jap_ridetube_ja` 0.7.4 と再生サービス `jap-ridetube-d` 0.5.16 を保守する。車載ランタイムは Node.js 8。走行中の映像は既定でオフ（音声のみ）。MainApp のレジストリを信頼する条件、UID の範囲、制御ソケットの権限を緩めない。

- `apps/jap_ridetube_ja/`: アプリ本体。`kit/`: 共通処理、翻訳、ビルド、テスト。
- `native/jap-ridetube-d/`: 再生サービス。`native/ytdec/`: 映像デコーダー。`native/mgu-render-id7-touch/`: 任意の全幅タッチ用ツール。
- `tools/release.py`: カタログとアセットの準備。`tools/publish.py`: アセットを登録し、カタログを最後に差し替える。

## 引き継ぎ時点の状態（2026-12-25）

ローカルの `main`（`HEAD` は `1ba3d94`）に、この `AGENTS.md` が未コミットで残っていた。作業再開時は `git status --short --branch` と `git rev-parse --short HEAD` で確認する。この記録は push の承認を意味しない。

## 車に接続せず確認する

コマンドはリポジトリ直下で実行する。ビルドには破棄用の SDK スタブを使う。作り方と依存ツールは [開発メモ](docs/DEVELOPMENT.md) を参照。

```sh
(
  set -e
  python3.12 kit/tools/build.py jap_ridetube_ja
  for t in runtime life parked qr; do
    node "kit/tools/test_$t.js"
  done
  log=$(mktemp "${TMPDIR:-/tmp}/ridetube-test.XXXXXX")
  printf 'RideTube test log: %s\n' "$log"
  if timeout --kill-after=10s 300s node kit/tools/test_ridetube.js >"$log" 2>&1; then
    python3 kit/tools/bake_japanese.py --check
  else
    status=$?
    printf 'RideTube test did not pass (exit %s); see %s\n' "$status" "$log" >&2
    exit "$status"
  fi
)
```

`test_ridetube.js` は模擬サービスで描画も確認する。車載の構文互換性は Docker がある環境で `tools/check_node8.sh` を使う。テストにはローカルの模擬データを使い、実アカウントや外部配信の音楽をフィクスチャーにしない。スタブ入りのパッケージは実車に入れない。

2026-12-25 の開発機では完走したが、独立 QA では 120 秒以内に終わらず、結果は未判定。再確認には上記の GNU `timeout` を使い、上限時間、終了コード、ログを記録する。時間切れを合格に数えない。

訳文は `kit/runtime/locales/ja.json` で管理する。差し込みを維持し、更新時は `python3 kit/tools/bake_japanese.py`（Pillow）で字形アトラスを作り直す。続けて `--check` と `test_runtime.js` を実行する。

## 上流同期と配布は別作業

上流は `JustAnotherPU/ridetube` の `f84f2f4`。同期が承認されたら `upstream/main` と比較し、日本語の既定値、アプリ ID、サービスの接続先選択、配布ツールを維持する。

`yu-orz/ridetube-ja` は非公開のままにする。配布元は既存の `catalog` リリースのアセット。ブランチを実車でビルドする方式ではない。新規リリース、アセット差し替え、push、共有、公開化は引き継ぎ作業に含めない。配布準備後に計画だけを見る場合は `python3 tools/publish.py --dry-run`。トークン、本物の BMW SDK、非公開アセットの URL は記録しない。

実車ではストアからの取得・起動、日本語表示、停車中の再生、走行中の音声のみの動作、サービスの再接続が未確認。結果にはコミット、アプリとサービスの版、ヘッドユニットと依存ツールの版、観測結果を添える。ホストの結果と分け、ログや画像から認証情報と車両識別情報を除く。
