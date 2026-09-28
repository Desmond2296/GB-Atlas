#!/usr/bin/env python3
"""Rebuild the screen's source files from a Claude Science session export.

The export (``b22443e5_2026-09-28T08-06-48.json``) stores the session as frames of
messages. Analysis code lives in ``tool_use`` blocks; the files the session wrote
live in ``edit_file`` blocks as a create-then-patch sequence. Artifact *bytes* are
NOT in the export -- only artifact metadata -- so the recoverable source of truth
for the pipeline is this edit history plus the recorded tool output.

This script replays the ``edit_file`` sequence per path to reconstruct each file's
final state, and writes two reference documents:

  docs/SESSION_TRANSCRIPT.txt  every code step paired with its recorded stdout
  docs/SESSION_CODE_ONLY.txt   the same steps, code only

Usage:
    ./env/gbm-sc/bin/python env/extract_session.py
    ./env/gbm-sc/bin/python env/extract_session.py --export path/to/export.json --check
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from collections import Counter, OrderedDict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXPORT = REPO_ROOT / "b22443e5_2026-09-28T08-06-48.json"

# Where each reconstructed file belongs in the repo.
ROUTING = {
    "sccount.py": "code",
    "spatial_score.py": "code",
    "build_browser.py": "code",
    "plan_rerank_v2.json": "docs",
    "scoring_rubric.md": "docs",
    "cd44_payload_ranking.md": "docs",
}

CODE_TOOLS = ("python", "repl", "bash")
DOC_TOOLS = ("edit_file", "read_file", "save_artifacts",
             "manage_packages", "manage_environments")


def load_export(path: Path) -> dict:
    if not path.exists():
        sys.exit(f"error: export not found: {path}")
    with path.open() as fh:
        return json.load(fh)


def iter_blocks(export: dict, *, root_only: bool = False):
    """Yield (frame, message, block) for every content block, in order."""
    for frame in export["frames"]:
        if root_only and frame.get("parent_frame_id") is not None:
            continue
        for message in frame["messages"]:
            content = message.get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if isinstance(block, dict):
                    yield frame, message, block


def reconstruct_files(export: dict) -> tuple[OrderedDict[str, str], Counter]:
    """Replay every edit_file op to recover each file's final contents.

    An empty ``old_string`` means create/overwrite; otherwise it is a single
    literal replacement, exactly as the editing tool applied it.
    """
    files: OrderedDict[str, str] = OrderedDict()
    stats: Counter = Counter()
    for _frame, _msg, block in iter_blocks(export):
        if block.get("type") != "tool_use" or block.get("name") != "edit_file":
            continue
        inp = block.get("input", {})
        path = inp.get("file_path")
        old = inp.get("old_string", "")
        new = inp.get("new_string", "")
        if not path:
            continue
        current = files.get(path, "")
        if old == "":
            files[path] = new
            stats[f"{path}:create"] += 1
        elif old in current:
            files[path] = current.replace(old, new, 1)
            stats[f"{path}:patch"] += 1
        else:
            # Recorded as a miss rather than guessed at -- a miss means the file
            # was also mutated outside edit_file (the session patched some files
            # with inline python), so the result would be incomplete.
            stats[f"{path}:MISS"] += 1
    return files, stats


def unwrap_result(content) -> str:
    """Tool results are JSON strings like {"stdout": ..., "stderr": ...}."""
    if isinstance(content, str):
        try:
            parsed = json.loads(content)
        except Exception:
            return content
        if isinstance(parsed, dict):
            parts = [str(parsed[k]) for k in ("stdout", "stderr", "output", "result", "error")
                     if parsed.get(k)]
            return "\n".join(parts)
        return str(parsed)
    return json.dumps(content, default=str)


def write_transcript(export: dict, out_dir: Path, *, max_output: int = 20_000) -> tuple[int, int]:
    """Write the paired code+output transcript and a code-only companion."""
    uses: dict[str, dict] = {}
    order: list[str] = []
    for _frame, message, block in iter_blocks(export, root_only=True):
        if block.get("type") == "tool_use":
            uses[block["id"]] = {
                "name": block["name"],
                "input": block.get("input", {}),
                "ts": message.get("_ts"),
                "result": None,
            }
            order.append(block["id"])
        elif block.get("type") == "tool_result":
            target = uses.get(block.get("tool_use_id"))
            if target is not None:
                target["result"] = unwrap_result(block.get("content"))

    full: list[str] = []
    code_only: list[str] = []
    step = 0
    for tool_id in order:
        use = uses[tool_id]
        if use["name"] not in CODE_TOOLS + DOC_TOOLS:
            continue
        step += 1
        ts = (dt.datetime.fromtimestamp(use["ts"] / 1000, dt.UTC).isoformat()
              if use["ts"] else "?")
        inp = use["input"]
        code = inp.get("code") or inp.get("command") or ""
        meta = {k: v for k, v in inp.items()
                if k not in ("code", "command", "human_description")}

        header = [
            "=" * 110,
            f"[{step:03d}] {use['name']}  @ {ts}",
            f"DESC: {inp.get('human_description', '')}",
        ]
        full.extend(header)
        if use["name"] in DOC_TOOLS:
            full.append("INPUT: " + json.dumps(meta, default=str, indent=1))
        if code:
            full.extend(["-" * 110, code])
            code_only.extend(header + ["-" * 110, code, ""])
        if use["result"]:
            full.extend(["--- OUTPUT " + "-" * 98, use["result"][:max_output]])
        full.append("")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SESSION_TRANSCRIPT.txt").write_text("\n".join(full))
    (out_dir / "SESSION_CODE_ONLY.txt").write_text("\n".join(code_only))
    return step, len(full)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export", type=Path, default=DEFAULT_EXPORT,
                    help="path to the session export JSON")
    ap.add_argument("--check", action="store_true",
                    help="report what would be written without touching files")
    args = ap.parse_args()

    export = load_export(args.export)
    print(f"export      : {args.export.name}")
    print(f"conversation: {export.get('conversation_name')}")
    print(f"exported_at : {export.get('exported_at')}")
    print(f"frames      : {len(export['frames'])}   artifacts: {len(export['artifacts'])}")

    files, stats = reconstruct_files(export)
    misses = {k: v for k, v in stats.items() if k.endswith(":MISS")}

    print("\nreconstructed files:")
    for path, text in files.items():
        dest_dir = ROUTING.get(os.path.basename(path))
        dest = (REPO_ROOT / dest_dir / os.path.basename(path)) if dest_dir else None
        mark = "" if dest else "   (unrouted, skipped)"
        print(f"  {len(text):7d} B  {path}{mark}")
        if dest and not args.check:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text)

    if misses:
        print("\nWARNING: edit replays that did not match "
              "(file was also patched outside edit_file, so it is incomplete):")
        for key, count in sorted(misses.items()):
            print(f"  {count} x {key}")

    if args.check:
        print("\n--check: no files written")
        return 0

    steps, lines = write_transcript(export, REPO_ROOT / "docs")
    print(f"\ndocs/SESSION_TRANSCRIPT.txt  {steps} steps, {lines} lines")
    print("docs/SESSION_CODE_ONLY.txt   code without recorded output")
    return 0


if __name__ == "__main__":
    sys.exit(main())
