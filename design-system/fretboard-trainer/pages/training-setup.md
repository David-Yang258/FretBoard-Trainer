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
- Keep keyboard focus visible and maintain the existing Vintage Sunset control style.

## Responsive Rule

- Vertical resizing changes only the visible scroll viewport, not form control height
  or spacing.
- Horizontal resizing may expand the card and explanatory copy, while controls retain
  stable readable widths.
