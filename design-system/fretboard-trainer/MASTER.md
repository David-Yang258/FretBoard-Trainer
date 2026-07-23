# Fretboard Trainer: Vintage Sunset + Maple Acoustic Design System

> Native Tkinter source of truth, synthesized from `ui-ux-pro-max` Vintage Analog,
> Skeuomorphism, music typography, chart and accessibility research.

## Direction

The product offers two views of the same well-kept guitar practice room. Vintage
Sunset uses rosewood, coral light and old gold. Maple Acoustic uses honey maple,
walnut, brass and oxidized teal. Both remain tactile, musical and work-focused.

Use analog references as functional details, not decoration pasted over content:

- a guitar-pick brand mark;
- a three-tone sunset horizon rule;
- rosewood grain, brass frets and equal-thickness strings on the fretboard;
- module rails inspired by pedal-board signal chains;
- chart markers and meters inspired by studio hardware.

Avoid neon cyberpunk, beige-only retro palettes, noisy VHS animation, texture behind
body copy, fake leather everywhere, and a wall of identical outlined rectangles.

## Palette

| Token | Hex | Purpose |
|---|---:|---|
| Background | `#1b1216` | Deep wine-black page ground |
| Header | `#28191d` | Raised studio-console surface |
| Panel | `#302126` | Primary work surface |
| Panel 2 | `#3b292e` | Controls and status strips |
| Hover | `#4a3138` | Stable color-only hover |
| Sunset coral | `#e76f51` | Primary identity and current focus |
| Sunset gold | `#f2b66d` | Start/confirm action and highlights |
| Oxidized teal | `#6fa7a0` | Information and cool counterpoint |
| Brass | `#d7a85d` | Hardware details and module accents |
| Cream text | `#f7e8cf` | Primary copy |
| Muted paper | `#cdbdad` | Secondary copy |
| Success | `#7eaa8e` | Pass/correct state |
| Error | `#e07162` | Retry/destructive state |
| Border | `#594047` | Low-contrast structure |
| Focus | `#f0c58d` | Keyboard focus |

Warm colors must be balanced by teal and cream. Do not let the UI collapse into a
brown/orange monochrome theme. Color is never the sole status indicator.

### Maple Acoustic Override

| Token | Hex | Purpose |
|---|---:|---|
| Background | `#1d1813` | Deep resin-black ground |
| Header | `#2b221a` | Walnut console surface |
| Panel | `#342a20` | Warm work surface |
| Maple | `#d2a15d` | Primary identity and focus |
| Honey | `#f0c77e` | Start/confirm action |
| Oxidized teal | `#5f9c92` | Cool counterpoint and information |
| Cream text | `#fff0d2` | Primary copy |
| Border | `#5f4a39` | Low-contrast wood structure |

## Typography

- Display and Chinese headings: Noto Serif SC, then STZhongsong, then Georgia.
- Chinese UI/body: Noto Sans SC, then Microsoft YaHei UI, then Segoe UI.
- Vintage English brand labels: Bookman Old Style, then Georgia, then Rockwell.
- Timing, progress and technical codes: Cascadia Mono, then Consolas.
- Reserve serif display type for titles, prompts and metric values. Body text remains sans.
- No viewport-scaled type and no negative letter spacing.

## Surface Language

- Prefer unframed page bands and subtle background changes.
- A necessary card uses one low-contrast border plus a 3-4 px colored rail or top rule.
- Do not use a different bright outline around every card.
- Controls may use a restrained raised/sunken relief to recall amp switches and pedals.
- Hover changes background or border color only. Never scale or move a widget.
- Use the three-tone horizon line once per major surface, not around every control.

## Guitar-Specific Visuals

- Fretboard strings remain strictly parallel and equal thickness in every theme.
- Live-training string spacing stays fixed when only the window height changes;
  extra vertical space becomes balanced breathing room around the fretboard.
- Rosewood grain is rendered as a few flat Canvas bands behind strings and frets.
- Brass frets, cream strings and sunset/teal markers provide the main instrument identity.
- The profile screen may show a low-cost Canvas sunset/fretboard motif.
- No decorative asset may obscure fret positions, hit regions or answer feedback.

## Charts

- Trend chart: sunset-gold line, subdued burgundy area, teal success circles and coral
  retry diamonds.
- Activity chart: three-segment coral-to-gold bars with one shadow rectangle.
- Heatmap: oxidized teal to sunset coral with text values retained.
- Tooltips use Canvas-level motion hit testing. Tooltip items are disabled for hit testing.
- Rebuild a tooltip only when the nearest point changes; never bind enter/leave to an item
  that is covered by the tooltip itself.
- Empty states keep chart titles, axes and date context.

## Motion And Performance

- Respect the Windows client-area animation setting.
- Color transitions are limited to six 24 ms steps.
- No continuous grain, scanline, glow, parallax or VHS animation.
- Decorative Canvas work is static and uses a small bounded number of primitives.
- At most one or two animated interactions may be active in a view.

## Accessibility

- Visible keyboard focus on every control.
- Dashboard cards support Enter and Space.
- Fretboard supports arrows plus Enter/Space.
- `READY`, `PASS`, `RETRY` and marker shapes supplement color.
- Text contrast must remain readable over every material surface.
- The Tab sequence follows the visual sequence.

## Supported Windows

- Minimum client area: `980 x 680`.
- Default: `1180 x 780`.
- Wide verification: `1440 x 900`.
- Windows high-DPI awareness is initialized before creating the Tk root.
- No text or action may be clipped at the minimum size.
- Once mapped, Canvas charts draw against their actual allocated size rather than a
  larger design-time floor.

## Scroll And Footer

- Data-dense reference/report pages and training setup keep the product header fixed
  and scroll one continuous content surface beneath it.
- The active scroll surface supports a visible scrollbar, wheel, Page Up/Down,
  Home and End.
- Every page ends with a fixed 28 px `FRET NOTE` strip outside the content flow.
- Footer copy is one calm sentence only. It rotates six original practice notes
  with fourteen source-reviewed guitar facts or musician anecdotes; it never carries a
  required command or status. Source metadata lives outside the footer.

## Delivery Checklist

- [ ] Existing training callbacks and profile schema are unchanged.
- [ ] All seven fretboard modes and three theory modes mount.
- [ ] Line-chart hover remains responsive across all 30 points.
- [ ] No panel wall: rails/rules replace unnecessary bright outlines.
- [ ] Vintage display type is used selectively; body copy remains readable.
- [ ] Both color themes rebuild every page from the same semantic color roles.
- [ ] Fretboard strings are parallel and equal thickness.
- [ ] Unit tests, GUI smoke and three-size screenshots pass.
