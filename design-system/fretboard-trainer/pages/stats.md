# Statistics Overrides

## Visuals

- Metric panels use colored rails instead of four bright boxes.
- Trend chart uses a sunset-gold line and dark wine area.
- Correct points are teal circles; corrected points are coral diamonds.
- Seven-day bars use three static sunset segments and one shadow layer.
- Heatmaps blend teal to coral while retaining labels and numeric details.
- At `980 x 680`, use compact filter/metric spacing and a 185 px trend row so both
  heatmaps remain fully visible.
- Mapped charts must use actual Canvas width and height; fallback dimensions are only
  valid before Tk allocates the widget.
- The complete filter, metric, trend and heatmap stack lives in one vertical scroll
  surface. Never shrink heatmap cells below their readable content height.
- Six targets use a three-column, two-row grid. Cell titles are compact Sans and
  details are small Mono; display-serif type is not allowed inside heatmap cells.

## Tooltip Contract

- Canvas-level `<Motion>` finds the nearest point within 12 px.
- Repeated motion over the same point performs no redraw.
- Moving to another point clears once and creates once.
- Tooltip items use `state="disabled"` so they cannot capture hover.
- Canvas `<Leave>` clears the tooltip.

## Accessibility

- Charts keep legends and shapes; color is secondary.
- The details table retains a visible selection state and focus border.
