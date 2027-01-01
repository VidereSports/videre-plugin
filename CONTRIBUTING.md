# Contributing to Videre Plugin

Thank you for helping. This guide shows how to propose a change, set up the repository, name your branch, run the checks and open a pull request.

## 1. Start From an Issue

Every change starts from an issue in this repository.

- Search the [open issues](https://github.com/VidereSports/videre-plugin/issues) first. If an issue already covers your change, comment on it.
- If no issue exists, open one with the form that fits: Bug report, Feature request, Documentation issue or Question. Describe the problem or the feature, and how you will check the result.
- For a large change, such as a new client harness or a change to the package layout, open an issue and wait for a maintainer to agree on the approach there before you start.

## 2. Set Up

Use Node.js 18 or later.

```bash
git clone https://github.com/VidereSports/videre-plugin.git
cd videre-plugin
npm install
```

If you do not have write access, fork the repository first and clone your fork.

## 3. Name Your Branch

Branch from the latest `main`:

```bash
git checkout main
git pull
git checkout -b <type>/<issue-number>-<short-name>
```

Use lowercase letters, numbers and hyphens. Keep the short name to a few words.

| Type | Use it for | Example |
|---|---|---|
| `feature` | New functionality | `feature/12-cursor-harness` |
| `fix` | A bug fix | `fix/31-stale-check-exit-code` |
| `docs` | Documentation only | `docs/40-install-steps` |
| `refactor` | Code changes that do not change behavior | `refactor/27-split-harness` |
| `test` | Tests only | `test/35-bridge-retry-cases` |
| `chore` | Build, packaging and tooling | `chore/9-publish-workflow` |

## 4. Make the Change

- Keep each branch to one issue and each commit to one logical change.
- Put code under `videre-plugin/src/videre-plugin/`, and put the suite in `videre-plugin/tests/`.
- Add or update tests for every change in behavior.
- The skill at `videre-plugin/src/videre-plugin/skills/videre-api/SKILL.md` is also served from videresports.com. Keep the two copies in sync, and update the README when you change setup or a command.

## 5. Run the Checks

Run the suite before every commit:

```bash
npm test
```

CI also runs the Code Rules, Lint, Formatter, Description and Title checks on every pull request. All of them must pass.

## 6. Write Commit Messages

- One line, in the imperative mood, such as `Add the Cursor harness`.
- Say what changes, not how you worked.
- Do not mix unrelated changes in one commit.

## 7. Open a Pull Request

1. Push your branch and open a pull request against `main`.
2. Title the pull request as `<TYPE>: <Summary>`: an upper-case type from the table below, an optional `(scope)`, then a capitalised summary of 72 characters or less with no final period. The title becomes the squash commit subject, and the Title workflow checks every open pull request against this rule.

   | Type | Use it for |
   |---|---|
   | `FIX` | A bug |
   | `FEAT` | A feature or CLI change |
   | `PERF` | Speed or memory only |
   | `DOCS` | Documentation only |
   | `REFACTOR` | No behavior change |
   | `TEST` | Tests only |
   | `BUILD` | Packaging, dependencies, CI and tooling |

   For example: `FIX: Retry the bridge after a dropped connection`, `FEAT(harness): Add the Cursor target`, `DOCS: Clarify the stdio setup`.
3. Fill in every section of the pull request template: the summary, the motivation with `Closes #<issue-number>`, the type of change, the test plan and the checklist. Say if you used AI tools (see [AI-Assisted Contributions](#ai-assisted-contributions)).
4. Open it as a draft until the checks pass and the work is ready for review.

## 8. Review and Merge

- A code owner reviews every pull request.
- Answer each review comment, and push fixes as new commits. Do not force-push after a review starts.
- Pull requests are squash-merged into `main`, so the pull request title becomes the commit message.

## AI-Assisted Contributions

You can use AI tools to write code, tests, docs and commits. These rules apply:

- Say in the pull request description which AI tools you used and for which parts.
- You are responsible for every line. Read, understand and test all AI-written code before you open the pull request.
- AI-written changes follow the same rules as all other changes: branch names, checks, commit style and code layout.
- A maintainer closes pull requests that contain sloppy or low-quality code, or that do not follow these rules.

## License of Contributions

Videre Plugin is licensed under the [GNU Affero General Public License v3.0](LICENSE). When you contribute, you agree that your contribution is licensed under the same license.
