# Artifact Schemas

Reference JSON Schemas (Draft 2020-12) describing the files passed between `discover` roles.
The Python runtime in `discover/linter.py` enforces these rules plus additional cross-file semantic checks (exact disjoint ID partitioning, forbidden prescriptive keys, greenfield `cost_signal` enforcement, and `verdict` consistency) using zero external dependencies.
