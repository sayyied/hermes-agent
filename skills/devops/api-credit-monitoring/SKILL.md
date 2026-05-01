---
name: api-credit-monitoring
category: devops
description: Set up and maintain the 12-hour API credit/usage monitor for OpenRouter, xAI, Nous Portal, and X Developer usage, with dynamic model reporting.
---

# API Credit Monitoring Cron

Use when Travis asks to monitor API credits/usage for OpenRouter, xAI/Grok, Nous Portal, or X Developer, especially with Telegram delivery.

## Current deployment

Script:

```text
~/.hermes/scripts/api-credit-monitor.py
```

Cron job:

```text
job_id: 3e00af0bed13
name: api-credit-monitor
schedule: 0 */12 * * *
deliver: telegram:-1003896236703:4619
passthrough: true
```

It is designed as passthrough output, not LLM synthesis, so it costs no model call.

## What the monitor reports

### OpenRouter

Uses:

```text
GET https://openrouter.ai/api/v1/key
GET https://openrouter.ai/api/v1/credits
Authorization: Bearer $OPENROUTER_API_KEY
```

Important finding: `/api/v1/credits` worked with Travis's normal OpenRouter key even though docs describe a management key path. It returns:

```json
{"data":{"total_credits":72,"total_usage":67.08533677}}
```

The script reports:

- account remaining = total_credits - total_usage
- account total/used
- key daily/weekly/monthly usage
- alert if account remaining is below $5
- dynamic model usage from Honcho config, e.g. embeddings=`openai/text-embedding-3-small`, summary=`google/gemini-2.5-flash-lite`

### xAI / Grok

Uses:

```text
GET https://api.x.ai/v1/models
Authorization: Bearer $XAI_API_KEY
```

Verified available model IDs included:

```text
grok-4-1-fast-non-reasoning
grok-4-1-fast-reasoning
grok-4-fast-non-reasoning
grok-4-fast-reasoning
grok-code-fast-1
```

For billing, xAI requires the Management API, not the normal API key:

```text
XAI_MANAGEMENT_API_KEY
XAI_TEAM_ID
GET https://management-api.x.ai/v1/billing/teams/{team_id}/prepaid/balance
GET https://management-api.x.ai/v1/billing/teams/{team_id}/postpaid/invoice/preview
```

Until those are configured, report xAI API-key validity and active models, but mark billing as unavailable.

Important permission finding: the management key can validate and list API keys without billing access. If prepaid/postpaid calls return HTTP 403 with `BillingRead cannot be accessed`, Travis must enable Billing/BillingRead permission for that management key in console.x.ai. Once BillingRead is enabled, `/prepaid/balance` returns values like `{"total":{"val":"-2000"}}`; the monitor formats this as approximately $20.00 because xAI returns integer minor units and prepaid purchases appear negative.

Dynamic model reporting reads Honcho config, e.g.:

```text
deriver=grok-4-1-fast-non-reasoning
dream=grok-4-1-fast-non-reasoning
```

### Nous Portal

No public credit-balance endpoint was found in the Nous Portal API docs. The monitor uses:

```bash
hermes status
```

Report:

- Nous Portal logged-in state
- Portal URL
- access/key expiration
- managed tool availability

Do not claim dollar balance unless a real endpoint is discovered.

### X Developer

The X API usage endpoint is:

```text
/2/usage/tweets?usage.fields=cap_reset_day,project_cap,project_usage
```

It requires OAuth 2.0 Application-Only authentication. In Travis's setup:

```bash
xurl --auth oauth2 /2/usage/tweets...
```

returned unsupported authentication, and:

```bash
xurl --auth app /2/usage/tweets...
```

returned 401 Unauthorized. The monitor therefore reports the auth gap until app-only bearer auth is configured.

X Developer is not an LLM function, so do not report a model for it.

Final working setup supports direct bearer-token monitoring via any of:

```text
X_BEARER_TOKEN
TWITTER_BEARER_TOKEN
X_API_BEARER_TOKEN
```

With Travis's app-only bearer token configured as `X_BEARER_TOKEN`, the endpoint returned:

```json
{"data":{"cap_reset_day":16,"project_cap":"2000000","project_id":"2020420719272992768","project_usage":"607"}}
```

Prefer the env bearer-token path over `xurl --auth app` for deterministic cron monitoring.

## Honcho model/provider context

The monitor reads:

```text
~/honcho/config.toml
~/.hermes/config.yaml
```

For Honcho, relevant current settings after the Grok switch:

```toml
[deriver]
PROVIDER = "vllm"
MODEL = "grok-4-1-fast-non-reasoning"
BACKUP_PROVIDER = "vllm"
BACKUP_MODEL = "grok-4-1-fast-non-reasoning"

[llm]
EMBEDDING_PROVIDER = "openrouter"
# interpreted by monitor as openai/text-embedding-3-small
```

## Creating/updating the cron job

Preferred creation:

```python
cronjob(
    action="create",
    name="api-credit-monitor",
    schedule="0 */12 * * *",
    deliver="telegram:-1003896236703:4619",
    script="api-credit-monitor.py",
    passthrough=True,
    prompt="Run the API credit monitor script and deliver its output exactly. This job uses passthrough mode; no LLM analysis is needed.",
    enabled_toolsets=["terminal"],
)
```

If updating/removing, always list first and use the actual job id:

```python
cronjob(action="list")
cronjob(action="update", job_id="3e00af0bed13", schedule="0 */12 * * *")
```

## Verification

Run script directly:

```bash
~/.hermes/scripts/api-credit-monitor.py
```

Expected sections:

```text
OpenRouter
xAI
Nous Portal
X Developer
Alerts
```

Trigger cron:

```python
cronjob(action="run", job_id="3e00af0bed13")
```

List job state:

```python
cronjob(action="list")
```

## Common pitfalls

- OpenRouter `/api/v1/key` may show `limit_remaining: null` for unlimited key limits; use `/api/v1/credits` to calculate actual account remaining.
- xAI normal API key validates models but does not expose billing. Need `XAI_MANAGEMENT_API_KEY` and `XAI_TEAM_ID`.
- Nous Portal docs expose inference endpoints, not credit balance; `hermes status` is the reliable current signal.
- X Developer usage requires OAuth 2.0 Application-Only auth; OAuth2 user context is forbidden for `/2/usage/tweets`.
- Use passthrough for monitoring output to avoid spending API credits on the credit monitor itself.
