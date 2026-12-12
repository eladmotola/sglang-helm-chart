# Repository Instructions

## Testing Requirements for New Features & Template Changes

Every change to `values.yaml`, `templates/*`, or chart behavior **must** include corresponding test updates:

1. **Values Schema (`values.schema.json`)**
   - Update `values.schema.json` whenever you add, rename, or change the type/constraints of keys in `values.yaml`.

2. **Helm Unit Tests (`tests/*_test.yaml`)**
   - Add or update `helm-unittest` cases covering:
     - Default behavior
     - Enabled and disabled states
     - Custom overrides and edge cases
     - Rendered resource fields and relationships

3. **Rendering Matrix (`tests/matrix/*.yaml`)**
   - Add a new matrix values file (or update `tests/matrix/15-combined-features.yaml` when appropriate) for any new configurable feature.

4. **Snapshot Regression Tests (`tests/snapshots/*.yaml`)**
   - Regenerate snapshots explicitly after intentional template changes:
     ```bash
     python scripts/snapshot_test.py update
     ```
   - Review every snapshot diff carefully; never auto-update snapshots in CI.

## Local Verification Checklist

Run these checks before committing or opening a PR:

```bash
helm lint . --strict
helm unittest .
python scripts/snapshot_test.py check
```

All checks (including `yamllint` and `kubeconform` across Kubernetes `1.33.0`–`1.35.0`) run automatically in `.github/workflows/test.yaml`.
