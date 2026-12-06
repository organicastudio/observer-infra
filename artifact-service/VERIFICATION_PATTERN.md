# OBS-VERIFY-PATTERN-001 — Consolidated Execution Pattern

Status: PATTERN_DEFINED · EXECUTION_EVIDENCE_ACCUMULATING · NOT_ACCEPTED

## 1. Canonical verification ladder

```
SOURCE / CODE MATERIALIZED
        ↓
PACKAGE DISCOVERY
        ↓
COMPILE
        ↓
UNIT TESTS
        ↓
DATABASE MIGRATION
        ↓
HTTP RUNTIME
        ↓
GOVERNANCE INVARIANTS
        ↓
IMMUTABILITY CHECKS
        ↓
ROLLBACK / REAPPLY
        ↓
LOCAL_EXECUTION_PASS
```

A downstream gate is never inferred when an upstream gate fails.

## 2. First-failure rule

For each run:

```
first failing gate
→ attributable defect
→ minimal repair
→ new commit
→ full rerun
```

Skipped gates remain `NOT_RUN_IN_THIS_RUN`; they are not classified as PASS or FAIL.

## 3. Monotonic evidence rule

Evidence accumulates across runs only for immutable candidate facts.

Example:

- Run 1 proved PostgreSQL service initialization and migration execution.
- Run 1 failed package discovery.
- Run 2 proved package discovery after repair.
- Run 2 failed compile.
- Later runs must still execute the entire ladder before candidate-level PASS.

A previous gate PASS is diagnostic evidence, not a substitute for a complete PASS on the final candidate revision.

## 4. Candidate binding rule

`LOCAL_EXECUTION_PASS` attaches to exactly one commit SHA.

A PASS on commit A cannot be composed with a PASS on commit B to claim commit C is verified.

## 5. Authority pattern

```
FastAPI mutation
      ↓
PostgreSQL transaction
  ├─ canonical mutation
  ├─ revision receipt
  └─ event
      ↓ atomic commit
projection dispatch
  ├─ Neo4j
  ├─ Qdrant
  └─ Redis
```

Projection failures do not mutate canonical authority.

## 6. Failure classification

```
ENVIRONMENT_FAILURE
PACKAGE_FAILURE
COMPILE_FAILURE
TEST_FAILURE
MIGRATION_FAILURE
RUNTIME_FAILURE
INVARIANT_FAILURE
IMMUTABILITY_FAILURE
ROLLBACK_FAILURE
PROJECTION_FAILURE
```

The failure class must identify the actual failing layer.

## 7. Repair discipline

A repair commit should:
- change the smallest responsible surface;
- preserve canonical identity and migration history;
- avoid unrelated refactors;
- trigger the same verification ladder;
- keep prior failure evidence attributable.

## 8. Acceptance separation

```
LOCAL_EXECUTION_PASS
≠ INDEPENDENT_VERIFICATION
≠ ACCEPTANCE_ELIGIBLE
≠ ACCEPTED
```

Execution PASS can support acceptance review but cannot record acceptance.

## 9. Current evidence chain

Run 1:
- migration: PASS
- package discovery: FAIL
- later gates: SKIPPED
- defect: setuptools discovered `app` and `migrations` as top-level packages.

Repair:
- `a7f2a4f02c137a7389cb7b3e034d6a649672fd2b`
- explicit setuptools package discovery.

Run 2:
- migration: PASS
- package discovery: PASS
- compile: FAIL
- later gates: SKIPPED
- defect: literal `\\n` sequences in Python source.

Repairs:
- `23ea04bfd5e557105457f8145d3a87199f7b12b6`
- `822a9c26a00102040a955ce88f79dfb1cd7c81f4`
- `eaa8dfeb8365265b4a4313bff42252f92c9dde2e`

Runs 3–5:
- execution triggered for incremental newline repairs;
- final candidate evaluation must use the latest complete run only.

## 10. Candidate-level disposition grammar

```
EXECUTION_NOT_RUN
EXECUTION_IN_PROGRESS
LOCAL_EXECUTION_FAIL
LOCAL_EXECUTION_PASS
```

Optional diagnostic suffix:

```
LOCAL_EXECUTION_FAIL · COMPILE_FAILURE
LOCAL_EXECUTION_FAIL · TEST_FAILURE
...
```

No status may skip directly from `EXECUTION_NOT_RUN` to `ACCEPTED`.
