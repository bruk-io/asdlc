---
kind: task
step: 9
delivers: [R21, R22]
depends: [14-github-sign-in]
size: 5
---
# Task: Deploy the app to Cloudflare

## What to build

The second of two pieces of step 9 of the plan: the deployment. Task 13 built the image and task 14 the sign-in.

- `packages/asdlc-mcp-app/deploy/worker.ts` and `packages/asdlc-mcp-app/deploy/wrangler.jsonc` (new) put the container behind a Cloudflare Worker. The Worker passes requests on and decides nothing about who is let in.
- The store that task 14 left open gets its real form, outside the container, so that a sign-in lasts through a restart. Choose between what Cloudflare offers when the task starts, from its documentation at that time, and say why in the pull request.
- Every secret is kept as a secret of the deployment, and none in `wrangler.jsonc`.
- `packages/asdlc-mcp-app/README.md` says how to deploy, which permissions the token needs on the one repository, how to change the token, and how to take a deployment down.

The owner makes the GitHub OAuth app, the token and the Cloudflare account, which needs a paid Workers plan, and runs the first deployment. An agent deploys nothing without the owner's permission.

It is a 5. Most of it depends on a service outside the repository, and it is proved only by a real deployment. It is the smaller half of step 9, and the Worker, the store and the instructions are checked by the same deployment, so it is not split again.

## Done when

- `just check-app` and `just check` pass, and their output is in the pull request.
- The owner has opened the deployed app from Claude and read an item in it, and the pull request says so.
- A request to the deployed address with no sign-in is refused.
- After the container is stopped and started, the owner is still signed in.
- No secret is in the repository.
- Someone who follows the README from the start can deploy the app, and take it down.
