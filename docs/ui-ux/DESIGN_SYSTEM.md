# Staffora Design System (Stage UI.1)

## 1. Design Tokens

All visual tokens are defined centrally in `frontend/src/index.css` as CSS custom properties and mapped into Tailwind CSS utilities in `frontend/tailwind.config.ts`.

### Color Palette (Light-First Enterprise)

| Token | CSS Variable | Value | Usage |
| :--- | :--- | :--- | :--- |
| Primary | `--staffora-primary` | `67 56 202` (`#4338CA`) | Primary actions, active navigation, brand mark |
| Primary Hover | `--staffora-primary-hover` | `55 48 163` (`#3730A3`) | Interactive hover state |
| Brand Navy | `--staffora-navy` | `#0F2744` | Branded auth panel and high-contrast accents |
| Canvas | `--staffora-canvas` | `#F8FAFC` | Application background |
| Surface | `--staffora-surface` | `#FFFFFF` | Cards, header, sidebar, modals |
| Border | `--staffora-border` | `#E2E8F0` | 1px surface and divider borders |
| Foreground | `--staffora-foreground` | `#0F172A` | Primary text |
| Muted Foreground | `--staffora-muted-foreground` | `#475569` | Secondary labels and metadata |

### Semantic Status Tokens

| Status | Foreground (`--staffora-*`) | Surface (`--staffora-*-surface`) | Border (`--staffora-*-border`) |
| :--- | :--- | :--- | :--- |
| Success / Compliant | `#166534` | `#DCFCE7` | `#A7F3D0` |
| Warning | `#92400E` | `#FEF3C7` | `#FDE68A` |
| Critical / Danger | `#991B1B` | `#FEE2E2` | `#FECDD3` |
| Neutral | `#334155` | `#F1F5F9` | `#E2E8F0` |

Status indicators always pair semantic color tokens with explicit text labels (never color alone).

## 2. Typography

- **Font stack**: `--staffora-font-sans: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` (no external font CDN requests).
- **Page title**: `text-page-title` (`clamp(1.75rem, 2.5vw, 2rem)`, line-height `1.2`, weight `600`).
- **Numeric alignment**: `tabular-nums` on KPI values, dates, times, and currency figures.

## 3. Layout, Spacing, and Accessibility Defaults

- **Sidebar width**: `248px` expanded (`w-[248px]`), `64px` collapsed (`w-16`).
- **Header height**: `min-h-16` (`64px`).
- **Content container**: `max-w-[1440px]`, padding `p-4 sm:p-6 xl:p-8` (16px mobile, 24px tablet, 32px desktop).
- **Focus rings**: `2px solid var(--staffora-focus)` with `2px` offset via `:focus-visible`.
- **Touch & input baselines**: `min-height: 2.5rem` (`40px`) on text inputs/selects/textareas, `min-h-10` on buttons, `touch-action: manipulation`, and `overflow-wrap: anywhere` on `<main>`.
