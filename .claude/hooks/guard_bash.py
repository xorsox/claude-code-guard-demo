"""PreToolUse hook for Bash: refuse any command that matches a rule in blocked_commands."""
from guardlib import deny_tool, first_match, load_config, read_event


def main() -> None:
    event = read_event()
    if event.get("tool_name") != "Bash":
        return
    command = str((event.get("tool_input") or {}).get("command", ""))
    rule = first_match(load_config()["blocked_commands"], command)
    if rule:
        deny_tool(
            f"Blocked by guard: this command matches the rule {rule!r}. "
            "Ask the user first, or use a narrower command."
        )


if __name__ == "__main__":
    main()
