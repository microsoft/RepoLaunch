# TaskCase input contract

`TaskCase` is a strict JSON object. Unknown fields are rejected.

Required evidence includes:

- one historical forward maintenance patch;
- exact historical and modern commits;
- a healthy modern checkout containing the modern commit;
- explicit modern behavior hosts and allowed paths;
- at least one target check and one protected regression check;
- identities for the corresponding historical check surfaces.

Give every modern target and regression check a distinct `check_id`.
Use `"kind": "target"` in `target_checks` and `"kind": "regression"` in
`regression_checks`. Each ID identifies one check across repeated runs.

`allowed_paths` restricts construction. The optional `evaluation_allowed_paths`
sets a separate solver scope, with `allowed_paths` as the compatibility default.
For Test Generation, `launch` edits implementation during construction and
reserves `tests/test_change2task_generated.py` for downstream output. Use
`--evaluation-path` to choose a different new test file. Keep existing
protected tests out of the solver scope.

Use argument arrays for commands by default. The optional `expected_tests`
array pins exact verbose test IDs when a command groups several checks.

```json
{
  "check_id": "focused-test",
  "kind": "target",
  "command": ["python", "-m", "pytest", "tests/test_widget.py", "-q"],
  "cwd": ".",
  "timeout_seconds": 300
}
```

String commands are accepted, but are split without a shell unless
`"shell": true` is explicitly set. Treat every case file as trusted executable
input.

Generate the complete machine-readable schema with:

```bash
change2task case-schema --output schemas/task-case.schema.json
```

The checked-in synthetic JSON uses placeholder commits. For a runnable
`TaskCase`, [save the demo](getting-started.md#save-and-replay-the-demo).
