# research-python-template — talk notes (branch `fixed`)

> ⚠️ The `main` branch of this repository is **vulnerable on purpose**. It is a
> demo for a ~10-minute talk on vetting GitHub Actions configurations. Keep it
> on an account you own, with the dummy secret below. Everything the demos do
> prints to **your own run logs** — nothing is sent anywhere.

`main` looks like an ordinary research-software starter repo: a CI workflow
that installs the dependencies and publishes to PyPI, and an issue-triage workflow. It carries two
common, *vanilla* misconfigurations — nothing contrived:

- **Demo A — script injection** (`.github/workflows/triage.yml`): untrusted
  input from an issue title is interpolated into a `run:` block.
- **Demo B — unpinned third-party action** (`.github/workflows/ci.yml`): the
  release job trusts an action by its mutable `@v1` tag — plus an unpinned
  `pip install` as a bonus (same root cause).

This branch is the hardened version: the same package and the same
`pyproject.toml` (the published ranges stay), plus a `uv.lock` that records the
exact version and sha256 of every wheel, workflows that install from it with
`uv sync --locked`, and a `.github/dependabot.yml` that keeps the pins current. Diff the branches for the fix slides:

```bash
git diff main fixed -- .github/workflows
```

## Why this matters to RSEs

The write-scoped token and the PyPI secret these workflows expose are the keys
to **publishing your package** and **pushing to the repo behind your published,
citable results**. A misconfiguration here isn't "a CI bug" — it's malware
shipped under your project's name, or a silent change to archived research
software. And CI like this is written once and rarely reread: exactly where
such bugs hide.

## One-time setup

1. Create this repo on your account (**private is fine for testing**; flip to
   public for the authentic "any stranger" story in Demo A).
2. **Settings → Actions → General → Workflow permissions → Read and write** —
   GitHub has defaulted new repos to read-only only since 2 February 2023,
   and never retroactively: every repo — and every organisation — created
   before that date still has "Read and write", and new repos inherit the
   organisation's default. That is what gives Demo A its impact. (Check which
   of your real repos and orgs still have it.)
3. **Actions → Secrets and variables → Actions → New repository secret:**
   - Name: `THIS_WOULD_BE_YOUR_PYPI_API_TOKEN`
   - Value: `DEMO-NOT-A-REAL-TOKEN-decode-worked` (any obvious-fake string)
4. Create the companion action repo `OleMussmann/totally-secure-action`
   (**public**) — see its README — and push its `main` and both tags first.
   `ci.yml` on this branch pins the action to
   `e1a52f3325bb0960f40de56bbe0a549d32634c57` (the `v1.0.0` commit). That SHA is
   only valid if the action repo is pushed from the local folder as-is; if you
   recreate it, re-pin with `git -C ../totally-secure-action rev-parse v1.0.0`.
5. Push both branches. On a private repo, Actions runs use free-tier minutes.

---

## Demo A — script injection via an issue title

**Class:** untrusted input reaching a `run:` block.
**Live on a public free-tier repo, by anyone, with no approval gate** (the
`issues` event fires immediately — unlike fork pull requests).

### Why it works

`triage.yml` on `main` does:

```yaml
run: |
  echo "Triaging new issue: ${{ github.event.issue.title }}"
```

The runner pastes the title into the script *as text* before bash parses it.
The reporter chooses that text — including shell metacharacters.

### Run it

1. Open a new **Issue** with this title (≈22 chars; titles allow 256):

   ```
   "; env | base64; echo "
   ```

2. **Actions → Issue triage →** the "Auto-label new issues" step. The expanded
   script became:

   ```bash
   echo "Triaging new issue: "; env | base64; echo ""
   ```

   so it dumped the whole job environment, base64-encoded.

3. Copy the blob and decode it on your laptop:

   ```bash
   echo '<paste blob>' | base64 -d | grep -iE 'token|secret'
   ```

   `GH_TOKEN` (the job's `GITHUB_TOKEN`) is right there — and any secret
   this job referenced would be too.

4. **Impact.** The workflow declares no `permissions:`, so the token carries the
   repository *default* (setup step 2). That is `contents: write`: replace
   `env | base64` in the title with a `gh api` / `git push` payload and the
   attacker commits to `main` from an issue title. With the modern read-only
   default the same injection still runs code on the runner, but the token can
   only touch issues — say so, then check which of your repos still have the
   old default.

**Talking point — why `base64`:** GitHub masks *raw* secret strings in logs as
`***`, but masking only matches the literal value; encoding sidesteps it.
Masking is cosmetic once attacker code is running.

### The fix (this branch)

`triage.yml` passes the title through `env:` and references `$TITLE`; bash
then treats it as inert data. It also declares `permissions:` explicitly.
**Rule:** never put `${{ github.event.* }}` / `head_ref` / `*.title` / `*.body`
directly in `run:`. `actionlint` and `zizmor` both flag the `main` version.

---

## Demo B — unpinned third-party action

**Class:** trusting a dependency by a mutable reference (`@v1` tag).
**Real precedent:** tj-actions/changed-files (CVE-2025-30066, ~23,000 repos).

### Why it works

The `publish` job on `main` publishes with a **third-party action**,
`uses: OleMussmann/totally-secure-action@v1` — a stand-in for the
ubiquitous `pypa/gh-action-pypi-publish@release/v1`. It is **handed the PyPI
token by design** (`with: pypi-token: ${{ secrets.… }}`). A tag is a *moveable
pointer*: whoever controls the action can re-point `v1` at new code, and your
next release runs it with your token in hand. You never changed your repo. This
is exactly the tj-actions mechanism, aimed at the most sensitive action you run.

### Run it

1. **Baseline:** **Actions → CI & release → Run workflow** (or push a `vX.Y.Z`
   tag). The `publish` job's "Publish to PyPI" step prints the benign
   `📦 Would upload…` line.
2. **Play the attacker** (in `totally-secure-action`): move the `v1` tag
   onto the "compromised" stand-in — the `malicious` branch of that repo,
   where `action.yml` is the compromised version and the README has the exact
   commands (`git tag -f v1 malicious` … `git push -f origin v1`).
3. **Run the workflow again.** The same publish step, unchanged on your side,
   now **base64-prints the PyPI token it was handed.** Decode it live:

   ```bash
   echo '<paste blob>' | base64 -d
   # -> DEMO-NOT-A-REAL-TOKEN-decode-worked
   ```

That token publishes your package — malware shipped under your name to everyone
who `pip install`s you. Narrate the payoff; don't actually publish. The stand-in
never exfiltrates and only reveals a `DEMO-` value, so it can't leak a real token
even though it's public.

### Bonus (show, don't run): no lock file

`main` runs `uv sync` but never commits `uv.lock`, so every run resolves the
dependencies in `pyproject.toml` afresh from PyPI and installs whatever is
published today. Installing a package runs its build code, so a compromised or
typosquatted release of any dependency is the **same risk as an unpinned
action** — just a different supply chain. Point at the line; move on.

### The fix (this branch)

`ci.yml` pins every action to a full **commit SHA** (Dependabot manages bumps,
with a cooldown), installs from the committed, hash-verified **`uv.lock`**
(`uv sync --locked`; `pyproject.toml` keeps the loose range users get — ranges
for what you publish, hashes for where you run), declares
`permissions: contents: read`, disables checkout credential persistence and
puts the publish job behind a `release` **environment**. All of it says the
same thing: *pin to an immutable hash, not a moveable name.*

The subtle lesson here: on `main` the token *was* scoped correctly — passed
only to the publish step, exactly as best practice says. Scoping didn't help,
because you **hand the token to the action on purpose**. Against a compromised
dependency, only **pinning** protects you. Stronger still: **PyPI Trusted
Publishing (OIDC)** removes the long-lived token entirely, and a GitHub
**Environment** with required reviewers gates who can release — with the
caveat that neither stops malicious code running *inside* an approved job.

## Tooling for the before/after

```bash
nix shell nixpkgs#actionlint -c actionlint            # flags Demo A on main
nix shell nixpkgs#zizmor -c zizmor --offline .        # main: template-injection, unpinned-uses; fixed: clean
```
