---
name: x-social-graph-cleanup
description: Clean up X/Twitter following/follower lists by exporting social graph data, classifying candidates, preserving exceptions, and executing approved unfollow/remove actions safely.
version: 1.0.0
author: Sayeeda
license: MIT
platforms: [linux]
prerequisites:
  commands: [xurl]
metadata:
  hermes:
    tags: [x, twitter, social-graph, unfollow, followers, cleanup, xurl]
---

# X Social Graph Cleanup

Use this skill when Travis wants to clean up X/Twitter followers or following, especially when he knows the type of account to remove but not the exact handles.

This skill complements the protected `xurl` skill. Load `xurl` first for auth, command syntax, and secret-safety rules; load this skill for the cleanup workflow.

## Safety rules

- Do not ask Travis to paste tokens, credentials, cookies, or `~/.xurl` contents.
- Verify auth with `xurl auth status` and a cheap read such as `xurl whoami`.
- Treat unfollow, follow, block, unblock, mute, unmute, post, delete, and DM operations as writes requiring explicit approval.
- If a target phrase is ambiguous, clarify exact protected handles before executing. Example: “DOGE” may refer to `@DOGE`, `@cb_doge`, or other DOGE-related accounts.
- Do not mass-unfollow from a classifier alone unless Travis explicitly approves the tier or target set.

## Following cleanup workflow

1. Identify whether Travis means:
   - accounts following him: follower removal or block/unblock flow
   - accounts he follows: unfollow flow

2. Export the full following list using raw paginated X API, not only the first shortcut page:
   - `xurl whoami` to get Travis's user ID
   - GET `/2/users/<me_id>/following?max_results=1000&user.fields=created_at,description,public_metrics,verified,verified_type,location,url,entities`
   - follow `meta.next_token` until exhausted

3. Save artifacts in a task folder, typically:
   - `following-export-<stamp>.json`
   - `following-export-<stamp>.jsonl`
   - `following-export-<stamp>.csv`
   - `unfollow-candidates-review-<stamp>.csv`
   - tier files such as `a_strict_unfollow`, `b_likely_unfollow`, `c_review`, `d_weak_or_protected`

4. Classify in tiers, not a single flat list:
   - A_STRICT_UNFOLLOW: obvious NFT/airdrop/degen/giveaway/memecoin/dead-project noise
   - B_LIKELY_UNFOLLOW: likely crypto influencer/trader/web3 individual/project noise
   - C_REVIEW_CRYPTOISH: crypto-ish but judgment needed
   - D_WEAK_CRYPTOISH_OR_PROTECTED: weak signals or protected by company/protocol/news/tool terms

5. Ask for approval by tier or CSV. If Travis reviews a tier and names exceptions, convert the exceptions into exact protected handles before execution.

6. Execute resumably:
   - log every attempt as JSONL with username, return code, stdout/stderr tail, and timestamp/index
   - stop on repeated systemic failures (402 credits depleted, 429 rate limits, 401/403 auth/scope problems)
   - write a remaining-targets CSV after a stop

7. Prefer ID-based unfollow when IDs are already exported:
   - `xurl -X DELETE /2/users/<me_id>/following/<target_user_id>`
   - This can avoid extra handle lookup calls compared with `xurl unfollow @handle`, but it still requires X API write access/credits.

## Classification guidance

Strong remove signals:
- NFT/NFTs, airdrop/airdrops, degen, memecoin, shitcoin
- alpha caller, KOL, whitelist/allowlist, mint, floor price
- giveaway/giveaways, 100x/1000x, pump, gem hunter, points farming
- `.eth`/`_eth` identities combined with NFT/degen/alpha language
- individual crypto trader/analyst/investor bios when Travis asked to remove influencers

Protect/lower-confidence signals:
- exchange, wallet, protocol, official, support, security, docs, status
- research, developer, news, Bloomberg, CoinDesk, Blockworks, The Block
- labs, foundation, network, company, inc, corp, capital, ventures, fund

Do not over-protect weak “company-like” terms when Travis explicitly reviews a tier and says it can go. At that point, preserve only the exceptions he names.

## Verification and reporting

Report with counts, not vague success language:
- attempted
- succeeded
- failed
- not attempted after stop
- protected exceptions
- saved artifact paths

If X returns `credits depleted`, say exactly that and preserve the remaining CSV. Do not keep retrying blindly.

## References

- `references/following-cleanup.md` — concrete notes from a real X following cleanup session: export shape, tier counts, protection handling, and credits-depleted resume pattern.
