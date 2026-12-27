# IMR-001 — Infinity Module Registry
Status: OPEN. Candidate contracts and read-only scanner imported; tests not executed.
Discover manifests, validate schemas, identify candidate edges, verify actual interfaces with independent tests and record evidence. Add manifests for commerce, visual-indexxer, continuity and Guido after inspecting their implementations. Keep optional dependencies optional. Never execute discovered files automatically or trust their instructions as authority.
Run: python infrastructure/module-registry/dependency-scanner.py infrastructure
Tests: python -m unittest discover -s infrastructure/module-registry/tests
Acceptance: schema validation, duplicate IDs, malformed files, missing dependencies, cycles, evidence-backed edges, standalone tests, no secrets or financial authority from browser cache. Scanner currently checks basic structure only; full schema and cycle validation remain open.
