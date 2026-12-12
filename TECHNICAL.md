# GxP validation workspace
Independent educational prototype, not a validated regulated system.
## Architecture
Browser dashboard -> HTTP JSON API -> Validation service -> SQLite.
Requirements link FRS to URS. Cases link requirements to IQ/OQ/PQ. Runs retain comparison evidence and SHA-256 digests. Failed runs create defects; closure requires a later passing retest.
## Run
Python 3.10+; no external dependencies. Run python app.py and visit http://127.0.0.1:8000. APP_DB selects the database.
## API
POST /requirements: id, kind, description, severity, likelihood, optional parent.
POST /cases: id, req, phase, actual, expected.
POST /execute: id, optional actual override.
POST /defects/resolve: id, resolution.
POST /qualifications: phase, document.
GET /report: matrix, cases, runs, defects, qualification records and readiness.
## Verification
python -m unittest -v engine test_validation
Tests cover traceability, lifecycle, persistence, risk, failed runs, retests, evidence hashes and HTTP.
## Limits
Test execution compares supplied JSON values; it does not drive external systems. Risk scores inform prioritization but do not enforce a formal risk-based test plan. Qualification documents are synthetic text, not signed protocols. No authentication, electronic signatures, tamper-proof storage, or formal regulatory validation. Do not use real regulated records.
