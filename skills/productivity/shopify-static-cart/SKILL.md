---
name: shopify-static-cart
description: Use when wiring a custom/static website to Shopify only for cart and checkout via Storefront API, Buy Button, or product links without converting the site into a Shopify theme.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [shopify, ecommerce, storefront-api, cart, checkout, static-site]
    related_skills: [web-design-artifacts, product-surface-completeness-gate]
---

# Shopify Static Cart

## Overview

Use this skill when the site remains custom/static and Shopify is used for customer-facing cart, checkout, or payment. Do not assume a Shopify Theme/Liquid repo unless files such as `shopify.theme.toml`, `shopify.app.toml`, `templates/*.liquid`, or theme sections exist.

This skill does **not** cover creating/managing Shopify products. For products, variants, SKUs, inventory, collections, and Admin API workflows, load `shopify-product-admin` as well. Static cart wiring depends on product handles/variant IDs that must come from Shopify admin/product setup.

## When to Use

- Custom site needs Shopify cart/checkout only.
- User has not paid billing yet and needs honest disabled/notify/preorder states.
- Existing static site has Storefront API cart JavaScript.
- Product handles, variant IDs, prices, or inventory states must be consumed by the frontend after Shopify product setup.

## Detection

```bash
command -v shopify || echo "Shopify CLI not installed"
find . -maxdepth 3 \( -name 'shopify.app.toml' -o -name 'shopify.theme.toml' -o -name '*.liquid' -o -name package.json \)
```

If no Liquid/theme/app files exist, treat the project as a custom site. Shopify CLI may not be needed. `@shopify/cli` is useful for apps/themes, not required for a plain static Storefront API checkout.

## Static-site checkout options

| Option | Best for | Notes |
|---|---|---|
| Shopify product links | Fastest launch | Button links to Shopify product/checkout pages. Minimal custom cart. |
| Buy Button / JS SDK | Simple embedded ecommerce | Good for static pages if official embed is enough. |
| Storefront API Cart | Custom cart UX | Requires Storefront access token, product handles, variant IDs, cart mutation handling. |
| Shopify Theme | Shopify-hosted storefront | Requires theme structure and usually Shopify CLI. |

## Storefront API wiring checklist

1. Confirm shop domain, API version, and Storefront token location. Treat token as public-ish but still avoid printing it in reports.
2. Confirm product handles and variant IDs after products are created.
3. Map product naming, SKU, price, format, availability, and inventory state.
4. Implement cart create / cart lines add / checkout URL flow.
5. Handle states: loading, unavailable, sold out, coming soon, preorder, checkout error, empty cart.
6. Verify in browser: add item, update quantity/variant, remove item, proceed to checkout.
7. Never report PASS until a real checkout URL is produced after billing/product setup.

## Pre-billing pattern

Before billing/products are active:

- Use honest CTAs: `Coming soon`, `Notify me`, `Preorder opens soon`.
- Do not fake checkout success.
- Keep product data as local config with obvious placeholders.
- Preserve the cart surface but mark it as `PRE-SHOPIFY MOCK STATE` in docs.

## Product data shape

```js
const PRODUCTS = [
  {
    handle: 'aj1-low-ts',
    title: 'AJ 1 Low TS Pattern',
    material: '1.3mm chipboard',
    price: 150,
    status: 'coming-soon', // available | preorder | coming-soon | sold-out
    shopifyVariantId: null,
    image: 'images/Rev-Low-Product2.png'
  }
]
```

## Pitfalls

- Do not install/use Shopify CLI just because Shopify exists; custom sites often only need Storefront API or Buy Button.
- Do not leave old product handles/classes such as `.reversal-low-link` after renaming products.
- Do not hard-code internal/mockup copy like “after billing is paid” into production pages.
- Do not call localStorage fallback a real cart. Label fallback as degraded/offline only.
- Do not expose private Admin API tokens client-side. Storefront tokens are the only client-side Shopify tokens normally used.

## Verification Checklist

- [ ] Project type classified: static/custom vs Shopify theme/app.
- [ ] Product handles/variants confirmed or explicitly marked pending.
- [ ] CTA states match billing/product readiness.
- [ ] No stale product naming/classes remain.
- [ ] Browser test covers add/update/remove/checkout or marks checkout blocked.
- [ ] Product Surface Coverage Matrix updated with proof artifacts.
