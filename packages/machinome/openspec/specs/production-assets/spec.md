# production-assets Specification

## Purpose

Bind independent, nested production choices and attributed instructions to an
existing model, with lazy traceable BOM, stock, mass and findings plus portable
draft export. Unassigned components and unknown evidence remain explicit.
## Requirements
### Requirement: Independent typed bound productions

The bundled system SHALL expose Production from `machinome.production.profile`, Item from `.item`, typed processes from `.process` and values from their defining modules, with no root reexports or mandatory heavy dependency. Production SHALL bind a compatible supplied model without mutation or registration. Attribute names SHALL be arbitrary. Declaration errors SHALL fail at definition and wrong model types at binding. A file the supplied model names that does not exist SHALL be refused at binding with ProductionExportError naming the node and the path, never as a changed input. Production SHALL expose lazy bom, stock, steps, mass, findings and export directly, without evaluate or a second public plan.

#### Scenario: Two profiles share a model
- **WHEN** two productions bind the same parameterized model under different material/instruction choices
- **THEN** each has independent outputs while the model parameters, source, structure and simulation remain unaffected, and construction performs no geometry work

#### Scenario: A model names a file that does not exist
- **WHEN** a production binds a model one of whose repeated children names, among its files, a path that does not exist
- **THEN** construction raises ProductionExportError naming the production, the child's class and name and the path, and no ModelInputChangedError or ProductionInputChangedError is raised

### Requirement: Public results are independently inspectable

The system SHALL return immutable typed records and tuples with the public members defined in the change design. BomLine SHALL expose status, quantity, occurrence_paths, declaration_paths, source_paths, finding_codes and its valid typed process/requirement/material/offer identities. Unassigned candidates SHALL each appear as quantity-one lines with process/geometry_id None, retained occurrence/source paths and unassigned status, without invented geometric/class grouping. Unsupported recipes SHALL yield invalid lines with no valid process/geometry identity and explicit requested_process/finding codes; absent targets SHALL yield quantity-zero diagnostic lines. A caller reading only bom SHALL see incomplete coverage. StockLine SHALL distinguish finished_count from optional purchased_quantity. ResolvedStep SHALL expose scope_path, subject_paths, instruction_text/path/digest. Bound Items SHALL expose target_paths, process, mass_basis and declaration_path. Finding.occurrences SHALL contain stable root-relative model paths with `.` for the root and `/` separators, and Finding.declarations SHALL identify owning production declaration paths. Independent project tests SHALL NOT require private dictionaries or node mutation to inspect these facts.

#### Scenario: Project validates a bought quantity through public records
- **WHEN** an independent Curta test selects the root BomLine with its DIN 934 M4x0.7 requirement
- **THEN** it can assert quantity seven and its seven occurrence_paths using only documented public members, with no private inventory access

#### Scenario: Partial tuple cannot resemble a complete BOM
- **WHEN** a profile covers one candidate, leaves another unassigned and declares Printed for an unsupported flexible candidate
- **THEN** bom contains the valid assigned line plus separate visible unassigned and invalid lines with stable occurrence/source paths, no invented geometry identity or valid process for either gap, and the invalid line retains the rejected recipe and finding code

### Requirement: Actual nested delegation and traceable quantity

Nested declarations SHALL bind actual compatible child instances, including repeated parameterized children, and SHALL retain hierarchy. Explicit references, repeats and tuples of references SHALL select actual active occurrences; no manual copied count SHALL replace model-derived quantity. A repeated or tuple child binding SHALL be a tuple at every count, zero and one included, and SHALL name each member in declaration paths by its index in the selection (`kids-0`), so a declaration path keeps its shape when the count changes; a single reference that is not a repetition SHALL bind one production named without an index. A child subtotal or Step SHALL add no extra BOM item.

#### Scenario: Differently sized repeated children
- **WHEN** one profile delegates differently parameterized child occurrences to the same child production definition
- **THEN** each receives its actual bound values and each contributing item appears once in the consolidated root BOM with its occurrence path

#### Scenario: A count moves from one to two
- **WHEN** a profile delegates a repeated child, or a tuple of child references, whose selection has one member, and the same profile binds a model whose selection has two
- **THEN** the binding is a tuple in both, its first member's item declaration path is `kids-0/<item>` in both, the BOM, steps and draft manifest carry the same path, and a single non-repeated reference is still named `kid/<item>`

### Requirement: Honest exclusive ownership

Each physical candidate SHALL have at most one ownership declaration. Sourcing a whole assembly SHALL cover its descendants as one obtained item. Delegation SHALL reserve its subtree. Overlaps SHALL produce deterministic findings naming all competitors and SHALL refuse ambiguous outputs with ProductionConflictError, while findings remains inspectable. A binding's bom, stock, steps, mass and export SHALL be refused for an overlap finding that names an occurrence within that binding's scope, and SHALL NOT be refused for an overlap whose occurrences all lie outside it; the root's scope holds every occurrence. Missing coverage and absent targets SHALL remain explicit nonfatal findings in partial outputs. Flexible candidates SHALL remain represented even when absent from the rigid inventory.

#### Scenario: Parent reaches inside a delegated subtree
- **WHEN** a parent Item selects an occurrence reserved to a child production
- **THEN** findings names both owners and ambiguous BOM/export are refused irrespective of declaration order

#### Scenario: Purchase replaces internal delegation
- **WHEN** a controlled profile selects a whole assembly with Sourced instead of delegating its internals
- **THEN** its purchased quantity counts each selected assembly once with no simultaneous internal part count

#### Scenario: An overlap under one child leaves its sibling readable
- **WHEN** two declarations of one child production claim the same occurrences, or a parent Item reaches inside one child's subtree, and a sibling child's subtree holds none of the claimed occurrences
- **THEN** the sibling's bom, stock, steps, mass and export read normally, the overlapping child's and the root's reports are refused with ProductionConflictError naming the overlap, and every binding's findings stays readable

### Requirement: Complete process identity governs grouping

Manufactured lines SHALL consolidate only when canonical built content, material/stock/process, mass declaration and applicable finishing instructions agree. Sourced lines SHALL group by explicit Standard/Product and Offer, independent of visual mesh. All lines SHALL retain contributing occurrences. Manufactured bom access SHALL request required geometry; sourced-only bom, structure findings and steps SHALL avoid unnecessary geometry. BOM grouping SHALL NOT change according to earlier property reads.

#### Scenario: One mesh two materials
- **WHEN** two items share geometry but specify different materials or finishing instructions
- **THEN** they remain separate lines

#### Scenario: One product two meshes
- **WHEN** two sourced occurrences use different visual meshes but the same explicit product and offer
- **THEN** they consolidate while retaining both occurrence paths

### Requirement: Explicit stock and acquisition evidence

Printed SHALL allow unspecified material and retain that uncertainty. Cut SHALL require compatible sheet stock and the model's declared nominal-DXF capability with matching thickness, without changing the model or requiring an already-built file; lazy export SHALL ensure the required artifact through its established lifecycle. Stock SHALL distinguish finished-part count from unknown purchased-sheet quantity. Standard/Product SHALL be neutral component records; Offer SHALL name a distinct supplier listing and match its requirement by explicit catalogue assertion. No default procurement SHALL derive from STEP, color or class spelling.

#### Scenario: Curta polymer absent from evidence
- **WHEN** the author's printed-part instructions specify infill but no polymer
- **THEN** the production can report Printed with unknown material and does not invent PLA or a density

#### Scenario: Four panels lack a nesting layout
- **WHEN** four existing compatible sheet panels use Cut
- **THEN** stock reports four finished parts and unknown purchased-sheet quantity, and exports their nominal DXF without kerf compensation

### Requirement: Instructions remain local and ordered

Step subjects SHALL be declarations owned by the same profile. Markdown and mass evidence paths SHALL resolve within the declaring source directory, refusing canonical traversal/symlink escape. Nested output SHALL preserve subjects, local declaration order and child-before-parent assembly order. Referencing a subproduction SHALL mean its assembled boundary, not extra acquisition. Missing referenced files SHALL refuse requested steps/export contextually. Version 1 SHALL preserve plain Markdown, external http/https links and same-document fragments; local links/images, raw HTML dependencies, file/data URLs and unresolved referenced dependencies SHALL be refused rather than exported with broken paths. A raw HTML dependency SHALL be a tag whose element embeds, loads or executes content or that carries an attribute naming a resource; other text, an inequality included, SHALL NOT be refused as HTML. Text in code spans and fenced code blocks SHALL NOT be read for dependencies, while an HTML block SHALL be read whole. Exported project instructions SHALL retain source attribution without copying unlicensed complete manuals.

#### Scenario: A local image would break the bundle
- **WHEN** a Step Markdown contains a relative local image or reference-style local file link
- **THEN** steps/export refuses the unsupported dependency naming its declaration and source, without publishing a partial target or copying unrelated files

#### Scenario: Child and parent use the same filename
- **WHEN** two nested profiles each declare assembly.md from different source directories
- **THEN** each resolves its own file, both contents survive export and subjects retain their scopes

#### Scenario: An inequality is not a dependency
- **WHEN** a Step Markdown reads `if a<b then c>d ok` or names an element such as `<kbd>` that loads nothing
- **THEN** steps returns the text unchanged and export copies it, while a tag such as `<img src>`, `<a href>`, `<link>` or `<script>` in the same position is still refused

#### Scenario: Markup quoted in code is not a dependency
- **WHEN** a Step Markdown quotes `<img src="x.png">` or a local Markdown link in a code span or a fenced code block
- **THEN** steps and export accept it, while the same tag written inside an HTML block, or before a backtick that would otherwise open a code span, is refused

### Requirement: Mass retains its basis and unknown coverage

Mass SHALL default to unknown. MeasuredMass SHALL be per occurrence with local evidence. SolidMass SHALL explicitly state the homogeneous-solid basis and use positive watertight finite mm³ volume and declared density_kg_m3 to compute grams; missing density, invalid volume and unsupported flexible volume SHALL remain unknown with reasons. Infill SHALL NOT become an automatic volume multiplier. MassSummary SHALL cover the full queried subtree's candidate set, retaining unassigned/invalid candidates as unknown rather than restricting the denominator to assigned Items; a sourced assembly SHALL replace covered descendant weight with its one owner's basis. Absent targets SHALL also mark completeness false. MassSummary SHALL distinguish known subtotal from complete total and SHALL NOT mutate simulation/support behavior.

#### Scenario: Known and unknown items coexist
- **WHEN** one occurrence has measured mass and another has no valid basis
- **THEN** the summary retains the measured subtotal, marks complete false and names the unknown occurrence even if it has no Item assignment, rather than treating it as weightless

### Requirement: Deterministic lazy outputs and draft bundle

Bound assets SHALL share one coherent root/child input generation, reuse immutable valid facts and refuse changed sources/profile/instruction inputs with ProductionInputChangedError. Structural findings and unrequested check status SHALL be deterministic irrespective of access order; geometry-specific reasons SHALL belong to their requested result and the complete export checks. Export SHALL resolve required inputs automatically and publish a new portable directory atomically, refusing a nonempty destination and leaving no partial target on failure. The version-1 machinome-production manifest SHALL include identities, parameters, nested bindings, occurrence ownership, BOM, stock, steps, mass, input hashes and findings; CSV and Markdown views and explicitly consumed instruction/evidence/STL/DXF files SHALL remain traceable to it. Export SHALL state draft status and SHALL NOT claim fabrication readiness.

#### Scenario: Child-first and root-first agree
- **WHEN** callers read child properties before the root on one binding and in the opposite order on another equivalent binding
- **THEN** matching outputs and check statuses agree and neither requires explicit evaluation

#### Scenario: Curta root remains partial
- **WHEN** the Curta3x slice is exported with simulation-only mounting, unresolved retaining-spring physical boundary and made-wire recipe gaps
- **THEN** those limitations and unassigned occurrences survive in the draft bundle and no fabrication-ready whole-machine claim appears

### Requirement: Production takes the model's Material and computes nothing new from it

`Printed(material)` and `Sheet(material, *, thickness_mm)` SHALL accept and
require the one `Material` class of `machinome.material`, whichever import path
a project read it from. Production SHALL read a material's `name` and
`density_kg_m3` as before and SHALL compute nothing from its look: grouping,
stock, mass and findings SHALL give, for every material constructible before
`machinome.material` existed, what they gave before. Two materials SHALL be one
material for grouping only when they are equal, so two that differ only in look
remain separate lines, as two materials do. Production SHALL NOT read a node's
declared material. Its records SHALL describe a material by its class's module,
`machinome.material`, and all its fields.

#### Scenario: A production written before the move

- **WHEN** the production test project, importing `Material` from either path,
  computes its bill of materials, stock and mass
- **THEN** every line, quantity, mass and finding is the one it computed before
  the move

#### Scenario: A part's declared material is not production's

- **WHEN** a part declares `material = STEEL` and its production item is
  `Printed()`
- **THEN** the item's material is unknown, as `Printed()` declares

#### Scenario: Two looks of one name

- **WHEN** two items share geometry and are `Printed(Material('a'))` and
  `Printed(Material('a', base_color='#ff0000'))`
- **THEN** they remain separate lines

