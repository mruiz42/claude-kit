# Changelog

One entry per plugin release, as `## <plugin> <version>`. Bump `version` in the plugin's
`plugin.json` whenever you change it, because installs only update when the version changes.
CI checks that every plugin's current version has an entry here.

## dev-workflow 0.3.0
- Renamed the `implementer` agent to `worker`.
- Added tests for the docs-only write hook, plus CI (tests, `claude plugin validate`, changelog check).

## dev-workflow 0.2.0
- Shared agent rules live once in the skill instead of being copied into every agent.
- quick / standard / full tiers, chosen at the brief.
- Every brief must name the Verify commands; the review loop ends only when they pass and the review is clean.
- Review loop settings (`max_minutes`, `max_rounds`, `fix_threshold`, `code_review_level`) can be overridden in the brief.
- Review is split: the `reviewer` agent checks context, and the built-in `/code-review` hunts bugs over `BASE..HEAD`.
- A plugin hook keeps the investigator, planner, reviewer and validator writing only inside `docs/`.

## dev-workflow 0.1.0
- Ported from mruiz42/ctloop: investigator, planner, implementer, reviewer and validator agents, plus the workflow skill.

## core 0.1.0
- `project-kickoff` skill.
