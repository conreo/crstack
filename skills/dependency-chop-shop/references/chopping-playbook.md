# Dependency Chopping & Bespoke Software Playbook

Domain-by-domain patterns for specializing bloated general-purpose dependencies into lean, self-contained residual code (Erik Meijer's "Chop Shop" paradigm).

## 1. Utility Bags (`lodash`, `ramda`, `underscore`, `date-fns`)

- **Typical slice used:** 1–5 functions (`get`, `groupBy`, `debounce`, `deepEqual`, `merge`).
- **Action:** **CHOP** almost always.
- **Subtle parity traps:**
  - `_.get(obj, "a.b", defaultVal)`: returns `defaultVal` ONLY when resolved value is `undefined` (NOT `null`, `""`, or `0`). Watch prototype chain traversal (`Object.hasOwn` tightens safely against `__proto__`).
  - `_.groupBy(items, "key")` + `Object.entries(...)`: in JavaScript, plain objects reorder non-negative integer keys (`"2"`, `"10"`) before insertion-ordered string keys, whereas `Map` preserves pure insertion order. Document this delta or mirror exact key order if callers depend on it.
  - Deep clone / merge: use native `structuredClone` when circular/Date/Map support is needed; never write a naive recursive `Object.assign` merge that allows `__proto__` pollution.

## 2. Schema Validators (`zod`, `yup`, `joi`, `ajv`)

- **Typical slice used:** 1–10 fixed request/webhook/config schemas.
- **Action:** **CHOP** for small static schema sets; **KEEP/COMPILE** (or use 2nd Futamura projection in `futamura-projections`) when dozens of schemas evolve frequently.
- **Subtle parity traps:**
  - Unknown-key handling: Zod `.object(...)` strips unknown keys by default (`.strict()` rejects, `.passthrough()` keeps). Match the exact mode.
  - Integer checks: `Number.isInteger` vs `Number.isSafeInteger` (prefer `isSafeInteger` and declare it as an intentional tightening).
  - Email/URL regexes: NEVER copy complex nested-quantifier regexes that risk ReDoS; write linear-time length-bounded checks (e.g., RFC 5321 `<= 254` total, `<= 64` local, `<= 63` label).
  - Structured error reporting: preserve error class / path-indexed `.issues` format if callers parse validation errors.

## 3. Template Engines (`handlebars`, `ejs`, `mustache`, `nunjucks`)

- **Typical slice used:** 1–5 static email/HTML/config templates.
- **Action:** **CHOP** — removes runtime parsers, AST evaluators, and `new Function` / prototype-pollution CVE surfaces.
- **Subtle parity traps:**
  - **Escaping parity:** Handlebars `{{var}}` escapes `& < > " ' \` =` by default (`{{{var}}}` is raw). Always preserve the exact escape map unless the user explicitly approves plain-text unescaped output.
  - **Whitespace & trailing newlines:** Compare rendered strings byte-for-byte in the differential oracle.
  - **Falsy values:** Handlebars treats `0` as falsy in `{{#if}}` unless `includeZero` is set, and renders `null`/`undefined` as `""` (not `"null"`).

## 4. UI Frameworks (`React`, `Vue`, heavy component libraries)

- **When to CHOP:** Small-to-medium bespoke dashboards, internal tools, single-purpose widgets, or static-topology views using <15% of React (no Suspense/concurrent scheduling, no massive third-party React ecosystem lock-in).
- **How to specialize:** Partially evaluate the static component tree into direct DOM nodes + fine-grained signal/listener bindings (updating only the dynamic text/attribute nodes instead of diffing a full virtual DOM tree on every state tick).
- **When to KEEP:** Large collaborative frontend apps tightly coupled to a React component ecosystem, complex accessibility primitives (comboboxes/dialogs/focus traps) unless replaced by native `<dialog>`, `<popover>`, and verified ARIA semantics.

## 5. Databases, ORMs & Query Layers (`Postgres`, `SQLite`, `Prisma`, `TypeORM`)

- **ORM / Query Builder layer (`Prisma`, `TypeORM`, `Knex`, `Sequelize`):**
  - Often **CHOP** or **SHRINK** to raw parameterized prepared statements when the app has a small fixed set of tables and queries! Eliminates runtime SQL generation, N+1 query surprises, and massive client binaries.
- **The Storage Engine itself (`Postgres`, `SQLite`):**
  - **When CHOP is valid (Meijer's 5-table case):** Single-process, read-heavy or append-only local/ephemeral dataset, bounded size fitting comfortably in RAM, NO multi-writer concurrent ACID rollback requirement, NO crash-recovery SLA beyond atomic temp-file + `fsync` + `rename`.
  - **When KEEP & SPECIALIZE AROUND is mandatory:** Concurrent multi-worker writes, atomic cross-table transactions/rollbacks, crash durability (WAL), or large indexed joins/sorts. Specialize *around* the engine:
    1. Hoist static `db.prepare(...)` statements once at startup.
    2. Add exact covering indexes matching your fixed `JOIN` and `ORDER BY` clauses — verify with `EXPLAIN QUERY PLAN` (zero `TEMP B-TREE`, zero full table scan).
    3. Configure `WAL`, `busy_timeout`, `BEGIN IMMEDIATE`, and lock-upgrade retry for multi-process cold starts.

## 6. Bespoke Personal Software (Replacing Generic SaaS)

When building a hyper-specialized single-purpose app to replace generic SaaS (spreadsheets, CRMs, invoice trackers, custom pipelines):
1. **Freeze the static domain:** Fix the exact entities (e.g., 4 tables), exact views (e.g., 3 screens), exact invariants, and single-user/single-team auth boundary.
2. **Eliminate configurability theater:** Do NOT build generic plugin systems, dynamic schema builders, role-matrix editors, or multi-tenant abstractions for a single-purpose bespoke app.
3. **Own the data locally:** Prefer plain SQLite (single file, ACID, inspectable) + minimal stdlib server/UI so marginal running cost approaches zero and bugs stay bounded to the exact features actually used.
