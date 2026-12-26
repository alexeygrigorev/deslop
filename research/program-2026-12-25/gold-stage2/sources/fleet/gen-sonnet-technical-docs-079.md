Model: claude-sonnet-5-6
Genre: technical-docs
Topic: connecting a sensor to a time-series database
Prompt: Write a technical documentation section about connecting a sensor to a time-series database

# Ingesting Sensor Readings

This section shows how to send temperature readings from an edge device to a time-series database.

## Architecture

```
sensor → edge script → HTTP API → time-series DB → dashboard
```

## Data model

Each reading contains:

| Field | Type | Description |
|-------|------|-------------|
| `device_id` | tag | Unique device identifier |
| `location` | tag | e.g. `greenhouse-2` |
| `temp_c` | float | Temperature in Celsius |
| `ts` | timestamp | UTC, set at measurement time |

Keep **tags low-cardinality**. Do not put timestamps or random IDs into tags.

## Sending data

```python
payload = {
    "device_id": "gh2-sensor-01",
    "location": "greenhouse-2",
    "temp_c": read_temperature(),
    "ts": datetime.now(timezone.utc).isoformat(),
}
requests.post(INGEST_URL, json=payload, timeout=5)
```

## Handling network loss

Edge connections drop. Buffer readings in a local SQLite file and flush them in batches when connectivity returns. Because `ts` is set at measurement time, late data lands in the correct place.

## Time synchronization

Enable NTP on every device. A drifting clock produces data that looks valid but is wrong.

## Retention

Store raw readings for 30 days and downsample to hourly averages for long-term storage. Configure both as database policies rather than cleanup scripts.
