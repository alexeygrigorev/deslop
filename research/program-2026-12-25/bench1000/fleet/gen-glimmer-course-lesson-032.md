Model: muse-glimmer-1.5
Genre: course-lesson
Topic: classifying changes to a table's grain in a retail data model
Prompt: Write a short course lesson about classifying changes to a table's grain in a retail data model (120-350 words)

**Lesson: Classifying Grain Changes in a Retail Data Model**

**Learning goal:** Identify whether a proposed change refines, coarsens, or redefines a table's grain — and why grain changes break assumptions downstream.

**Definition**
Grain is the precise meaning of one row. For a retail fact table, state it as: *One row = ...* Examples: one row per order line, one row per completed POS transaction, one row per store-SKU-day inventory snapshot.

**Three types of change**

1. **Refinement (finer, 1-to-many)**
Splitting one row into many. Example: Move from *one row per order* to *one row per order line*. You add a finer key (order_id + line_no). Aggregates must now sum lines, not count rows.

2. **Coarsening (coarser, many-to-1)**
Rolling up many rows into one. Example: Move from *one row per POS transaction* to *one row per store-day*. The grain key becomes store_id + date. Detail is lost; you cannot drill back down.

3. **Redefinition (sideways)**
Same approximate volume, different meaning. Example: Change *one row per order* (attributed by order_date) to *one row per order* (attributed by ship_date). The key stays order_id, but the date basis changes, so daily sales reports shift revenue across days and break comparisons.

**Why it matters**
Grain drives the primary key, fact-to-dimension joins, and every sum/count. A refinement makes old totals over-count if you count rows; a coarsening makes drill-down impossible; a redefinition silently misaligns dates and entities.

**Rule of thumb**
Never change the grain in place. Create a new versioned table, document the new *One row = ...* statement, and retest all aggregates.

*Check:* Is a change from store-SKU-day inventory to store-SKU-hour inventory a refinement, coarsening, or redefinition?