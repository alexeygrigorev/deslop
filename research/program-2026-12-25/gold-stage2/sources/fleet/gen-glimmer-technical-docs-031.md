Model: muse-glimmer-1.5
Genre: technical-docs
Topic: registering optional ingredient substitutions in a digital recipe catalog
Prompt: Write a technical documentation section about registering optional ingredient substitutions in a digital recipe catalog (120-350 words)

### Registering Optional Ingredient Substitutions

Substitutions represent alternative ingredients that may be used in place of a base recipe ingredient without modifying the canonical recipe definition. Each substitution is stored as a separate, optional association and remains inactive until explicitly selected by a user or enabled by a recipe variant.

**Data Model**

A substitution record requires the following fields:

* `substitution_id`: Unique UUID (primary key)
* `recipe_id`: Foreign key referencing the parent recipe
* `original_ingredient_id`: Foreign key to the ingredient being replaced
* `substitute_ingredient_id`: Foreign key to the replacement ingredient
* `quantity_ratio`: Decimal multiplier relative to the original quantity (e.g., 1.0, 0.5)
* `unit`: Standardized unit for the substitute quantity, with automatic conversion applied at render time
* `is_optional`: Boolean, defaults to `true`; required substitutions must be defined as a separate variant
* `dietary_flags`: Array of tags such as `gluten_free`, `vegan`, or `dairy_free`
* `allergen_warning`: Optional string displayed when the substitute introduces new allergens
* `status`: `draft`, `review`, `active`, or `deprecated`

**Registration Endpoint**

Create a substitution via `POST /api/v1/recipes/{recipe_id}/substitutions` with a JSON payload containing the required fields above. The service validates that both ingredients exist, that `quantity_ratio` is greater than zero, and that the substitute does not duplicate an existing active substitution for the same ingredient pair.

Successful creation returns `201 Created` with the persisted record. Validation failures return `422 Unprocessable Entity` with field-level error details.

**Display Rules**

Active substitutions are presented in a collapsible "Optional Substitutions" section. The original ingredient remains the default. If `allergen_warning` is present, it must be rendered adjacent to the substitute name and not hidden behind additional interaction.