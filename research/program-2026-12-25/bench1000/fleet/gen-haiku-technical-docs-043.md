Model: claude-haiku-5-5
Genre: technical-docs
Topic: recording wheelchair basketball scores on an offline scoreboard app
Prompt: Write a technical documentation section about recording wheelchair basketball scores on an offline scoreboard app (120-350 words)

## Recording Scores

This section describes how the offline scoreboard records points during a wheelchair basketball game. All scoring data is stored on the device, so the app works without a network connection.

### Scoring Events

Each score is saved as one event with three fields: the team, the point value, and the game clock time. Wheelchair basketball uses three point values:

- **1 point:** a successful free throw.
- **2 points:** a field goal from inside the three-point line.
- **3 points:** a field goal from beyond the three-point line.

To record a score, select the scoring team, then tap the point value. The app adds the points to the team total and writes the event to the local game log.

### Corrections

If an event was entered by mistake, tap **Undo** to remove the most recent event. The app recalculates both team totals from the remaining log entries, so totals are never edited directly. To correct an older event, open the game log, select the entry, and choose **Delete**.

### Storage and Export

Each event is saved to local storage immediately. If the app closes unexpectedly, the game resumes from the last saved event when it reopens. Completed games are marked as final. Data leaves the device only when the user runs an export after connecting the device.
