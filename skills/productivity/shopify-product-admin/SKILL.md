---
name: shopify-product-admin
description: Use when managing Shopify products, variants, SKUs, inventory states, collections, or Admin API workflows for a custom site that uses Shopify for ecommerce backend/cart/checkout while keeping the frontend custom.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [shopify, products, variants, admin-api, ecommerce, inventory]
    related_skills: [shopify-static-cart, klaviyo-static-site]
---

# Shopify Product Admin

## Overview

Use this skill when the agent needs to manage Shopify products, variants, SKUs, inventory, collections, product media, or product handles. This is separate from site design and separate from frontend cart wiring.

For VectorNinja's architecture, the custom site remains custom, but Shopify is still the ecommerce backend for products/cart/checkout. That means product management requires Shopify account/admin access or Admin API credentials, even if the frontend is not a Shopify theme.

## When to Use

- User asks to create/update Shopify products.
- Need to set handles, prices, variants, inventory, or product media.
- Need to map custom-site product cards to Shopify product/variant IDs.
- Need product data exported into a static config.
- Need to verify that cart buttons can resolve to real Shopify checkout/product records.

## Access Requirements

One of these is required before real product management:

1. Shopify Admin dashboard/staff access for manual product setup.
2. Shopify Admin API token with product/write scopes.
3. Shopify CLI authenticated to the store only if the workflow requires apps/themes or supported admin operations.
4. A private/custom app credential authorized by the store owner.

Do not ask Travis to paste credentials into chat. Prefer environment variables, secure files, OAuth/login flow, or user-performed dashboard steps.

## Required scopes for API workflows

Typical Admin API scopes may include:

- `read_products`
- `write_products`
- `read_inventory`
- `write_inventory`
- `read_files` / `write_files` if uploading media through Shopify

Exact scopes depend on the chosen workflow.

## Product setup checklist

For each product:

- Public title
- Handle
- Description
- Product type/category
- Vendor/brand
- Tags
- Status: draft/active
- SEO title/description
- Media/images
- Variants
- SKU per variant
- Price per variant
- Inventory policy/tracking
- Shipping/physical-product settings
- Collection assignment

## VectorNinja product schema

Recommended product family:

- Title: `AJ 1 Low TS Pattern`
- Handle base: `aj1-low-ts`
- Product type: `Sneaker Pattern`
- Vendor: `VectorNinja`
- Tags: `pattern`, `sneaker-pattern`, `aj1`, `low`, `ts`, `solevectors`

Current VectorNinja product boundary: chipboard only.

Recommended initial product:

- `AJ 1 Low TS Pattern`
- Material: `1.3mm chipboard`
- Handle: `aj1-low-ts` or `aj1-low-ts-chipboard`

Do not create alternate-material variants/products. If additional chipboard sizes/options are needed, model those as variants only after fulfillment and pricing are confirmed.

## Product-to-site mapping

After Shopify products exist, export a site config like:

```js
export const products = [
  {
    key: 'aj1-low-ts',
    title: 'AJ 1 Low TS Pattern',
    handle: 'aj1-low-ts',
    material: '1.3mm chipboard',
    variantId: 'gid://shopify/ProductVariant/...',
    price: 150
  }
]
```

## Admin API verification pattern

Before writing:

- Confirm shop domain.
- Confirm auth works with a read-only product query.
- Confirm product does not already exist by handle/title.
- Prepare a dry-run product payload.
- Get Travis approval before creating/updating live products if the action has external/customer impact.

After writing:

- Read back product by ID/handle.
- Verify title, handle, status, variants, prices, SKUs, and media.
- Verify frontend config points to the returned product/variant IDs.

## Shopify CLI stance

Shopify CLI can be installed if needed, but CLI alone is not the same as product admin access. For product management, the gating item is authenticated store/admin access and permissions.

Do not install global CLI packages just to satisfy a design task. Install/use them when there is a concrete product/admin workflow.

## Pitfalls

- Do not confuse Storefront API access with Admin API write access.
- Storefront tokens can power cart/checkout, but cannot manage products.
- Do not expose Admin API tokens in browser JS or committed files.
- Do not create live public products with placeholder pricing/copy.
- Do not leave products active before legal/terms/non-affiliation copy is ready.
- Do not call checkout verified until a real Shopify product/variant/cart/checkout path works.

## Verification Checklist

- [ ] Shopify admin/API access method confirmed.
- [ ] Required scopes/permissions confirmed.
- [ ] Product schema and variant model chosen.
- [ ] Product payload reviewed before write.
- [ ] Read-back verification captured after write.
- [ ] Site config maps to real handles/variant IDs.
- [ ] Product Surface Coverage Matrix updated.
