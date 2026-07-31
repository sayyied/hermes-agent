---
name: x-account-cleanup
description: "Export, classify, review, and unfollow noisy X/Twitter following lists using xurl when possible and logged-in browser UI fallback when API credits are unavailable."
version: 1.0.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [x, twitter, following, unfollow, social-graph, cleanup, xurl, browser-ui]
---

# X account cleanup

Use this skill when Travis wants to clean up accounts he follows on X/Twitter by category rather than by a prewritten handle list — e.g. removing NFT, crypto airdrop, dead project, degen, alpha-caller, or low-signal influencer accounts while preserving companies, exchanges, protocols, official accounts, news, tools, and explicit exceptions.

## Operating rule

Do not mass-unfollow from guessed labels. Export first, classify into reviewable tiers, get explicit approval for each tier or batch, then execute with verification and logs.

Unfollowing is a real external account action. Always preserve a review artifact and require clear approval before executing.

## Standard workflow

1. Verify X auth safely.
   - Use `xurl auth status` and `xurl whoami`.
   - Never read `~/.xurl`, browser cookies, OAuth tokens, or secrets.

2. Export the following list.
   - Use `xurl following -n 1000` for a quick check.
   - Prefer the raw endpoint for full exports and field control:
     `/2/users/<auth_user_id>/following?max_results=1000&user.fields=created_at,description,public_metrics,verified,verified_type,location,url,entities`
   - Follow `meta.next_token` until exhausted.
   - Save full JSON, JSONL, and CSV artifacts.

3. Classify in multiple passes.
   - A strict tier: obvious NFT, airdrop, degen, giveaway, memecoin, mint/whitelist, pump, 100x, KOL, alpha-caller noise.
   - B likely tier: individual crypto trader/influencer/analyst, `.eth`/`_eth` identity accounts, crypto founder/builder where not a company Travis wants.
   - C review tier: broad crypto/web3/defi terms with mixed signals.
   - D weak/protected tier: companies, exchanges, protocols, wallets, news, research, official/labs/tooling signals. Remove only after Travis explicitly approves or gives exceptions.

4. Ask for approval with counts and files.
   - Present tier counts and top examples.
   - If Travis names exceptions, protect exact handles and obvious spelling/case variants.

5. Execute in resumable batches.
   - Prefer `xurl unfollow @handle` while API credits work.
   - If X returns `402 credits depleted`, stop repeated API calls and switch to browser UI only if a logged-in browser is available and Travis wants that path.
   - Log each attempt as success, failed, already-not-following, uncertain, or error.

6. Verify.
   - API path: use command exit/status and, where needed, a later export diff.
   - Browser path: verify the profile button changes from `Following` to `Follow` or otherwise mark uncertain.
   - Never call a batch complete if the clicks were not verified.

## Browser UI fallback

Use when API credits are depleted but a browser session is logged into X.

Pattern:
1. Build a combined approved target CSV from all approved tiers, excluding protected handles and already-successful removals.
2. Navigate profile-by-profile to `https://x.com/<handle>` rather than trying to manipulate the infinite following list.
3. Detect whether the profile button is `Following` or `Follow`.
4. If `Following`, click it, confirm `Unfollow`, wait, then verify it becomes `Follow`.
5. Use small batches, pacing, and stop guards for repeated uncertain/error states.

Do not extract browser cookies/tokens. Use the logged-in UI only.

## Artifacts to produce

- full following export: JSON, JSONL, CSV
- tiered review CSVs
- approved remaining target CSV
- execution JSONL log
- progress/summary JSON
- failed/remaining CSV when interrupted

## Reference

See `references/following-cleanup.md` for detailed session-learned scoring signals, API credit failure behavior, and browser fallback notes.
