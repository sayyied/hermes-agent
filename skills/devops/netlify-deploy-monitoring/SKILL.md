---
name: netlify-deploy-monitoring
description: Monitor and verify Netlify deployments for Git-connected static/custom sites using Netlify CLI/API, including auth setup, site linking, deploy watching, commit matching, and production URL proof.
version: 1.0.0
author: Sayeeda
metadata:
  hermes:
    tags: [netlify, deployment, cli, static-site, github, monitoring, ecommerce]
    related_skills: [repo-closeout-verification, klaviyo-static-site, shopify-static-cart]
---

# Netlify Deploy Monitoring

## Overview

Use this skill when a site is deployed by Netlify, especially a static/custom frontend connected to a GitHub repo. The goal is to verify that the repo push actually produces the expected Netlify production deployment, rather than assuming deploy success from git push alone.

Prefer the connected-repo flow when Netlify is already wired to GitHub:

```bash
git push
npx --yes netlify-cli@latest watch --auth "$NETLIFY_AUTH_TOKEN"
```

Use manual `netlify deploy --prod` only when the user explicitly wants a manual deploy or the Git connection is not the intended path.

## Required credentials

Do not ask the user to paste tokens into chat. Use `.env.local`, a secure file, or a credential manager.

Minimum:

```env
NETLIFY_AUTH_TOKEN=...
NETLIFY_SITE_ID=...
NETLIFY_SITE_NAME=...
NETLIFY_PRODUCTION_BRANCH=main
NETLIFY_PRODUCTION_URL=https://example.com
```

Netlify Client ID is not required for CLI/API deploy monitoring with a personal access token.

## Security rules

- Never commit `NETLIFY_AUTH_TOKEN`.
- Never put Netlify tokens in frontend JavaScript.
- Ensure `.env`, `.env.*`, `.netlify`, and any private API docs are gitignored.
- Redact token values in final reports and proof docs.

## Setup / discovery

Use `npx` rather than requiring global CLI installation:

```bash
npx --yes netlify-cli@latest --help
```

Verify auth:

```bash
set -a; source .env.local; set +a
npx --yes netlify-cli@latest status --json --auth "$NETLIFY_AUTH_TOKEN"
```

If `NETLIFY_SITE_ID` is missing, resolve it by API/CLI site listing and match by name/custom domain/repo URL. Save only the site ID and non-secret metadata to `.env.local`.

Link local folder to the known site when needed:

```bash
npx --yes netlify-cli@latest link --id "$NETLIFY_SITE_ID" --auth "$NETLIFY_AUTH_TOKEN"
```

The `.netlify/` folder is local state and should stay ignored.

## Git-connected deploy workflow

Before pushing, verify the Netlify site's connected Git repo matches the repo you will push.

Check local remote:

```bash
git config --get remote.origin.url
```

Check Netlify site metadata with API/CLI. If Netlify reports a different repo URL than local `origin`, do **not** claim Git auto-deploy will happen. Fix the dashboard Git connection, repair the site repo with the Netlify API top-level `repo` object, or choose a manual deploy path.

### API repo repair

If the site is connected to the wrong GitHub repo and the existing GitHub App installation ID can access the intended repo, patch the site with a top-level `repo` object. Do not use `build_settings` for this repair; it can be ignored for repo changes.

```python
payload = {
  'repo': {
    'provider': 'github',
    'repo_path': 'sayyied/vectorninja',
    'repo_url': 'https://github.com/sayyied/vectorninja',
    'repo_branch': 'main',
    'dir': '',
    'base': '/',
    'cmd': None,
    'allowed_branches': ['main'],
    'installation_id': EXISTING_INSTALLATION_ID,
    'public_repo': False,
  }
}
```

After PATCH, immediately re-read the site and verify `build_settings.repo_path` / `repo_url` match the local origin.

After an approved production push:

```bash
git rev-parse HEAD
git rev-parse origin/main
git status --short --branch
npx --yes netlify-cli@latest watch --auth "$NETLIFY_AUTH_TOKEN"
```

Then query recent deploys and confirm the deploy commit matches the pushed commit when the API exposes `commit_ref` / `commit_url`.

## Manual deploy fallback

Use only with explicit approval if bypassing Git auto-deploy:

```bash
npx --yes netlify-cli@latest deploy --prod --dir . --auth "$NETLIFY_AUTH_TOKEN"
```

For framework/build projects, use the configured publish directory instead of `.`.

## Verification proof

Capture a proof artifact with:

- local commit SHA
- remote commit SHA
- Netlify site ID/name
- deploy ID
- deploy state
- deploy URL / production URL
- branch
- deploy commit ref / URL when available
- production HTTP status
- expected marker text found on the production URL

Do not include tokens.

## Common pitfall: wrong connected repo

A Netlify site can be authenticated and healthy while connected to the wrong GitHub repository. In that state, `git push` to the current repo will not auto-deploy even though `netlify status` works.

Always compare:

- local `git remote origin`
- Netlify build settings repo URL
- latest deploy `commit_url`

If they differ, stop and report the mismatch before relying on auto-deploy.

## Commands reference

- `npx --yes netlify-cli@latest status --json --auth "$NETLIFY_AUTH_TOKEN"`
- `npx --yes netlify-cli@latest link --id "$NETLIFY_SITE_ID" --auth "$NETLIFY_AUTH_TOKEN"`
- `npx --yes netlify-cli@latest watch --auth "$NETLIFY_AUTH_TOKEN"`
- `npx --yes netlify-cli@latest api --list --auth "$NETLIFY_AUTH_TOKEN"`
- `npx --yes netlify-cli@latest deploy --prod --auth "$NETLIFY_AUTH_TOKEN"`

## References

- `references/vectorninja-netlify-2026-06.md` — session detail: token import pattern, CLI/API verification, site ID resolution, and wrong-connected-repo detection.
