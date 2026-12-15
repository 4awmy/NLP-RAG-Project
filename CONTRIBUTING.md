# Contributing: branches, commits, PRs

How the three of us (Omar, Abdulrahman, Ziad) work in one repo without breaking `main` or fighting merge conflicts. Read it once; section 1 is all you need day to day.

The work itself (pipelines and stages like `4.2`) is in [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md). The names and types we share are in [`docs/CONTRACT.md`](docs/CONTRACT.md).

---

## 1. Daily workflow (copy-paste)

```bash
# ── start a stage ─────────────────────────────────────────
git switch main
git pull --ff-only                         # never creates a merge commit on main
git switch -c p4.2-grade-docs              # branch name: section 2
git push -u origin p4.2-grade-docs         # push right away…
gh pr create --draft --fill                # …and open a DRAFT PR so the others can see it

# ── while working (commit small, push often) ─────────────
git add -p                                 # stage hunk by hunk; never `git add .` blindly
git commit -m "feat(4.2): grade documents in parallel with batch()"
git push

# ── every morning: catch up with main ────────────────────
git fetch origin
git rebase origin/main                     # replay your commits on top of the latest main
git push --force-with-lease                # ONLY on your own branch (section 4)

# ── done ──────────────────────────────────────────────────
ruff check . && pytest -m "not live"
gh pr ready                                # takes the PR out of draft; ask for review (section 5)
```

No `gh`? Do the same on github.com: **New pull request** → **Create draft pull request**.

---

## 2. Branch names

`main` is protected (section 10). Nobody pushes to it directly. Every change goes through a branch and a PR.

| Kind | Pattern | Example | Who |
|---|---|---|---|
| **Stage work** | `p<pipeline>.<stage>-<short-name>` | `p2.1-pdf-parser`, `p4.2-grade-docs` | the stage owner |
| Stage split into several PRs | `p<pipeline>.<stage>-<short-name>-<part>` | `p7.2-web-scaffold`, `p7.2-trace-panel` | the stage owner |
| **Contract change** | `contract/<short-name>` | `contract/add-heading-field` | anyone (needs **2** approvals, section 7) |
| Problems you write | `data/problems-<yourname>`, `data/heldout-<yourname>` | `data/problems-ziad` | each person |
| Eval datasets | `data/eval-<short-name>` | `data/eval-router-set` | 8.1 owner |
| Bug fix in someone else's merged code | `fix/<short-name>` | `fix/retry-count-off-by-one` | anyone; the code's owner reviews |
| New dependency | `deps/<package>` | `deps/pdfplumber` | anyone (section 6) |
| Docs only | `docs/<short-name>` | `docs/adr-faiss-filter` | anyone |
| Report | `report/<section>` | `report/s5-evaluation` | the section's writer |

**Rules:**
- Lowercase, hyphens, no spaces, under 40 characters.
- **One branch = one PR = one purpose.** Don't fix an unrelated bug "while you're there": open a `fix/` branch.
- **Short-lived:** merge within **3 days**. A long-lived branch is what causes big conflicts. If a stage takes longer, split it into parts that can each be merged (e.g. scaffold first, features after).
- Branches are deleted automatically after merging (section 10). Don't reuse an old branch name for new work.

---

## 3. Commit messages

[Conventional Commits](https://www.conventionalcommits.org/), with the **stage as the scope**:

```
<type>(<stage>): <what, in the imperative, ≤ 72 chars>
```

| Type | Use for | Example |
|---|---|---|
| `feat` | new behaviour | `feat(3.1): route vague questions to clarify below 0.7 confidence` |
| `fix` | bug fix | `fix(4.3): stop retrying once retry_count reaches MAX_RETRIES` |
| `test` | tests only | `test(6.3): resume a paused review after a restart` |
| `refactor` | no behaviour change | `refactor(2.2): move fence repair into its own function` |
| `docs` | docs, ADRs, report | `docs(4.2): ADR for batched document grading` |
| `chore` | tooling, CI, deps, config | `chore(1.3): add web job to CI` |
| `data` | problems, eval sets | `data: add dp-001 to dp-010` |
| `contract` | a contract change (with code) | `contract: add heading to ChunkMetadata (v1.1)` |

- **Small commits**, each one compiling and passing tests where possible. 5–15 commits per stage is normal and good: **commits are how individual contributions are graded.**
- Commit from **your own account**: `git config user.email` must be the email on your GitHub account. Check before your first commit.
- Never commit secrets (`.env`), `data/raw/`, `data/index/`, `data/cache/` or `docs/results/runs/`. `.gitignore` already blocks them; don't force-add.

---

## 4. Staying up to date: rebase, never merge main into your branch

```bash
git fetch origin
git rebase origin/main
# if there are conflicts: section 8, then
git push --force-with-lease
```

- **Rebase onto `origin/main` at least once a day** and right before asking for review. Small, frequent catch-ups produce small conflicts; one big catch-up at the end produces a nightmare.
- `--force-with-lease` is safe on **your own branch**: it refuses to overwrite anything you haven't seen.
- **Never** force-push `main` or anyone else's branch. (`main` is protected anyway.)
- Don't `git merge main` into your branch: it creates merge commits that clutter history and complicate rebases later.

---

## 5. Pull requests

1. **Open it as a draft on day 1 of the stage.** Everyone can see what you're touching, and conflicts show up early.
2. **Title:** `[<stage>] <name>`, e.g. `[4.2] Document grader`. Contract PRs: `[contract] <change>`.
3. **Description:** the PR template asks for the stage, the hand-off, how to test, screenshots and the checklist. Link the issue with `Closes #<n>`.
4. **Size:** aim for **under 400 changed lines** (excluding lockfiles and data). Bigger is hard to review properly: split it.
5. **Before marking it ready:** rebased on `origin/main`, `ruff check .` and `pytest -m "not live"` pass locally, and CI is green.
6. **Reviewer = the next person in the pipeline** (they consume your hand-off). For the last stage, the person who did the first stage. Code owners are added automatically for shared files (section 6).
7. **Review within 24 hours.** Comment on specific lines. "Request changes" only for real problems: style nits are comments.
8. **The reviewer merges** with **"Rebase and merge"**. That's the only method enabled: it keeps a straight history **and every individual commit with its author**. Squash would collapse your commits into one, and that hides your contribution.
9. Resolve every conversation before merging (enforced, section 10).

---

## 6. File ownership: how we avoid conflicts

Most conflicts come from two people editing the same lines of the same file. The project is laid out so that almost never has to happen.

### 6.1 You edit your own files

Each stage has its own files (see the table in `docs/PROJECT_PLAN.md` §3.1 and `docs/CONTRACT.md` §7): your node, your tool, **your own test file** (`tests/test_<thing>.py`), and your ADR. Edit those freely. If you need a change in a file **another person owns**, ask them, or open a small `fix/` PR and request their review.

### 6.2 The shared "hot" files have special rules

| File | Rule |
|---|---|
| `docs/CONTRACT.md`, `graph/state.py`, `names.py`, `schemas.py`, `payloads.py`, `ingestion/metadata.py` | **Only via a `contract/` PR** (section 7). |
| `graph/builder.py` | Fully wired in 1.2 with stubs, so **nobody needs to touch it afterwards**. Only a `contract/` PR changes it. |
| `graph/edges.py` | Each edge function has one owner (`CONTRACT.md` §2). Edit **only your function**. Git merges different functions in one file automatically. |
| Prompts | **One module per owner** in `graph/prompts/` (`router.py`, `clarify.py`, `chat.py`, `grade_docs.py`, `rewrite.py`, `generate.py`, `grade_answer.py`, `judge.py`). `__init__.py` only re-exports. Never edit another person's prompt module. |
| `pyproject.toml` | 1.1 adds every known dependency at once. A new one later = a tiny `deps/<package>` PR that changes **only** `pyproject.toml`, merged fast. Never bundle a dependency into a feature PR. |
| `config.py`, `.env.example` | All settings are added in 1.1 (`CONTRACT.md` §9). A new setting = a `contract/` PR. |
| `web/package.json`, `web/package-lock.json` | Same as `pyproject.toml`: separate `deps/` PR. **Never hand-edit a lockfile conflict** (section 8). |
| `web/app/page.tsx` | Owned by 7.2 (Omar). 7.3 only replaces the marked slot comments with its components. |
| `README.md` | Owned by 9.2. Others put their docs in `docs/` and link to them. |
| `.github/`, `CONTRIBUTING.md`, `.gitignore`, `.gitattributes` | Owned by 1.3. Changes via a `chore` PR. |
| `data/problems/`, `data/eval/heldout/` | One file per problem, named with your topic prefix, so two people never touch the same file. |

### 6.3 Line endings (Windows + Mac/Linux)

`.gitattributes` makes Git store every text file with **LF** line endings, whatever your OS. Without it, a Windows editor can convert a whole file to CRLF and every line becomes a "conflict". After pulling the commit that adds `.gitattributes` for the first time, run once:

```bash
git add --renormalize . && git status    # commit only if it lists changed files
```

In VS Code, set `"files.eol": "\n"`.

### 6.4 Notebooks and scratch work

Personal exploration goes in `notebooks/<yourname>/`. Never edit another person's notebook. Move reusable code into `src/` through your stage PR.

---

## 7. Changing the contract

Follow [`docs/CONTRACT.md` §13](docs/CONTRACT.md#13-how-to-change-this-contract):
1. Branch `contract/<short-name>`, PR titled `[contract] <change>`.
2. Change `CONTRACT.md` **and** the matching code in the **same PR**, bump the version, add a changelog line.
3. **Both** other teammates approve before merging. GitHub can only enforce one approval, so this one is on us: the reviewer doesn't merge until the second approval is there.
4. Post it in the group chat the same day.

---

## 8. Resolving conflicts

During `git rebase origin/main`:

```bash
git status                       # lists the conflicted files
# open each file, fix the <<<<<<< ======= >>>>>>> blocks, keep BOTH sides' intent
git add <file>
git rebase --continue            # repeat until done
pytest -m "not live"             # make sure the result still works
git push --force-with-lease
```

- **Stuck or unsure?** `git rebase --abort` puts everything back exactly as it was. Then ask the file's owner.
- **Conflict in a file someone else owns** (or any shared file in 6.2): keep **main's** version of their part and re-apply only your own change on top. If you're not sure which lines are whose, ask the owner on a quick call.
- **Careful, it's reversed during a rebase:** `git checkout --ours <file>` gives **main's** version, and `--theirs` gives **your** commit's version.
- **Lockfile conflict** (`package-lock.json`): never edit it by hand. Take main's version and regenerate:
  ```bash
  git checkout --ours web/package-lock.json      # during a rebase, "ours" = main
  cd web && npm install && cd ..
  git add web/package-lock.json && git rebase --continue
  ```
- **Never** "accept all mine" on contract files: you'd silently undo someone's merged change.

---

## 9. When you need work that isn't merged yet

1. **First choice: don't wait.** Code against `docs/CONTRACT.md` and the test fakes (`tests/conftest.py`). That's what the contract is for.
2. **If you really need their code:** branch off **their** branch and open your PR with **their branch as the base**:
   ```bash
   git switch -c p4.3-rewrite origin/p4.2-grade-docs
   gh pr create --draft --base p4.2-grade-docs
   ```
   When their PR merges, GitHub retargets yours to `main` automatically; then rebase onto `origin/main`. Use this rarely: chains of unmerged branches are fragile.

**Held-out problems:** the reviewer of a `data/heldout-<name>` PR **only checks that CI passes** (the format check and the leakage check) and approves **without reading the problems**, so nobody tunes prompts on them.

**Broken `main`?** Don't push a quick fix on top. Click **Revert** on the PR that broke it (that opens a revert PR), merge it, then fix things properly on a `fix/` branch.

---

## 10. Repository settings (done once by the repo owner, Abdulrahman)

The repo is `AbdulRahman-MFarag/NLP-RAG-Project`, so only Abdulrahman can change these. Do it on Day 1, before anyone pushes a branch.

**Settings → General → Pull Requests**
- ☐ Allow merge commits: **off**
- ☐ Allow squash merging: **off**
- ☑ Allow rebase merging: **on**
- ☑ Always suggest updating pull request branches
- ☑ Automatically delete head branches

**Settings → Collaborators:** add Omar and Ziad with **Write** access (Omar needs **Maintain** for stage 1.3's CI and label work).

**Settings → Branches → Add branch protection rule** (or Rules → Rulesets) for `main`:
- ☑ Require a pull request before merging, with **1** approval
  - ☑ Dismiss stale approvals when new commits are pushed
  - ☑ Require review from Code Owners
- ☑ Require status checks to pass: `python` (and `web` once 7.2 adds it)
  - ☑ Require branches to be up to date before merging
- ☑ Require conversation resolution before merging
- ☑ Require linear history
- ☑ Do not allow bypassing the above settings (applies to the owner too)
- ☐ Allow force pushes: **off** · ☐ Allow deletions: **off**

**Issues:** create labels `pipeline-1` … `pipeline-9`, `contract`, `blocked`, and one issue per stage (27) plus the problem sets, on a GitHub Project board with columns *Todo · In progress · In review · Done*.
