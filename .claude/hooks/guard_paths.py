"""PreToolUse hook for file edits: refuse writes to protected paths and to anything outside the project."""
from pathlib import Path

from guardlib import deny_tool, load_config, project_dir, read_event

EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}


def project_relative(raw: str):
    """The path relative to the project root in lower case with / separators, or None when outside."""
    root = project_dir()
    path = Path(raw)
    if not path.is_absolute():
        path = root / path
    try:
        rel = path.resolve().relative_to(root)
    except ValueError:
        return None
    # Lower case so .ENV and .env count as the same file (Windows and macOS ignore case).
    return rel.as_posix().lower()


def main() -> None:
    event = read_event()
    if event.get("tool_name") not in EDIT_TOOLS:
        return
    tool_input = event.get("tool_input") or {}
    raw = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
    if not raw:
        return
    rel = project_relative(raw)
    if rel is None:
        deny_tool(f"Blocked by guard: {raw} is outside the project.")
    for protected in load_config()["protected_paths"]:
        rule = protected.rstrip("/").lower()
        if rel == rule or rel.startswith(rule + "/"):
            deny_tool(f"Blocked by guard: {rel} is protected ({protected}). Only a person edits it.")


if __name__ == "__main__":
    main()
