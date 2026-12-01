"""Stop hook: Claude may not end its turn while source files changed after the last green test run.

run_tests.py writes the marker file only when every test passes. If the tests cannot pass,
Claude Code's own cap on consecutive stop-hook continuations ends the loop.
"""
from guardlib import block_stop, load_config, project_dir, read_event


def newest_source_change(root, dirs, exts) -> float:
    newest = 0.0
    for name in dirs:
        base = root / name
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if path.is_file() and path.suffix.lower() in exts:
                newest = max(newest, path.stat().st_mtime)
    return newest


def main() -> None:
    event = read_event()
    config = load_config()
    root = project_dir()
    exts = {e.lower() for e in config["source_exts"]}
    newest = newest_source_change(root, config["source_dirs"], exts)
    if newest == 0.0:
        return
    marker = root / config["tests_marker"]
    passed_at = marker.stat().st_mtime if marker.is_file() else 0.0
    if passed_at >= newest:
        return
    again = " (second reminder)" if event.get("stop_hook_active") else ""
    block_stop(
        "Source files changed after the last green test run" + again + ". "
        "Run `python run_tests.py` and fix any failure before you finish."
    )


if __name__ == "__main__":
    main()
