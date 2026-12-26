Model: muse-glimmer-1.5
Genre: technical-docs
Topic: designating public observation sessions in a telescope calendar
Prompt: Write a technical documentation section about designating public observation sessions in a telescope calendar (120-350 words)

### Designating Public Observation Sessions

This section defines the procedure and data model for marking calendar entries as public observation sessions. A session designated as `PUBLIC` is visible to unauthenticated users and does not require a verified observer account for view-only access.

**Creation and Classification**
To create a public session, set the `visibility` field to `PUBLIC` and the `session_type` field to `OBS_PUBLIC` during scheduling. Public sessions must include the following mandatory metadata: `target_name`, `target_type` (e.g., `GALAXY`, `PLANETARY_NEBULA`, `OPEN_CLUSTER`), `start_time_utc`, `duration_minutes`, and `public_description`. The `public_description` field is limited to 500 characters and must not contain internal instrument configuration details or precise pointing coordinates.

**Access Control**
Designating a session as public does not grant instrument control. The `control_privilege` remains `NONE` for public roles. Reservation limits, if applicable, are stored in `max_public_registrations`. If this value is `0`, the session is view-only.

**Lifecycle States**
Public sessions transition through the standard states: `DRAFT` -> `PUBLISHED` -> `IN_PROGRESS` -> `COMPLETED`. A session in `DRAFT` is not listed publicly. Only a `PUBLISHED` session appears in the public API endpoint `/api/v1/calendar/public`. Cancellation requires setting `status` to `CANCELLED` and populating `cancellation_reason`.

Administrators may downgrade a session from `PUBLIC` to `INTERNAL` at any time prior to `IN_PROGRESS`. Once completed, visibility is immutable for archival and audit purposes.