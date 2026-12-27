# ms-todo-exporter

[English](README.md) | [日本語](README.ja.md)

Microsoft To Do のリスト・タスク・メモ・ステップを Markdown ファイルに書き出す Python スクリプトです。

Microsoft To Do には Markdown や CSV へのエクスポート機能がなく、アプリ自体も 2027 年 6 月 30 日に終了予定とされています。手元にデータを退避しておくために作りました。

Microsoft とは無関係の非公式ツールです。

## 特徴

- **依存なし**: Python 標準ライブラリだけで動きます。`pip install` は不要です。
- **読み取り専用**: Microsoft Graph API に GET リクエストを送るだけで、To Do 側のデータは変更しません。
- **通信先は 1 つ**: アクセストークンは `graph.microsoft.com` 以外に送りません。
- **1 ファイル完結**: `ms_todo_exporter.py` だけなので、実行前に中身を確認できます。

## 必要なもの

- Python 3
- To Do で使っている Microsoft アカウント

macOS で動作確認しています。

## 使い方

### 1. アクセストークンを取得する

1. [Graph Explorer](https://developer.microsoft.com/graph/graph-explorer) を開き、To Do で使っている Microsoft アカウントでサインインします。
2. URL 欄に `https://graph.microsoft.com/v1.0/me/todo/lists` を入力して「Run query」を押します。
3. エラーになった場合は、「Modify permissions」タブで `Tasks.Read` の「Consent」を押して同意し、もう一度「Run query」を押します。
4. 自分のリストが表示されたら、「Access token」タブからトークンをコピーします。

### 2. 実行する

トークンをコピーした直後に、ターミナルで実行します。

```bash
MS_TODO_TOKEN="$(pbpaste)" python3 ms_todo_exporter.py
```

`pbpaste` は macOS のコマンドです。Linux では `xclip -o -selection clipboard` や `wl-paste` に置き換えてください。

成功すると、次のように表示されます。

```
todo_export/仕事.md  (12 件)
todo_export/買い物.md  (5 件)
完了: 2 リスト / 17 タスク → todo_export/
```

環境変数 `MS_TODO_TOKEN` がない場合は、トークンを対話入力するプロンプトが出ます。ただし macOS のターミナルは 1 行に約 1,000 文字までしか入力できず、トークンはそれより長いため、環境変数で渡す方法をおすすめします。

### オプション

| オプション | 効果 |
|---|---|
| `-o`, `--output` | 出力フォルダー (既定: `todo_export`) |
| `--skip-completed` | 完了済みタスクを除外する |
| `--json` | 取得した生データを `raw.json` としても保存する |
| `--lang en` / `--lang ja` | メッセージと出力の見出しの言語 (既定: ロケールが日本語なら `ja`、それ以外は `en`) |

```bash
MS_TODO_TOKEN="$(pbpaste)" python3 ms_todo_exporter.py --skip-completed -o ~/Documents/todo
```

## 出力形式

リストごとに 1 つの Markdown ファイルができます。未完了のタスクが先、完了済みが後に並びます。

```markdown
# 仕事

## ⬜ 買い物

- 期限: 2026-11-21
- 作成日: 2026-11-01
- 重要度: 高

**ステップ**

- [x] 店に行く

**メモ**

牛乳
卵

## ✅ 請求書を送る

- 完了日: 2026-11-10
```

見出し (「期限」「メモ」など) は `--lang en` で英語になります。タスクのタイトルやメモの本文は翻訳されず、そのまま出力されます。

タスクごとに、期限・リマインダー・完了日・作成日・重要度・繰り返しの有無・カテゴリ・ステップ・メモを書き出します。日時は実行したマシンのタイムゾーンに変換されます。

## 制限事項

- **添付ファイルは取得しません。** 添付があるタスクには「あり(本スクリプトでは未取得)」と表示されるだけです。
- **繰り返しの詳細は出力しません。** 「あり」とだけ表示されます。`--json` を付ければ `raw.json` に詳細が残ります。
- **トークンの有効期限は 1 時間程度です。** 期限が切れたら取り直してください。
- 同じ出力フォルダーで再実行すると、同名のファイルは上書きされます。

## うまくいかないとき

| 症状 | 対処 |
|---|---|
| Graph Explorer で中身が空の `UnknownError` が返る | `Tasks.Read` に同意できていない可能性があります。「Modify permissions」タブを確認してください。 |
| `HTTP 401` | トークンが期限切れか、コピーし損ねています。取り直してください。 |
| `HTTP 403` | `Tasks.Read` への同意が必要です。 |
| 「Consent」で管理者の承認を求められる | 職場・学校のアカウントで、管理者が同意を制限しています。 |

## 注意

- アクセストークンは、あなたの To Do データを読める鍵です。他人に共有したり、Issue に貼ったりしないでください。
- 出力された Markdown と `raw.json` には、あなたのタスクの内容がそのまま入っています。公開リポジトリにコミットしないよう注意してください (`.gitignore` で `todo_export/` と `raw.json` を除外しています)。

## ライセンス

[MIT License](LICENSE)
