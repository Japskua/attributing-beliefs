"""Crash-safe checkpointing for long experiment runs.

Runs take hours: laptops travel, wifi drops, batteries die, oMLX can wedge on a
model. Before this, raw results were flushed only after each *model* finished and
evaluations only after the *entire* judging phase, so a crash at evaluation item
1200/1308 threw away the whole judge spend -- the expensive part of the run.

Design:

* Append-only JSONL. A crash mid-write costs at most the final line, which is
  detected and dropped on load. Rewriting a whole JSON file is not crash-safe:
  the truncation window loses everything.
* One line per completed unit of work, keyed by (model, scenario_id, run_id) for
  executions and additionally by phase for evaluations.
* Resume filters work against the key set already on disk, so re-running the same
  command continues instead of repeating.

The consolidated raw_results.json / evaluations.json are still written at the end
so downstream stages (--analyze-only, --merge-experiments) are unchanged.
"""

import json
from pathlib import Path
from typing import Any, Callable, Iterable, Optional


def checkpoint_key(model: str, scenario_id: str, run_id: Any) -> str:
    """Stable identity for one unit of work."""
    return f"{model}||{scenario_id}||{run_id}"


class JsonlCheckpoint:
    """Append-only record of completed work."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = None

    # --- reading -----------------------------------------------------------
    def load(self) -> list[dict]:
        """Return every intact record. A torn final line is dropped, not fatal."""
        if not self.path.exists():
            return []
        records = []
        truncated = 0
        with open(self.path) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except ValueError:
                    # Only the last line can legitimately be torn by a crash.
                    truncated += 1
        if truncated:
            print(
                f"  checkpoint: dropped {truncated} incomplete line(s) from "
                f"{self.path.name} (crash during write)"
            )
        return records

    def completed_keys(self) -> set[str]:
        return {r["_key"] for r in self.load() if "_key" in r}

    # --- writing -----------------------------------------------------------
    def append(self, key: str, payload: dict) -> None:
        if self._fh is None:
            self._fh = open(self.path, "a")
        record = dict(payload)
        record["_key"] = key
        self._fh.write(json.dumps(record, default=str) + "\n")
        self._fh.flush()  # survive a hard kill; the OS buffer would not

    def close(self) -> None:
        if self._fh is not None:
            self._fh.close()
            self._fh = None

    def __enter__(self) -> "JsonlCheckpoint":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def filter_pending(
    items: Iterable[Any],
    key_fn: Callable[[Any], str],
    done: set[str],
    label: str = "items",
) -> list[Any]:
    """Drop work that is already on disk, and say what was skipped.

    Silence here would be dangerous: a resume that quietly skipped the wrong
    items would produce a short dataset that looks complete.
    """
    items = list(items)
    pending = [i for i in items if key_fn(i) not in done]
    skipped = len(items) - len(pending)
    if skipped:
        print(f"  resume: skipping {skipped} completed {label}, {len(pending)} remaining")
    return pending


def consolidate(
    checkpoint: JsonlCheckpoint,
    out_path: Path,
    wrapper: Optional[Callable[[list[dict]], Any]] = None,
) -> int:
    """Write the checkpoint's records to their final JSON location."""
    records = [{k: v for k, v in r.items() if k != "_key"} for r in checkpoint.load()]
    payload = wrapper(records) if wrapper else records
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as fh:
        json.dump(payload, fh, indent=2, default=str)
    return len(records)
