Model: muse-glimmer-1.5
Genre: technical-docs
Topic: changing preferred unit displays in a swim interval logger
Prompt: Write a technical documentation section about changing preferred unit displays in a swim interval logger (120-350 words)

### Changing Preferred Unit Displays

This section describes how to change the preferred unit displays for distance, pace, and time in the swim interval logger. Unit preferences apply to all new intervals and affect how stored values are presented in workout summaries, interval lists, and export files. Changing a display unit does not alter the underlying recorded data, which is stored internally in metric units.

#### Procedure

1. From the main dashboard, select Settings > Units.
2. Under Distance, choose Meters or Yards. The default is Meters.
3. Under Pace, choose Minutes per 100 Meters, Minutes per 100 Yards, or Seconds per Meter.
4. Under Time, choose 24-Hour or 12-Hour format, where applicable.
5. Select Save. The logger refreshes active screens to reflect the new units immediately.

#### Behavior Notes

When Distance is set to Yards, pace calculations are converted using the factor 1 meter = 1.09361 yards. Intervals entered in one system will display converted values in the other. For example, a 400-meter interval entered as 400 m displays as 437.4 yd when Yards are selected.

If a custom interval template specifies units explicitly, that template retains its units until edited. To update a template, open it in Edit mode and change the Unit field before saving.

On synchronized devices, unit changes propagate within 30 seconds after connection. If devices disagree, the most recent change takes precedence.

#### Troubleshooting

If changes do not appear, verify that you selected Save and that no interval is currently being recorded. Cancel any active interval and restart the app. For persistent issues, clear the display cache under Settings > Storage.