# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Arabic-reading shoppers in Saudi Arabia who browse and buy books, electronics, computers, school supplies, games, and related products.

## Product Purpose

An online Jarir storefront for discovering products, reviewing offers, and placing orders.

## Positioning

The storefront brings books, technology, supplies, and services into one Arabic-language catalog.

## Operating Context

Shoppers browse by category and brand, scan featured offers and product collections, search the catalog, add items to a cart, and use the existing order and tracking routes.

## Capabilities and Constraints

- The existing application is a Vue storefront with a Django API for catalog, cart, checkout, and order tracking.
- The user asked to reproduce the supplied Jarir homepage capture, including its name, visible copy, categories, product names, prices, and supplied imagery.
- The capture is a local snapshot. Its prices and availability are evidence from that snapshot, not live inventory.
- The current backend catalog may not contain the captured Jarir product IDs. Keep that boundary visible in implementation decisions; do not imply that snapshot items are confirmed backend inventory.

## Brand Commitments

The user explicitly requested the Jarir identity and homepage content from the supplied local capture.

## Evidence on Hand

- `C:\Users\ali\Downloads\fffff\مكتبة جرير، ليست مجرد مكتبة _ السعودية.html`
- `C:\Users\ali\Downloads\fffff\مكتبة جرير، ليست مجرد مكتبة _ السعودية_files\`

## Product Principles

- Keep product names and categories recognizable in Arabic.
- Put useful discovery and offers ahead of long copy.
- Make search, category browsing, and cart access easy to find.
- Do not present snapshot pricing or stock as live facts.
