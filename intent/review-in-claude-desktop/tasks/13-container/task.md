---
kind: task
step: 8
delivers: [R21]
depends: [11-acting-buttons]
size: 5
---
# Task: Run the app in a container

## What to build

Step 8 of the plan, whole.

- `packages/asdlc-mcp-app/src/asdlc_mcp_app/server.py` also runs over Streamable HTTP. It refuses to listen on any address but the local one, and task 14 is what lifts that.
- `packages/asdlc-mcp-app/deploy/Dockerfile` (new) holds `git`, `gh`, `asdlc` with the Python 3.15 it needs, and the app. When `mcp` does not import on the 3.15 it installs, the app gets a 3.14 of its own in the image.
- `packages/asdlc-mcp-app/deploy/start` (new) clones the repository the deployment names, with a token from the environment, sets who `git` and `gh` are, and starts the server. The token is in no image layer, no log and no URL that git keeps. Nothing is kept in the container that is not on GitHub.

CI builds the image and checks that it answers the same calls as the app over stdio. It uses a stand-in for GitHub, so it needs no token. `packages/asdlc-mcp-app/README.md` says how to run it on the owner's machine.

Because the server listens on the container's own local address, say in the README how the owner reaches it from the same machine, and open it to no other.

It is a 5. An image, two Pythons, a clone at start and a new transport come together, and the base image and GitHub are outside the repository. It is not split, because none of these can be checked without the others.

## Done when

- `just check-app` and `just check` pass, and their output is in the pull request.
- CI builds the image, and the calls that list, read, comment and refuse a moved branch give the same answers over HTTP as over stdio.
- The server refuses to start on an address that is not local.
- The token is not in the image, in the container's log or in the clone's `.git/config`.
- With a missing token or a repository that cannot be cloned, the container stops and says which.
