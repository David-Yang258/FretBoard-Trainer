# Training Setup Page

## Layout

- Keep the product header and 28 px `FRET NOTE` footer fixed.
- Place the complete configuration card in the shared vertical scroll surface.
- Preserve the form's natural requested height at the `980 x 680` minimum window.
- Keep Back and Start Training together at the end of the content flow; both must be
  fully visible after scrolling to the bottom.

## Interaction

- Support scrollbar, mouse wheel, Page Up/Down, Home and End through the shared
  scroll surface.
- Do not change field validation, training configuration keys, question generation,
  timing or profile persistence when adapting the layout.
- Keep keyboard focus visible and use the active global color theme consistently.

## Responsive Rule

- Vertical resizing changes only the visible scroll viewport, not form control height
  or spacing.
- Horizontal resizing may expand the card and explanatory copy, while controls retain
  stable readable widths.
- On theory setup pages, place explanatory copy beneath its control at minimum width;
  do not force the selector and a long note to compete in one row.
- Arpeggio setup exposes CAGED and sweep as an explicit mode control. Direction remains
  a separate selector so path construction and pitch direction are never conflated.
- Sweep string selection must form one contiguous run ending on string 1. Report an
  actionable validation error instead of silently ignoring selected strings.
- Chord-tone choice buttons reserve enough width for `role · note` labels in both
  Vintage Sunset and Maple Acoustic themes.
