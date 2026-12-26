Model: qwen3.8-max
Genre: technical-docs
Topic: making matplotlib annotation text follow the y axis on a tide chart
Prompt: Write a technical documentation section about making matplotlib annotation text follow the y axis on a tide chart (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Aligning Annotation Text with the Y Axis on a Tide Chart

Tide charts often need a label describing the vertical dimension—such as "Water level (m above chart datum)" or a bracket marking the tidal range—that reads parallel to the y axis rather than horizontally across the plot. Two matplotlib approaches cover most cases.

**1. Axis label placement with `annotate` and `transAxes`.**
When the text should sit beside the axis independently of the data values, work in axes-fraction coordinates and rotate the text 90°:

```python
ax.annotate(
    "Tidal range (m)",
    xy=(0, 0.5),
    xycoords="axes fraction",
    xytext=(-45, 0),
    textcoords="offset points",
    rotation=90,
    rotation_mode="anchor",
    ha="center", va="center",
)
```

`rotation=90` turns the text counter-clockwise so it reads bottom-to-top, matching matplotlib's default y-label convention. The key detail is `rotation_mode="anchor"`: it applies the alignment (`ha`/`va`) *before* rotating, so the text pivots around its intended anchor point instead of drifting away from the axis. Without it, a 90° rotation shifts the text by roughly half its width.

**2. Data-anchored annotations.**
To label a specific feature—for example, the span between high and low water—anchor `xy` in data coordinates:

```python
mid_tide = (high_water + low_water) / 2
ax.annotate(
    "Spring range",
    xy=(annotation_date, mid_tide),
    xytext=(-30, 0), textcoords="offset points",
    rotation=90, rotation_mode="anchor",
    ha="center", va="center",
    arrowprops=dict(arrowstyle="-", color="0.4"),
)
```

The offset is specified in points, so the label keeps a fixed distance from the data point at any zoom level or figure size.

**Common pitfalls.**
- If the text overlaps the tick labels, increase the negative x-offset or call `fig.subplots_adjust(left=0.15)` to make room.
- For twin axes created with `twinx()` (e.g., depth in fathoms alongside meters), annotate the correct `Axes` object; each has its own `transAxes`.
- Use `rotation=-90` instead if you want top-to-bottom reading, which some charting standards prefer for right-side annotations.
