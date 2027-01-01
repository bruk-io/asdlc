---
kind: task
step: 9
delivers: [R21, R22]
depends: [13-container]
size: 5
---
# Task: Let only the owner's GitHub account in

## What to build

The first of two pieces of step 9 of the plan: the sign-in. Task 15 deploys the app. Nothing is deployed before this is merged and its sign-in reviewed, as concern C6 of the spec says.

`packages/asdlc-mcp-app/src/asdlc_mcp_app/signin.py` (new) is an OAuth provider for the MCP SDK, `OAuthAuthorizationServerProvider` in `mcp.server.auth.provider`. It sends the person to GitHub, and lets in the one account the deployment names, compared by its numeric id and not by its name, which can change hands.

- What it has to remember between requests, which is clients, codes and tokens, goes through a small store that task 15 puts outside the container, whose disk is lost when it stops. Here it has an in-memory one for tests. Tokens are stored hashed, and codes work once.
- The sign-in to GitHub asks for no permission on any repository. Merges go on using the deployment's own token.
- The server may now listen on a public address, and only when an account is configured. Otherwise it refuses to start there.
- Redirects go only to addresses the client registered.

`signin.py` is the one module besides `command.py` that may open a connection, and the test in `tests/test_command.py` says so.

Tests: `tests/test_signin.py` (new), with a stand-in for GitHub.

It is a 5. It is what protects a token that can merge, and the flow crosses Claude, the app and GitHub. It was split from the deployment so that it can be reviewed by itself.

## Done when

- `just check-app` and `just check` pass, and their output is in the pull request.
- `tests/test_signin.py` covers no sign-in, another account, an account with the owner's old name and another id, an expired token, a code used twice, a redirect to an address that is not registered, and the owner's account.
- Every tool, and the view itself, gives nothing to a request that is not signed in as the owner.
- With no account configured, the server does not start on a public address.
- No token or code is in a log.
- The pull request has a security review of the sign-in.
