Model: muse-glimmer-1.5
Genre: technical-docs
Topic: setting column units for an app that displays daylight exposure estimates
Prompt: Write a technical documentation section about setting column units for an app that displays daylight exposure estimates (120-350 words)

### Setting Column Units for Daylight Exposure Estimates

This section describes how to configure display units for columns that present daylight exposure estimates in the application interface, reports, and exported datasets.

**Supported Units**

Daylight exposure columns support the following canonical units:

- `lux_hours` – Cumulative illuminance over time. Default unit for indoor and outdoor estimates.
- `mol_photons_m2` – Moles of photosynthetically active photons per square meter, used for plant-growth contexts.
- `uv_index_hours` – Weighted ultraviolet exposure, expressed as UV Index integrated over time.
- `equivalent_daylight_hours` – Normalized duration at 10,000 lux reference illuminance.

All values are stored internally in `lux_hours` to ensure consistent calculations, validation, and aggregation. Conversion occurs only at presentation time.

**Configuration**

Units are defined per column in the dashboard schema:

```json
{
  "column_id": "exposure_7d",
  "title": "7-Day Daylight Exposure",
  "field": "daylight_exposure",
  "unit": "lux_hours",
  "precision": 0
}
```

To change a unit globally, update `display_units.daylight_exposure` in `settings.json`. To override a single column, set the `unit` property in its schema definition. User-level preferences in `Profile > Display Units` take precedence over schema defaults.

**Formatting and Validation**

The rendering layer applies locale-aware number formatting based on `precision` and inserts the unit symbol from the unit registry. Unsupported unit values fall back to `lux_hours` and generate a warning in the application log. When exporting to CSV, the unit is written to the header row as `column_id (unit)` to prevent misinterpretation.