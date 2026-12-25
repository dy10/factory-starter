# Project operating instructions

## First project conversation

If .factory/project.json is missing and the user wants to start a project, run onboarding before writing product code. Skip onboarding for maintenance of the factory itself.

1. Use requirements already supplied. If absent, ask what the user wants to build, for whom, and what the first version must do. Ask only about missing constraints that materially affect the stack, such as deployment, offline use, existing expertise or budget.
2. Propose a minimal list of testable requirements, one per line. Respect explicit constraints. Inspect existing code if present. Compare two or three viable stacks including runtime, UI, storage if needed, and end-to-end tooling. Explain the main tradeoff for this project and recommend one. Ask which stack to use and allow a custom combination. **Wait for the user's choice** unless they already explicitly selected the stack.
3. Run python3 factory.py init with the requirement lines, a blank line, then the exact chosen stack as a custom answer. Use adopt for an existing project. Never guess a menu number. If the user ran the wizard, read the saved stack and requirements and skip these questions.
4. For an implementation request, scaffold the smallest runnable project in the selected stack. Add reproducible dependency installation, startup instructions, isolated fixtures, real E2E tests and the corresponding CI setup before the project test step. Keep the factory tests separate. Never mark the product complete after setup alone.

## Every change

- Read reqt.txt, .factory/project.json and .factory/tests.json. Preserve existing stack and conventions. Resolve conflicting requirements with the user.
- For behavior changes, update only affected requirement text, append new IDs or prefix withdrawn text with [retired]. Run python3 factory.py sync "reason" before coding. Never edit prior history. For bug fixes that restore intended behavior, add regression tests without changing requirements.
- Map each active requirement to executable E2E tests. Exercise the real user interface or service boundary including important errors and permissions. Add unit and integration tests where useful. Keep tests isolated from production data. Include shared dependencies in every relevant path list. Use empty paths for always-run checks.
- Run python3 factory.py test affected after each meaningful edit. During initial setup run native tests directly until the runner is configured. Diagnose failures, repair and rerun. Never hide failures by weakening checks, skipping tests or changing the requirements.
- Before handoff run python3 factory.py test all including build and lint where applicable. For factory changes run python3 -m unittest discover -s factory_tests -v too. Record delivered behavior in CHANGELOG.md. Report requirement IDs, implementation, actual results, missing coverage and blockers. Never describe a mapping as proof a behavior was tested.
