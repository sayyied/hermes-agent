---
name: klaviyo-static-site
description: Use when adding or auditing Klaviyo newsletter/forms/tracking on a custom/static ecommerce website without a dedicated Klaviyo CLI.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [klaviyo, ecommerce, newsletter, marketing, forms, static-site]
    related_skills: [web-design-artifacts, shopify-static-cart]
---

# Klaviyo Static Site

## Overview

Klaviyo forms/lists/flows are account-managed and often server-side or dashboard-controlled. If the user says Klaviyo is handled server-side, do not claim you can manipulate the form from the static site alone. Without Klaviyo account access, API credentials, or the existing server endpoint, the agent can only preserve placeholders, document integration requirements, and style surrounding site sections — not create/manage the real form, list, flow, or backend submission.

Do not assume a local Klaviyo CLI exists. For most static ecommerce sites, account/dashboard access or server/API access is the gating requirement, not local frontend editing.

## When to Use

- A custom site has or needs Klaviyo newsletter/drop-alert integration.
- Klaviyo form behavior is handled server-side or inside the Klaviyo account/dashboard.
- User asks about Klaviyo account/API/workflow.
- Newsletter capture needs a surrounding site section designed, while real form management requires account access.
- Shopify cart is separate but Klaviyo should collect leads before products are live.

## Detection

```bash
command -v klaviyo || echo "No klaviyo CLI installed"
rg -n "klaviyo|company_id|klaviyo-form" .
npm view klaviyo-api version
```

If no CLI is installed, that is normal. Use embed/forms first. Use API packages/direct REST only for list/profile/event automation.

## Static-site integration pattern

1. Preserve the onsite script:
   ```html
   <script async src="https://static.klaviyo.com/onsite/js/klaviyo.js?company_id=PUBLIC_COMPANY_ID"></script>
   ```
2. Add or preserve the form embed/container from Klaviyo.
3. Style only the visible wrapper and known form class; do not break Klaviyo-generated internal fields.
4. Add copy tied to the product state: `Get drop alerts`, `Notify me`, `First run access`, `Pattern release updates`.
5. Verify visually in browser and confirm the script/form appears. If API submission is required, verify with a real test profile only when credentials and permission are available.

## Good VectorNinja-style copy patterns

- `Get the next pattern drop before it sells out.`
- `Drop alerts, build notes, and first-run access.`
- `No spam. Only pattern releases and maker notes.`

## API/automation options

- npm package: `klaviyo-api` may be used for server-side scripts.
- Direct REST via `curl` is acceptable for one-off admin workflows.
- Do not put private Klaviyo API keys in browser JavaScript.
- Do not print API keys/tokens in chat or docs.

## Pre-Shopify use

Before Shopify billing/products are active, Klaviyo is useful for:

- coming-soon product capture
- notify-me buttons
- launch/drop alert list
- early access CTA

Keep the CTA honest: do not imply checkout is live if products are not purchasable.

## Pitfalls

- There is usually no official general-purpose Klaviyo CLI to rely on.
- Do not expose private API keys client-side.
- Do not over-style Klaviyo internal generated markup until the form is rendered and inspected.
- Do not create fake sign-up success; verify form behavior or label it visual-only.
- Do not replace transactional checkout email needs with marketing signup.

## Verification Checklist

- [ ] Existing company ID/form class discovered and preserved or intentionally replaced.
- [ ] Newsletter/notify CTA copy matches product availability.
- [ ] Browser screenshot shows visible, styled capture area.
- [ ] No private Klaviyo credentials in repo/client JS.
- [ ] API automation, if used, runs from server/local script only.
