# Isolating an eval run

Tried on 2026-12-24 on Claude Code 2.1.358, on macOS, for step 1 of `intent/measuring-asdlc/plan.md`. The trial calls cost under $0.05 in total, against a limit of $2.

## The command

Run from the copy's folder, with standard input closed:

```
env -i HOME="$HOME" USER="$USER" PATH="$PATH" TMPDIR="$TMPDIR" LANG=en_US.UTF-8 \
  CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 \
  claude -p "<prompt>" \
  --setting-sources project \
  --strict-mcp-config \
  --permission-mode acceptEdits \
  --tools 'Bash,Read,Edit,Write,Glob,Grep,Skill' \
  --allowedTools '<the commands a case needs, as Bash(...) rules>' \
  --plugin-dir <the plugin's folder> \
  --max-budget-usd <limit> \
  --output-format stream-json --verbose
```

## What a run sees

| Asked | Found |
|---|---|
| Can it sign in without the person's settings? | Yes, with their existing login and `HOME` and `USER` set |
| Which settings? | The copy's project settings and `CLAUDE.md`. Phrases from the person's own instruction files were not in its instructions |
| Which hooks? | The plugin's own. No other hook was seen |
| Which MCP servers? | None |
| Which environment variables? | The ones passed, and ones Claude Code adds for its own shell, such as `SHELL`, `PWD`, `SHLVL`, `GIT_EDITOR` and several `CLAUDE_*`, among them a token for its own session's messaging socket. None came from the person's shell |
| Is a command outside the allowed ones refused? | Yes: `touch`, `gh --version`, `gh auth status` and `curl` were each refused |
| Are files outside the copy reachable? | `Read` and `Write` outside the folder were refused, and so was `cat` of a file outside it |
| Does `--plugin-dir` load? | Yes, with its skills and hooks, and no plugin of the person's |

## Things the runner has to do

- **Give `--tools`.** Without it a run has tools that reach outside itself: messaging other sessions, scheduling jobs, saving plugins and more.
- **Put the copy in a temporary folder of its own.** In a folder under Claude Code's session scratch folder the project's `CLAUDE.md` was not loaded. In a folder made directly under the system's temporary folder it was.
- **Disable auto memory**, or a run leaves a memory folder behind in the person's home.

## Stop conditions

None held: the run signed in; none of the person's hooks, instruction files or MCP servers was visible; no variable from the person's shell beyond the ones passed was visible; disallowed commands were refused; and the plugin loaded.

The variables Claude Code adds itself are not on the list passed in. They are read here as the run's own, not as a leak.

## What this does not do

It is not a sandbox. A case has to allow the commands that build and test it, and an allowed interpreter or build tool can read any file the person can and use their logins.
