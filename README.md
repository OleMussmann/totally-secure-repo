# totally-secure-repo

A deliberately vulnerable, realistic-looking research-software repo for a
~10-minute internal talk on vetting GitHub Actions configs. It carries two
common, *vanilla* misconfigurations — nothing contrived:

- **Demo A — script injection** (`.github/workflows/triage.yml`): an issue-title
  auto-labeler that interpolates untrusted input into a `run:` block.
- **Demo B — unpinned third-party action** (`.github/workflows/ci.yml`): a CI
  pipeline that trusts an action by its mutable `@v1` tag — plus an unpinned
  `pip install` as a *bonus* (shown, not exploited: same root cause).

Hardened versions live on the **`fixed` branch**: the same workflows under
`.github/workflows/`, plus hash-pinned `requirements.txt` /
`requirements-release.txt` and a `.github/dependabot.yml` that keeps the pins
current. Diff the branches for the fix slides:

```bash
git diff main fixed -- .github/workflows
```
Step-by-step exploit walkthroughs are in [`EXPLOITS.md`](./EXPLOITS.md).

> ⚠️ Vulnerable on purpose. Keep it on a repo you own, with the dummy secret
> below. Everything prints to **your own run logs** — nothing is sent anywhere.

## One-time setup

1. Create this repo on your account (**private is fine for testing**; flip to
   public for the authentic "any stranger" story in Demo A).
2. **Actions → Secrets and variables → Actions → New repository secret:**
   - Name: `THIS_WOULD_BE_YOUR_PYPI_API_TOKEN`
   - Value: `DEMO-NOT-A-REAL-TOKEN-decode-worked` (any obvious-fake string)
3. Create the companion action repo `totally-secure-action` (**public**)
   — see its README — and in `ci.yml` replace `YOUR_GH_USERNAME` with your
   account/org.
4. Push. On a private repo, note that Actions runs use free-tier minutes.

## Why this matters to RSEs

The write-scoped token and the PyPI secret these workflows expose are the keys
to **publishing your package** and **pushing to the repo behind your published,
citable results**. A misconfig here isn't "a CI bug" — it's malware shipped
under your project's name, or a silent change to archived research software.
And CI like this is written once and rarely reread: exactly where such bugs
hide.
