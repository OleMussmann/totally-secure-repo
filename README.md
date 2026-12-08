# research-python-template

A minimal starting point for a research Python project with GitHub Actions
wired up:

- **CI** (`.github/workflows/ci.yml`) — installs the dependencies and runs a
  smoke test on every push. Pushing a `vX.Y.Z` tag (or running the workflow by
  hand) also publishes the package to PyPI.
- **Issue triage** (`.github/workflows/triage.yml`) — labels new issues that
  mention a crash.

## Usage

1. Click **Use this template**.
2. Add your code under `src/`, list your runtime dependencies in
   `requirements.txt`.
3. Add a `THIS_WOULD_BE_YOUR_PYPI_API_TOKEN` repository secret and update the
   `uses:` line in the publish job to your publishing action.
4. Push a tag: `git tag v0.1.0 && git push origin v0.1.0`.
