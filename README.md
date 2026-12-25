# AI software factory starter

Clone a fresh copy per project. Requires Git and Python 3.10+ with no Python packages to install.

```sh
git clone /path/to/factory.bundle my-project
cd my-project
git remote remove origin
python3 factory.py init
```

Use the template repository URL or local directory in place of the bundle path if preferred. Removing origin disconnects your copy from the template. Git clone itself does not run the wizard. On Windows use `py -3` in place of `python3`.

## Start a project

Enter one requirement per line, then a blank line. For example, enter these two lines and press Enter twice.

```text
Users can track expenses on Android and iOS.
Users can categorize expenses while offline.
```

The wizard shows stack options with reasons. Choose a number, type a custom combination, or enter q to cancel. Suggestions use local keyword matches and can miss constraints or negation. Review the results, especially offline, hosting and privacy needs. No requirements are sent to a service by the wizard.

Alternatively run `python3 factory.py init --from-file brief.txt` with one plain requirement per line. For existing projects use `python3 factory.py adopt` in the project root after copying factory.py and merging the agent instructions. Existing reqt.txt must use the numbered format below.

**With Codex**, you can also open a fresh clone and say “Start a project for tracking expenses offline on Android and iOS. Help me choose the stack.” AGENTS.md directs the agent to discuss tradeoffs and wait for your selection.

The wizard writes project metadata and an empty suite list. It does not install frameworks or generate an app. To start implementation in your coding agent, ask “Implement reqt.txt using the saved stack. Follow AGENTS.md, configure CI and run the tests.”

## Change a requirement

Edit reqt.txt in place, keeping IDs in order. Append new IDs. Retire a requirement by adding [retired] after its colon.

```text
REQ-001: Users can track expenses on Android and iOS.
REQ-002: Users can categorize expenses while offline.
REQ-003: Users can export expenses to CSV.
```

Run `python3 factory.py sync "Add CSV export"`. Commit reqt.txt, reqt-history.md and .factory/ together. The snapshot in project.json tracks the previous text for the next sync. Keep secrets out of these files.

## Configure checks

Replace the empty list in .factory/tests.json with suites for your stack. Example for a project with Playwright installed locally and an npm build script:

```json
[
  {
    "kind": "e2e",
    "requirements": ["REQ-001", "REQ-002"],
    "paths": ["src/expenses/*", "tests/expenses.spec.ts"],
    "command": ["npx", "--no-install", "playwright", "test", "tests/expenses.spec.ts"]
  },
  {
    "kind": "check",
    "requirements": [],
    "paths": [],
    "command": ["npm", "run", "build"]
  }
]
```

Commands are argument arrays executed from the project root. Review them before running an unfamiliar clone. Use test runners that fail on zero tests. Each active ID needs an e2e mapping. Mapping checks cannot verify assertion quality. Add separate suites for unit, integration, lint and build checks as applicable.

- `python3 factory.py validate` checks the snapshot and mappings. The status and coverage commands show the same summary. Missing mappings and empty suites return a failure.
- `python3 factory.py test affected` inspects staged, unstaged and untracked files against HEAD. It runs matching suites, suites sharing their requirement IDs and suites with empty paths. Patterns use Python fnmatch with * matching across directories. Include shared dependencies in all relevant suites. Unknown paths, no changes, or unavailable Git history trigger the full suite.
- `python3 factory.py test all` runs all registered commands. The agent runs checks after edits. There is no background file watcher. GitHub Actions runs the full suite on push and pull request once initialized. Add stack-specific dependencies to the workflow during implementation.

## Verify the starter

`python3 -m unittest discover -s factory_tests -v` exercises the wizard, history, safeguards and test selection in disposable projects. Run it from the repository root.
