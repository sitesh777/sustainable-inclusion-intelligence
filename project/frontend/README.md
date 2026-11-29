# SII frontend

Next.js 16 (App Router) + React 19 + TypeScript + Tailwind CSS v4, checked with Biome.

## Run it

```bash
npm ci
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                  # http://localhost:3000
```

The FastAPI service must allow the frontend origin in `CORS_ORIGINS`.

| Script          | What it does                                   |
| --------------- | ---------------------------------------------- |
| `npm run dev`   | Development server                             |
| `npm run build` | Production build                               |
| `npm start`     | Serve the production build                     |
| `npm run lint`  | `biome check .` (lint + format + import order) |

## Design system

### Style direction

Modern minimal enterprise: a near-black navigation rail, white/obsidian surfaces,
1px hairlines, generous whitespace, and a teal → cyan accent used sparingly for
emphasis. Motion is short, eased, and only ever animates `transform` and `opacity`.

### Where things live

```
src/
  app/                  routes only — each page is a thin wrapper around a view
  components/
    ui/                 design-system primitives (Button, Input, Card, Table …)
    layout/             shell, sidebar, topbar, page header, transitions
    charts/             ScatterPlot, ModelBars, ScoreRing
    feedback/           EmptyState, ErrorState, Notice
  features/<domain>/    one directory per screen: <domain>-view.tsx
  hooks/                useTheme, useDebounce, useMediaQuery
  lib/                  api contract, cn, format, motion, nav, providers
  styles/
    tokens.css          every design token (colour, type, radius, shadow, motion)
    base.css            base element styles, keyframes, small utilities
```

### Tokens

`src/styles/tokens.css` is the single source of truth. Two layers:

1. **Primitives** in `:root` (light) and `.dark` (dark): `--bg`, `--surface`,
   `--fg`, `--muted`, `--line`, `--brand`, `--success`, …
2. **Tailwind theme mapping** in `@theme`: `--color-bg: var(--bg)` and friends, so
   utilities such as `bg-surface`, `text-muted`, `border-line`, `bg-brand-soft`,
   `shadow-card`, `rounded-lg` resolve through the active theme automatically.

Because every utility resolves through a variable, **components never need
`dark:` variants** — flip the `.dark` class on `<html>` and the whole app follows.

Add a colour by declaring the variable in both themes and mapping it in `@theme`:

```css
:root {
  --danger-strong: #8f2a24;
}
.dark {
  --danger-strong: #ff8a80;
}
@theme {
  --color-danger-strong: var(--danger-strong);
}
```

Type scale is overridden in `@theme` (`--text-2xs` … `--text-4xl`) with paired
line heights. Use `text-2xs` for labels/eyebrows, `text-sm` for body copy,
`text-2xl`/`text-3xl` for page titles.

### Theming

`src/hooks/use-theme.tsx` owns the theme (`light` | `dark` | `system`) and writes
the `sii-theme` key to `localStorage`. `themeScript` runs before first paint via
`next/script` (`beforeInteractive`) in the root layout, so there is no flash. The
toggle in the top bar is a `Dropdown` with an animated glyph.

### Motion

`src/lib/motion.ts` holds the shared easing (`EASE`), durations and Framer
variants (`fadeUp`, `stagger`, `panelMotion`, `drawerMotion`). Rules:

- animate `transform`/`opacity` only;
- durations 140–380 ms, one easing curve;
- every animated component checks `useReducedMotion()` **and** `base.css` disables
  animations globally under `prefers-reduced-motion: reduce`.

Route changes animate through `RouteTransition`; long pages reveal sections with
`ScrollReveal`; lists stagger with `stagger()`.

### Components

Everything in `src/components/ui` is typed and prop-documented at the call site:

| Component                                                       | Notes                                                                                                                                       |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `Button` / `ButtonLink`                                         | `variant` (primary/secondary/outline/ghost/soft/danger), `size` (sm/md/lg/icon), `loading`, `icon`, `iconRight`. Minimum 44px tall at `md`. |
| `Input` / `Select` / `Textarea` / `Slider`                      | Built-in `label`, `hint`, `error`; wires `aria-describedby` and `aria-invalid` automatically.                                               |
| `Checkbox` / `Switch`                                           | Fully keyboard operable, visible focus ring.                                                                                                |
| `Card`, `CardHeader`, `CardBody`, `Eyebrow`, `Badge`, `Divider` | Surface + header pattern used by every screen.                                                                                              |
| `DataTable`                                                     | Generic `<T>`; sortable columns via `sortValue`, `hideBelow` for responsive column hiding, skeleton, empty slot, keyboard-activatable rows. |
| `Modal` / `Drawer`                                              | Portal, focus trap, scroll lock, Escape to close, spring animation.                                                                         |
| `Dropdown`                                                      | ARIA menu, arrow-key navigation, radio/checkbox items, click-outside.                                                                       |
| `Tooltip`, `Tabs`, `Segmented`, `Pagination`, `Avatar`          | Animated active indicators via `layoutId`.                                                                                                  |
| `Skeleton`, `Progress`, `AnimatedNumber`                        | Shimmer loaders, animated bars, count-up numbers.                                                                                           |

To add a component: create `src/components/ui/<name>.tsx`, accept
`React.ComponentPropsWithoutRef<"element">`, merge classes with `cn()`, use token
utilities only, and export it from the same file.

### Data and state

`src/lib/api.ts` is the unchanged API contract (typed responses, timeout, one
retry for idempotent GETs). Screens read through React Query (`src/lib/providers.tsx`),
which supplies caching, retry and `isLoading`/`error` states. Every screen renders
loading, empty, error and success states explicitly; no data fetching happens in
layouts.

### Accessibility

- Semantic landmarks: skip link, `<main id="main">`, `<nav aria-label>`, `<table>`
  with `<caption>` and `aria-sort`.
- All controls are reachable by keyboard with a visible 2px brand focus ring.
- Dialog, drawer and dropdown manage focus and restore it on close.
- Colour pairs are chosen to meet WCAG AA at their type sizes; `prefers-reduced-motion`
  is honoured globally.

### Responsive

Mobile-first from 320px. The sidebar is a fixed rail at `lg` and above and a
focus-trapped drawer below it; grids collapse `sm → md → lg`; `DataTable` hides
low-priority columns below `md`/`lg` instead of scrolling the page sideways.
