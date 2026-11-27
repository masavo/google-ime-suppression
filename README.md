# Google日本語入力の抑制単語

macOSのGoogle日本語入力で、指定したよみと単語の組を「抑制単語」として登録するAgent Skillです。登録済みの行を照合し、稼働中の変換エンジンが返す候補一覧から指定の字形が外れたか確認できます。

## 動作環境

- macOS上で動くCodexまたはSkills対応版のClaude Code
- 対象Macにインストール済みのGoogle日本語入力
- 変換エンジンを直接確認する場合は Python 3 と `clang`

変換候補の直接取得はApple Silicon、macOS 27.0、Google日本語入力 3.35.6350で確認しています。対象Mac上の変換サービスに接続できるローカルセッションで使います。

## インストール

次のうち、使っている環境に合う方法を1つ選びます。

### ターミナルから入れる（Codex / Claude Code）

Node.js 22.20以上が入っているMacでは、使うエージェントに合わせて次のいずれかを実行します。 [Skills CLI](https://github.com/vercel-labs/skills#install-a-skill)

```sh
# Codexだけ
npx skills add masavo/google-ime-suppression -g -a codex

# Claude Codeだけ
npx skills add masavo/google-ime-suppression -g -a claude-code

# 両方
npx skills add masavo/google-ime-suppression -g -a codex -a claude-code
```

`-g` を付けると全プロジェクトで使えます。特定のプロジェクトだけで使う場合は、そのディレクトリで `-g` を外して実行します。 [スキルの配布ページ](https://skills.sh/masavo/google-ime-suppression/google-ime-suppression)

### Codexのチャットから入れる

Codexの入力欄に次の1行を送ります。 [Codexのスキルの説明](https://learn.chatgpt.com/docs/build-skills#install-curated-skills-for-local-use)

```text
$skill-installer https://github.com/masavo/google-ime-suppression/tree/main/google-ime-suppression
```

### ZIPをダウンロードして手動で入れる

[GitHubからZIPをダウンロード](https://github.com/masavo/google-ime-suppression/archive/refs/heads/main.zip)して展開します。展開されたフォルダの中にある `google-ime-suppression` フォルダを、下表の保存先に丸ごとコピーします。対象フォルダには `SKILL.md` と `scripts/` の両方が入っています。

| エージェント | 個人用の保存先 | プロジェクト用の保存先 |
| --- | --- | --- |
| Codex | `~/.agents/skills/` | プロジェクトの `.agents/skills/` |
| Claude Code | `~/.claude/skills/` | プロジェクトの `.claude/skills/` |

保存先のフォルダがなければ作成します。Finderでは `⌘⇧G` で保存先のパスを入力できます。Claude Codeで `CLAUDE_CONFIG_DIR` を設定している場合、個人用の保存先はその設定先の `skills/` です。 [Codexの保存先](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) · [Claude Codeの保存先](https://code.claude.com/docs/en/skills#choose-where-skills-load)

### 呼び出す

- **Codex** は `$google-ime-suppression` を選び、よみと抑制したい候補を伝えます。
- **Claude Code** は `/google-ime-suppression` に続けて、よみと抑制したい候補を入力します。

## 候補確認だけを実行する

対象の語を辞書に登録した後、ZIPを展開したフォルダ、またはリポジトリのルートから実行します。

```sh
python3 google-ime-suppression/scripts/check_candidates.py \
  --case ni に 二 に \
  --case shashinn しゃしん 寫眞 写真
```

各行に渡すのは、ローマ字キー列、期待するよみ、外したい候補、残したい候補の順です。スクリプトは変換候補を取得して照合し、辞書への登録や候補の確定を行わずに確認用セッションを閉じます。照合が不一致なら終了コードは `1`、取得エラーなら `2` です。

## ライセンス

[BSD 3-Clause](LICENSE)。変換サービスとの通信実装には、参照した [Mozcの実装](https://github.com/google/mozc/blob/master/src/ipc/mach_ipc.cc) の著作権表示とライセンスを掲載しています。
