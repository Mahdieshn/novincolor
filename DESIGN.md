---
version: alpha
name: Novincolor
colors:
  primary: "#680001"
  orange: "#ff9000"
  background: "#fbf7f1"
  foreground: "#24100e"
  card: "#ffffff"
  border: "#e8dccf"
typography:
  display:
    fontFamily: "Estedad Variable, Vazirmatn Variable, Tahoma, sans-serif"
  body:
    fontFamily: "Vazirmatn Variable, Tahoma, system-ui, sans-serif"
rounded:
  control: "12px"
  card: "16px"
omitted:
  - section: spacing
    reason: Layout uses the existing Tailwind spacing scale.
  - section: components
    reason: Component styling is maintained in Vue and the shared UI primitives.
---

## Overview

Novincolor is a Persian storefront for automotive paint and care. Take visual cues from a paint sample display and a well-organized shelf. Reserve expressive color for storefront headers, and put product photography, names, prices and availability first in the catalog.

## Colors

`frontend/app/assets/css/tailwind.css` owns runtime tokens. The palette above records the light theme. The shared dark theme uses amber for interactive emphasis and keeps the maroon brand surfaces. Amber uses dark text when it is a filled accent.

## Typography

Use Estedad for prominent Persian headings and Vazirmatn for navigation, filters and prices. Format quantities and toman prices with the storefront's shared formatters.

## Layout

The storefront uses a centered container with RTL reading order. Keep filters beside the grid at desktop widths and use a bottom sheet at narrower widths. Place sorting and the result count together above the grid, with removable selections immediately below.

## Elevation & Depth

Use surface color and borders to distinguish controls and cards. Shadows are most useful for overlays and interactive card feedback.

## Shapes

Use the shared radius scale for controls and cards. Reserve fully rounded shapes for compact controls such as removable filter chips.

## Components

Use the shared Reka-based select, sheet, checkbox and button. The price filter uses two Reka slider thumbs and applies the range on release or keyboard adjustment. The catalog and both home page carousels share the same product card. Show the full photo in an edge-to-edge white area so white and transparent image backgrounds share the same surface. Place the price directly on the card with an outlined quick-add button for available products. Fill the button and show the quantity when the product is in the cart.

## Do's and Don'ts

- Keep product names, stock and prices readable on both themes.
- Keep applied filters in the URL so the product selection can be revisited and shared.
- Avoid decorative labels in the product grid and keep motion brief and optional.
