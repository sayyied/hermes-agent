---
name: ecommerce-site-legal-content
description: Use when drafting, auditing, or tightening Terms, Privacy, FAQ, disclaimers, or legal-adjacent copy for a custom ecommerce site, especially a non-Shopify-theme storefront using Shopify/Klaviyo/analytics behind the scenes.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ecommerce, legal-copy, privacy, terms, disclaimers, shopify, klaviyo]
    related_skills: [shopify-static-cart, shopify-product-admin, klaviyo-static-site, product-surface-completeness-gate]
---

# Ecommerce Site Legal Content

## Overview

Use this skill when a custom ecommerce site needs practical legal-adjacent copy: Terms of Service, Privacy Policy, FAQ disclaimers, non-affiliation language, final-sale terms, marketing consent language, or consistency checks across product pages and legal pages.

This is not legal counsel. The goal is to remove obvious mismatch, stale SaaS boilerplate, missing ecommerce clauses, and product/checkout inconsistencies before launch or review by counsel.

## When to Use

- User asks to replace, tighten, audit, or align Privacy/Terms/FAQ copy.
- Product/site copy references third-party brands, compatibility, silhouettes, templates, physical goods, or IP-sensitive products.
- A custom site uses Shopify only for backend/cart/checkout while the frontend remains custom.
- Klaviyo/newsletter/drop-alert capture exists but is account/server-side controlled.
- Existing legal copy looks generic, SaaS-ish, copied from another context, or inconsistent with the actual product.

## Initial Audit

Before editing, inspect the current live/source files and any standalone legal pages. Look for:

- SaaS/platform residue: `enterprise customers`, `webinars`, `GitHub/GitLab`, account/profile/password language, call recordings, support forums.
- Wrong product model: digital product terms for physical goods, alternate materials not currently sold, outdated names.
- Missing ecommerce basics: order info, payment processor handling, shipping/fulfillment, final-sale policy, support contact.
- Missing provider language: Shopify, payment processors, shipping carriers, analytics, Klaviyo/email marketing, hosting.
- Missing IP/non-affiliation language when shorthand compatibility names or third-party marks are used.
- Inconsistency between root page legal sections and standalone `terms.html` / `privacy.html` pages.

## Privacy Policy Checklist

For a small custom ecommerce shop, cover only relevant categories:

- Effective date.
- What is collected:
  - order information
  - payment information handled by processors; no full credit card storage on-site
  - contact/support messages
  - marketing signup/drop-alert consent
  - website usage analytics/cookies
- How it is used:
  - fulfill orders
  - customer support
  - transactional messages
  - opted-in marketing
  - site/product improvement
  - fraud/security/legal/tax obligations
- Service providers:
  - Shopify/ecommerce backend
  - payment processors
  - shipping carriers
  - analytics tools
  - Klaviyo/email marketing
  - hosting/support tools
- Marketing communications and unsubscribe.
- Cookies and analytics.
- No sale of personal information, if accurate.
- No intentional collection of sensitive information; tell users not to send it through forms/support.
- Data retention.
- Third-party link notice for checkout/social/payment/shipping providers.
- User choices/rights and contact route.
- Children’s privacy.
- Security caveat.
- Updates to policy.

## Terms of Service Checklist

For physical pattern/product shops, include:

- Physical product scope and material/format boundaries.
- Final-sale policy with `except where required by law` if appropriate.
- License and permitted use.
- Restrictions on copying, scanning, digitizing, redistributing, reselling, sharing, or reproducing pattern/template products.
- Intellectual property ownership for product designs, copy, images, and brand materials.
- Compatibility-reference / non-affiliation disclaimer when product names reference third-party brands or silhouettes.
- Customer responsibility for third-party IP and laws applying to their custom work, resale, or branding.
- Shipping/processing estimates are not guarantees.
- Third-party checkout/store provider notice.
- Updates clause.
- Governing law with non-waivable consumer rights preserved.

## Non-Affiliation Language

Use clear language when product names are shorthand compatibility references:

```text
Product names may use shorthand compatibility references to help makers understand the intended silhouette or pattern fit. Vector Ninja is not affiliated with Nike, Jordan Brand, Travis Scott, or any original brand owner. All trademarks belong to their respective owners.
```

Adjust brand names to the actual product family. Do not imply sponsorship, authorization, partnership, or official replacement parts.

## Workflow

1. Read the active page section and any standalone legal page.
2. Build a concise replacement section that matches the actual product, material, checkout path, providers, and marketing workflow.
3. Apply the same substantive copy to both embedded and standalone pages.
4. Update repo source-of-truth docs or coverage matrix if they exist.
5. Verify:
   - stale terms removed by grep/search
   - required tightened terms present
   - heading numbers are sequential
   - contact email/link is correct
   - no out-of-scope material/product variants remain

## Verification Commands

Examples:

```bash
grep -RIn "enterprise customers\|webinars\|GitHub, GitLab\|Account Information\|password" index.html mockups/privacy.html

grep -RIn "not affiliated\|do not sell personal information\|except where required by law\|scan, digitize" index.html mockups/privacy.html mockups/terms.html
```

Use an HTML parser or simple heading extraction to check legal section numbering after inserting/removing clauses.

## Common Pitfalls

1. **Over-broad SaaS boilerplate.** A physical ecommerce shop usually should not mention enterprise customers, webinars, GitHub/GitLab sign-in, profile avatars, or account passwords unless those features really exist.

2. **Frontend-only Klaviyo assumptions.** If Klaviyo is handled server-side/account-side, do not claim the static site can manipulate the real form/list/flow. Legal copy can mention email marketing providers, but operational changes require account/API/server access.

3. **Cart-only Shopify framing.** Even on a custom frontend, Shopify may manage products, checkout, payment, and order data. Legal copy should reflect Shopify/payment/shipping providers if used.

4. **Material drift.** Do not include alternate materials, variants, or support bundles in Terms/Product copy unless they are actually in scope.

5. **Non-affiliation hidden only in Terms.** Put it where buyers can see it: Terms, FAQ, footer, or product detail copy as appropriate.

6. **Overclaiming legal certainty.** Present the copy as tightened operational/legal-adjacent draft, not attorney-reviewed legal advice.

## Verification Checklist

- [ ] Embedded and standalone legal pages are consistent.
- [ ] SaaS/platform residue removed unless actually applicable.
- [ ] Product/material scope matches current business reality.
- [ ] Shopify/Klaviyo/payment/shipping/analytics providers are represented accurately.
- [ ] Non-affiliation language exists where product names are compatibility references.
- [ ] Heading numbering is sequential.
- [ ] Contact email is correct.
- [ ] Final report states that it is not legal counsel if appropriate.
