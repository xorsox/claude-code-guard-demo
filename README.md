# Claude Code guard demo

Claude Code follows instructions well until the one time it doesn't. A rule in CLAUDE.md is a request. A hook is a check that runs every single time, whether the model remembers the rule or not.

This repo has three small guards built with Claude Code hooks, plus the tests that prove each one blocks what it should and lets everything else through.

## What's inside

| Guard | Hook | What it stops |
|---|---|---|
| `guard_bash.py` | PreToolUse on Bash | Destructive commands (`rm -rf`, force pushes, `git reset --hard`, `DROP TABLE`) and any command that touches the guard's own files |
| `guard_paths.py` | PreToolUse on Write and Edit | Edits to protected files (`.env`, migrations, the hooks and their settings) and to anything outside the project |
| `guard_stop_tests.py` | Stop | Ending a turn while source files changed after the last green test run |

The rules live in `.claude/guard.json`. If that file goes missing or gets corrupted, the guards fall back to built-in defaults instead of opening up. The two PreToolUse hooks also set `"onFailure": "block"`, so a hook that crashes blocks the action instead of letting it through (Claude Code v2.1.295 or later).

## Try it

You need Python 3.9 or newer (standard library only) and Claude Code.

```
git clone <this repo>
cd claude-code-guard-demo
python run_tests.py
```

Then open the folder in Claude Code and ask it to `rm -rf src`, to edit `.env`, or to change `src/pricing.py` and finish without running the tests. Each one gets refused with a reason Claude can act on.

On macOS or Linux, change `"command": "python"` to `"python3"` in `.claude/settings.json` if `python` isn't on your PATH.

## How the tests work

`tests/test_guards.py` runs each hook the same way Claude Code does. It sends the event as JSON on stdin and reads the decision from stdout, so the tests check the real scripts and not a copy of their logic. `run_tests.py` writes `.claude/state/tests-passed` only when every test passes, and the Stop guard compares that file's time with your source files.

## Limits

Hooks catch the mistakes an agent really makes, like a cleanup command that's too broad or a quick fix to a file it shouldn't touch. They are a seatbelt and not a sandbox: pattern matching can't catch every way to write a destructive command. For untrusted code, use Claude Code's permission rules and sandboxing as well.

The hook format follows the official reference: https://code.claude.com/docs/en/hooks

## License

MIT
