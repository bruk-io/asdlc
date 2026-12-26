# How an installed copy gets changes

For step 3 of `intent/merged-changes-reach-installs/plan.md`: what the spec's design assumes and had not been tried (its C6).

| Trial | The design assumes | Answer | Agrees with the spec |
|---|---|---|---|
| 1. Relative path, no version | The folder is named for the repository's commit, so a change outside the plugin's folder makes a new one | 12 characters of the repository's commit. A change outside every plugin folder made a new folder | Yes |
| 2. `git-subdir`, no version | 12 characters of the commit and a hash of the subdirectory path | That, joined by `-`, with a hash of 8 characters. A change outside every plugin folder made a new folder | Yes |
| 3. A copy installed under a version, once no version is named | It updates | It updates, for both kinds of source | Yes |
| 4. `uv pip install` from 12 hex digits of a commit | It installs | It installs, for two commits on `main` | Yes |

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

## Trials 1 to 3: installing and updating plugins

Run on 2026-12-25 with Claude Code 2.1.358 on macOS, by an agent that Bruk Habtu delegated the task to. No model was run. The runs used a configuration folder of their own and a throwaway private repository, which was deleted afterwards.

The repository held four plugins: `rel` and `sub` named no version (trials 1 and 2), and `relv` and `subv` named `1.0.0` in `plugin.json` and then dropped it (trial 3). No marketplace entry named a version at any point, as in this repository. `sub` and `subv` were `git-subdir` entries.

### The commands

The `claude plugin` commands are described in the [command reference](https://code.claude.com/docs/en/plugins/cli-reference.md). Run it all in one shell, with `OWNER` set to a GitHub account.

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

### The answers

The cache folders for each plugin at the three points where the script calls `show`. The old folders were still there after each update, so B and C list what was added.

| Plugin | A: as installed | B: after a change outside every plugin folder | C: after `relv` and `subv` name no version |
|---|---|---|---|
| `rel` | `6e2c464364fe` | adds `fc04f4cf743e` | adds `f65521f04aa1` |
| `sub` | `6e2c464364fe-ddc6e2b2` | adds `fc04f4cf743e-ddc6e2b2` | adds `f65521f04aa1-ddc6e2b2` |
| `relv` | `1.0.0` | nothing added | adds `f65521f04aa1` |
| `subv` | `1.0.0` | nothing added | adds `f65521f04aa1-593faa4b` |

The repository's commit was `6e2c464364fe` at A, `fc04f4cf743e` at B and `f65521f04aa1` at C. At A, the last commit that changed each plugin's folder was `0ba51f4b1ef2`.

**Trial 1.** `rel`'s folder name is 12 characters long. It is the repository's commit (`6e2c464364fe`), not the last commit that changed the plugin's folder (`0ba51f4b1ef2`). At B, `claude plugin update` reported `rel` updated from `6e2c464364fe` to `fc04f4cf743e`, though only a file outside every plugin folder had changed.

**Trial 2.** `sub`'s folder name is 12 characters of the repository's commit, `-`, and 8 characters that stayed the same from commit to commit. They are the start of the SHA-256 of the subdirectory path, as these show:

```sh
printf 'sub' | shasum -a 256 | cut -c1-8     # ddc6e2b2
printf 'subv' | shasum -a 256 | cut -c1-8    # 593faa4b
```

At B, `sub` was updated from `6e2c464364fe-ddc6e2b2` to `fc04f4cf743e-ddc6e2b2`.

**Trial 3.** At B, `claude plugin update` said `relv` and `subv` were already at the latest version (`1.0.0`), although the repository had a new commit. At C, once their `plugin.json` named no version, it updated `relv` from `1.0.0` to `f65521f04aa1` and `subv` from `1.0.0` to `f65521f04aa1-593faa4b`. Both `1.0.0` folders were still there.
