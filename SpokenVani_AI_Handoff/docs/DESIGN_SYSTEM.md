# SpokenVani Design System

## Brand positioning
Premium, welcoming, practical English communication academy. The visual language should feel confident and calm: modern global SaaS craft combined with the warmth of a learning community.

**Brand line:** Your voice. Your confidence. Your future.

## Color tokens
| Token | HEX | Use |
|---|---|---|
| Primary / Forest | `#123C36` | Main brand, primary buttons, dark panels |
| Primary hover | `#0C302B` | Hover/pressed states |
| Secondary / Mint | `#B9F3DC` | Brand highlight, voice activity |
| Mint light | `#E7FAF1` | Soft panels and success-adjacent surfaces |
| Accent / Blue | `#3778D6` | Links, information, selected states |
| Blue light | `#EAF1FF` | Informational cards |
| App background | `#F5F7F4` | Page canvas |
| Surface | `#FFFFFF` | Cards, menus, forms |
| Text | `#182B28` | Main text |
| Muted | `#73817B` | Secondary text |
| Border | `#E3EAE5` | Dividers and outlines |
| Success | `#16865B` | Paid, completed, success |
| Warning | `#D58B24` | Pending, attention |
| Error | `#D94B4B` | Failed, overdue, destructive |
| Info | `#3778D6` | Informational status |

Do not introduce purple or yellow as brand colors. Status colors may be used only for semantic meaning.

## Typography
- Headings: Manrope, weights 600–800.
- Body: Inter, weights 400–600.
- Numbers, compact labels and badges: DM Sans, weights 500–700.
- Load from Google Fonts or bundle locally for production.

## Type scale
| Role | Desktop | Mobile |
|---|---:|---:|
| Display / hero | 60–72px | 38–44px |
| H1 | 48px | 34px |
| H2 | 38px | 29px |
| H3 | 24px | 21px |
| Body | 16px | 15px |
| Small | 13px | 12px |
| Button | 14–15px | 14px |

Use comfortable line height: headings 1.05–1.2, body 1.55–1.75. Avoid long all-caps text.

## Spacing
Base unit 4px. Tokens: 4, 8, 12, 16, 24, 32, 48, 64, 80, 96. Typical content container max-width 1160–1200px. Mobile gutters 16px; desktop 24px.

## Radius
- Small: 8px
- Medium: 14px
- Large: 20px
- Extra large: 28px
- Pill: 999px

Use large radii selectively. ERP tables and dense controls should use smaller radii.

## Shadows
- Small: `0 2px 8px rgba(18,60,54,.05)`
- Medium: `0 8px 28px rgba(18,60,54,.08)`
- Large: `0 20px 60px rgba(18,60,54,.12)`
Prefer subtle borders over heavy shadows.

## Components
Buttons: primary forest fill, white text; secondary white with border; tertiary text button. Minimum touch target 44px. Clear hover, focus, pressed and disabled states.

Cards: white or tinted surfaces, 1px border, 16–22px radius. Hover lift maximum 2–5px and subtle shadow.

Inputs: visible labels, 10–12px radius, clear focus ring, inline validation, helper/error text. Never rely on placeholder as label.

Badges: compact semantic pills; use text plus color, not color alone.

Tables: compact but readable, sticky header when useful, row hover, clear empty/loading/error states, pagination and responsive overflow or card transformation on small screens.

## Signature motif: Vani Voice Wave
Use a restrained waveform of narrow rounded bars. Animate only during actual audio capture/playback or a clearly labelled decorative demo. Use in speaking practice, pronunciation, live class activity and audio lesson controls. Respect reduced-motion preferences.

## Motion
- 150–220ms transitions.
- Ease-out for hover and menus.
- Small button lift (2px).
- Progress animation only when genuine data loads.
- Avoid parallax, constant decorative movement and motion that delays task completion.

## Accessibility
Target WCAG 2.2 AA. Keyboard access, focus-visible states, semantic headings, form labels, reduced motion, alt text and contrast checks are required.
