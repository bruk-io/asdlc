# How an installed copy gets changes

For step 3 of `intent/merged-changes-reach-installs/plan.md`: what the spec's design assumes and had not been tried (its C6).

**This record is not complete.** Trial 4 was run. Trials 1 to 3 have not been run, so they have no answer here. The plan gives the installs and updates to Bruk Habtu, or to someone he names.

| Trial | The design assumes | Answer |
|---|---|---|
| 1. Relative path, no version | The folder is named for the repository's commit, so a change outside the plugin's folder makes a new one | Not run |
| 2. `git-subdir`, no version | 12 characters of the commit and a hash of the subdirectory path | Not run |
| 3. A copy installed under a version, once the entry names none | It updates | Not run |
| 4. `uv pip install` from 12 hex digits of a commit | It installs | Yes, for two commits on `main` |

## Trial 4: installing from a 12-digit commit

Tried on 2026-12-24 with uv 0.12.15 and git 2.56.0, on macOS, from the public repository, with an empty uv cache at the start.

```sh
export UV_CACHE_DIR="$(mktemp -d)"
work="$(mktemp -d)"
uv venv --quiet --no-project --relocatable --managed-python --python 3.15 "$work/venv"
uv pip install --python "$work/venv/bin/python" \
    "git+https://github.com/bruk-io/asdlc@<12 hex digits>"
cat "$work"/venv/lib/python*/site-packages/asdlc*.dist-info/direct_url.json
```

| Commit given | Result |
|---|---|
| `18206b08e5b9`, the tip of `main` | Exit 0. `direct_url.json` names `18206b08e5b9b7e5b423d2a38f09b53383152fab` |
| `15a63aca6e37`, an older commit on `main` | Exit 0. `direct_url.json` names `15a63aca6e379d607d92bbb106c3d6d73c167a19` |
| `000000000000`, no such commit | Exit 1: ``failed to find branch, tag, or commit `000000000000` `` |

Not tried: a commit that no branch or tag reaches.

## Trials 1 to 3: how to run them

**These commands have never been run.** The `claude plugin` commands are from the [command reference](https://code.claude.com/docs/en/plugins/cli-reference.md). They run no model. They use a configuration folder of their own, so the installed plugins of whoever runs them are not touched, and a new private repository.

The repository holds four plugins: `rel` and `sub` name no version (trials 1 and 2), and `relv` and `subv` name one and then drop it (trial 3). `sub` and `subv` are `git-subdir` entries. Run it all in one shell, with `OWNER` set to a GitHub account.

```sh
repo="$OWNER/plugin-update-trial"
url="https://github.com/$repo.git"
export CLAUDE_CONFIG_DIR="$(mktemp -d)"
export CLAUDE_CODE_PLUGIN_CACHE_DIR="$CLAUDE_CONFIG_DIR/plugins"

gh repo create "$repo" --private
cd "$(mktemp -d)"
git init -q -b main
git remote add origin "$url"

for name in rel sub relv subv; do
    mkdir -p "$name/.claude-plugin"
    printf '{"name": "%s"}\n' "$name" >"$name/.claude-plugin/plugin.json"
done
for name in relv subv; do
    printf '{"name": "%s", "version": "1.0.0"}\n' "$name" >"$name/.claude-plugin/plugin.json"
done
mkdir .claude-plugin
cat >.claude-plugin/marketplace.json <<JSON
{
  "name": "trial",
  "owner": {"name": "trial"},
  "plugins": [
    {"name": "rel", "source": "./rel"},
    {"name": "sub", "source": {"source": "git-subdir", "url": "$url", "path": "sub"}},
    {"name": "relv", "source": "./relv"},
    {"name": "subv", "source": {"source": "git-subdir", "url": "$url", "path": "subv"}}
  ]
}
JSON
git add . && git commit -qm "Add the plugins"

# A later commit outside every plugin folder, so the two candidate commits differ.
echo one >outside.txt
git add . && git commit -qm "Change a file outside the plugins"
git push -q origin main

show() {
    echo "repository:   $(git rev-parse --short=12 HEAD)"
    for name in rel sub relv subv; do
        echo "$name folder's last commit: $(git log -1 --abbrev=12 --format=%h -- "$name")"
        ls "$CLAUDE_CODE_PLUGIN_CACHE_DIR/cache/trial/$name"
    done
}
update() {
    git add . && git commit -qm "$1" && git push -q origin main
    claude plugin marketplace update trial
    for name in rel sub relv subv; do
        claude plugin update "$name@trial"
    done
}

claude plugin marketplace add "$url"
for name in rel sub relv subv; do
    claude plugin install "$name@trial"
done
show                                  # A: as installed

echo two >outside.txt
update "Change only a file outside the plugins"
show                                  # B: trials 1 and 2

for name in relv subv; do
    printf '{"name": "%s"}\n' "$name" >"$name/.claude-plugin/plugin.json"
done
update "Name no version"
show                                  # C: trial 3
```

What to read:

- **Trial 1.** At A, the length of `rel`'s folder name, and whether it is the repository's commit or the folder's. At B, whether `rel` has a new folder. The old one stays for a while, so two are listed.
- **Trial 2.** The same for `sub`.
- **Trial 3.** At B, `relv` and `subv` should still list `1.0.0` alone. At C, whether each has a new folder.

The trial repository and the folder in `CLAUDE_CONFIG_DIR` can be removed afterwards.

When an answer is not the one the design assumes, the spec is changed on `spec/merged-changes-reach-installs` first, and this record is merged only once the spec on `main` agrees with it.
