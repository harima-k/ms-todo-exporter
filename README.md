# ms-todo-exporter

[English](README.md) | [日本語](README.ja.md)

A Python script that exports your Microsoft To Do lists, tasks, notes and steps to Markdown files.

Microsoft To Do has no built-in export to Markdown or CSV, and Microsoft has announced that the app will be retired on June 30, 2027. This script lets you keep a local copy of your data.

This is an unofficial tool and is not affiliated with Microsoft.

## Features

- **No dependencies**: uses only the Python standard library. No `pip install` needed.
- **Read-only**: sends only GET requests to the Microsoft Graph API and never changes your To Do data.
- **One destination**: your access token is sent to `graph.microsoft.com` and nowhere else.
- **One file**: everything is in `ms_todo_exporter.py`, so you can read it before you run it.
- **English and Japanese**: messages and output labels are available in both languages.

## Requirements

- Python 3
- The Microsoft account you use with To Do

Tested on macOS.

## Usage

### 1. Get an access token

1. Open [Graph Explorer](https://developer.microsoft.com/graph/graph-explorer) and sign in with the Microsoft account you use with To Do.
2. Enter `https://graph.microsoft.com/v1.0/me/todo/lists` in the URL field and select "Run query".
3. If you get an error, open the "Modify permissions" tab, select "Consent" for `Tasks.Read`, and run the query again.
4. Once your lists appear, copy the token from the "Access token" tab.

### 2. Run the script

Right after copying the token, run this in a terminal:

```bash
MS_TODO_TOKEN="$(pbpaste)" python3 ms_todo_exporter.py
```

`pbpaste` is a macOS command. On Linux, replace it with `xclip -o -selection clipboard` or `wl-paste`.

On success you will see something like this:

```
todo_export/Work.md  (12 tasks)
todo_export/Shopping.md  (5 tasks)
Done: 2 lists / 17 tasks -> todo_export/
```

If the `MS_TODO_TOKEN` environment variable is not set, the script prompts you to paste the token. The macOS terminal accepts only about 1,000 characters per input line, and tokens are longer than that, so passing the token through the environment variable is recommended.

### Options

| Option | Effect |
|---|---|
| `-o`, `--output` | Output folder (default: `todo_export`) |
| `--skip-completed` | Exclude completed tasks |
| `--json` | Also save the raw API data as `raw.json` |
| `--lang en` / `--lang ja` | Language of messages and output labels (default: `ja` if your locale is Japanese, otherwise `en`) |

```bash
MS_TODO_TOKEN="$(pbpaste)" python3 ms_todo_exporter.py --skip-completed -o ~/Documents/todo
```

## Output format

The script writes one Markdown file per list. Open tasks come first, followed by completed ones.

```markdown
# Work

## ⬜ Shopping

- Due: 2026-11-21
- Created: 2026-11-01
- Importance: High

**Steps**

- [x] Go to the store

**Notes**

Milk
Eggs

## ✅ Send invoice

- Completed: 2026-11-10
```

For each task, the script writes the due date, reminder, completion date, creation date, importance, whether it recurs, categories, steps and notes. Dates and times are converted to the time zone of the machine you run it on.

The labels ("Due", "Notes" and so on) follow `--lang`. Task titles and note text are written as they are and are not translated.

## Limitations

- **Attachments are not downloaded.** Tasks with attachments are only marked "Yes (not downloaded by this script)".
- **Recurrence details are not written.** The Markdown only says "Yes". Use `--json` to keep the details in `raw.json`.
- **Tokens expire after about an hour.** Get a new one when that happens.
- Running the script again with the same output folder overwrites files of the same name.

## Troubleshooting

| Symptom | What to do |
|---|---|
| Graph Explorer returns `UnknownError` with an empty message | You may not have consented to `Tasks.Read`. Check the "Modify permissions" tab. |
| `HTTP 401` | The token has expired or was not copied correctly. Get a new one. |
| `HTTP 403` | You need to consent to `Tasks.Read`. |
| "Consent" asks for admin approval | You are using a work or school account whose administrator restricts consent. |

## Privacy

- The access token is a key that can read your To Do data. Do not share it or paste it into an issue.
- The exported Markdown files and `raw.json` contain your tasks as they are. Take care not to commit them to a public repository (`.gitignore` excludes `todo_export/` and `raw.json`).

## License

[MIT License](LICENSE)
