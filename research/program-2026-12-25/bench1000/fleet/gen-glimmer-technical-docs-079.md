Model: muse-glimmer-1.5
Genre: technical-docs
Topic: marking obsolete lessons in a self-paced classroom portal
Prompt: Write a technical documentation section about marking obsolete lessons in a self-paced classroom portal (120-350 words)

### Marking Obsolete Lessons

**Purpose**
This section describes the procedure for marking lessons as obsolete in the self-paced classroom portal. Obsolete lessons remain accessible to enrolled users for reference but are removed from new enrollment paths and search results.

**Prerequisites**
- Admin role with `course:manage` permission
- Lesson ID and associated course ID

**Procedure**
1. Navigate to **Content > Lessons** and select the target lesson.
2. In the Lesson Properties panel, change the Status from `Published` to `Obsolete`.
3. Add a deprecation notice and, optionally, a successor lesson ID.
4. Save and publish the change. The system sets `is_obsolete = true`, `obsolete_at = UTC timestamp`, and `obsolete_by = user_id`.

**API**
`PATCH /api/v1/courses/{course_id}/lessons/{lesson_id}`
```json
{
  "status": "obsolete",
  "deprecation_notice": "Replaced by Lesson 12.1.",
  "successor_lesson_id": "les_8942"
}
```
Returns `200 OK` on success and `403 Forbidden` if the user lacks permission. `404 Not Found` is returned for invalid IDs.

**Behavior**
- Obsolete lessons are hidden from course curricula, search, and recommendations for users without an active enrollment snapshot.
- Existing enrollments retain read-only access; progress tracking continues but completion does not unlock new prerequisite checks.
- Obsolete lessons cannot be edited to `Published` without a full content review.

**Notes**
Do not delete obsolete lessons. Deletion breaks historical transcripts and audit logs. Use the Archive workflow after the retention period defined in the Data Lifecycle Policy.