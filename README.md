# Google日本語入力の抑制単語

macOSのGoogle日本語入力で、指定したよみと単語の組を「抑制単語」として登録するAgent Skillです。登録済みの行を照合し、稼働中の変換エンジンが返す候補一覧から指定の字形が外れたか確認できます。

## 動作環境

- macOS上で動くCodexまたはSkills対応版のClaude Code
- 対象Macにインストール済みのGoogle日本語入力
- 変換エンジンを直接確認する場合は Python 3 と `clang`

変換候補の直接取得はApple Silicon、macOS 27.0、Google日本語入力 3.35.6350で確認しています。対象Mac上の変換サービスに接続できるローカルセッションで使います。

## インストール

```sh
git clone https://github.com/masavo/google-ime-suppression.git google-ime-suppression-src
cd google-ime-suppression-src
```

### Codex

```sh
skill_root="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skill_root"
test ! -e "$skill_root/google-ime-suppression" && cp -R google-ime-suppression "$skill_root/"
```

Codexで `$google-ime-suppression` を指定し、よみと抑制したい候補を伝えます。

### Claude Code

```sh
skill_root="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
mkdir -p "$skill_root"
test ! -e "$skill_root/google-ime-suppression" && cp -R google-ime-suppression "$skill_root/"
```

Claude Codeで `/google-ime-suppression` を実行し、よみと抑制したい候補を伝えます。 [Claude Codeのスキル公式ドキュメント](https://code.claude.com/docs/en/skills)

## 候補確認だけを実行する

対象の語を辞書に登録した後、リポジトリのルートから実行します。

```sh
python3 google-ime-suppression/scripts/check_candidates.py \
  --case ni に 二 に \
  --case shashinn しゃしん 寫眞 写真
```

各行に渡すのは、ローマ字キー列、期待するよみ、外したい候補、残したい候補の順です。スクリプトは変換候補を取得して照合し、辞書への登録や候補の確定を行わずに確認用セッションを閉じます。照合が不一致なら終了コードは `1`、取得エラーなら `2` です。

## ライセンス

[BSD 3-Clause](LICENSE)。変換サービスとの通信実装には、参照した [Mozcの実装](https://github.com/google/mozc/blob/master/src/ipc/mach_ipc.cc) の著作権表示とライセンスを掲載しています。
