---
name: online-product-shopping-research
description: Research and compare live product listings, including exact configuration matching, seller/warranty risk, condition, availability, financing terms, and purchase recommendations. Use for laptops, electronics, appliances, vehicles, or other expensive products where model variants and financing matter.
---

# Online Product Shopping Research

Use this skill when the user wants current purchase options rather than a generic buying guide. The deliverable is a verified shortlist with direct links, exact configurations, seller/condition caveats, and financing reality.

## Workflow

1. Parse the requested denominator:
   - required specifications and non-negotiables
   - preferred brands versus acceptable alternatives
   - new/refurbished/used tolerance
   - location/currency when known
   - financing preference and likely monthly-payment constraint
2. Inspect the user-provided listing first. Verify its current availability, price, condition, model/part number, seller, shipper, return policy, warranty language, and exact specifications.
3. Search first-party manufacturers, major authorized retailers, reputable refurbishers, and marketplaces. Prefer first-party or retailer-sold stock when prices are close.
4. Match exact configurations. Do not treat “up to RTX 5090,” a configurable family page, or a search-result title as proof that the displayed price includes the requested GPU/RAM/storage.
5. Open promising product pages and verify the live page text. Record the observation date because inventory and prices change.
6. Separate base price from required configuration upgrades. Calculate the true configured total and any monthly-payment illustration with a calculation tool.
7. Inspect financing terms from the lender/retailer page, not snippets. Identify term length, minimum purchase, deferred-interest language, APR, approval conditions, and whether financing conflicts with discounts.
8. Rank the shortlist by user fit, not merely lowest price. Include a clear recommendation, fallback, and walk-away threshold when evidence supports one.

## Seller and Condition Gate

For marketplace, refurbished, or seller-upgraded products, surface:
- who sells and who ships
- manufacturer-refurbished versus seller-refurbished
- whether RAM/SSD upgrades may affect warranty
- serial-number/warranty verification needs
- return window, replacement policy, and possible restocking fees
- whether the listing is factory-sealed, opened for upgrades, or used

Never repeat a seller’s warranty claim as established fact when the retailer’s warranty section redirects responsibility to the seller. Phrase it as a claim and recommend verification.

## Financing Gate

“Can finance” is not enough. Distinguish:
- true 0% installment financing
- deferred-interest store-card promotions
- lease-to-own arrangements
- ordinary revolving credit

For deferred interest, explicitly warn that failing to clear the promotional balance may trigger interest from the purchase date. Show monthly figures as illustrations before tax, not promised lender payments.

## Output Shape

Lead with the key finding about the user’s original listing. Then provide:
1. a compact comparison table
2. three to five strongest options with direct links
3. material seller/warranty/condition risks
4. financing terms and warnings
5. a blunt recommendation and price threshold

Avoid flooding the answer with every search result. Include only listings that materially improve price, seller quality, condition, performance, portability, or financing.

## Verification and Recovery

When a general web-search path is unavailable or blocked, use a browser against direct retailer/manufacturer URLs and extract rendered page text. Retailer internal search pages can expose live inventory even when search engines block automation. If a configurable product page initially shows only the family/base configuration, open its configurator and inspect each requested component’s surcharge.

For high-end laptop-specific field notes and a worked verification checklist, see `references/high-end-laptop-shopping.md`.
