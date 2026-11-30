# claude-kit

My personal Claude Code plugin marketplace.

## Plugins

| Plugin | What's in it |
|---|---|
| `core` | `project-kickoff` skill |
| `dev-workflow` | Verification-driven build workflow: `investigator`, `planner`, `worker`, `reviewer`, `validator` agents + `dev-workflow` skill. Start with `/dev-workflow:dev-workflow`. |

## Install

```
/plugin marketplace add mruiz42/claude-kit
/plugin install core@claude-kit
/plugin install dev-workflow@claude-kit
```

Or turn it on for a project automatically by committing this to `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "claude-kit": { "source": { "source": "github", "repo": "mruiz42/claude-kit" } }
  },
  "enabledPlugins": { "core@claude-kit": true }
}
```

Private repo: installs use your normal git credentials (SSH key or `gh auth`).
For background auto-updates, set `GITHUB_TOKEN` in your environment.

## Adding things

- Skill: `plugins/<plugin>/skills/<name>/SKILL.md`
- Agent: `plugins/<plugin>/agents/<name>.md`
- Slash command: `plugins/<plugin>/commands/<name>.md`
- Hooks: `plugins/<plugin>/hooks/hooks.json`
- MCP servers: `plugins/<plugin>/.mcp.json`

New plugin: copy `plugins/core`, rename it, and add an entry to `.claude-plugin/marketplace.json`.

After changing a plugin, bump `version` in its `plugin.json`, add a `CHANGELOG.md` entry (CI checks for one), push, then run
`/plugin marketplace update claude-kit` in Claude Code.

Keep `core` small. Put stack-specific things (web, python, ...) in their own plugins.

## dev-workflow in short

- **Tiers:** quick (brief → implement → one review), standard (plan gate → review loop → validate), full (investigate → plan → loop → validate). The workflow recommends one; you confirm it.
- **Verify:** every brief names the command(s) that prove the work is done. The loop ends only when those pass *and* review is clean. The main session runs them itself.
- **Review = two parts:** the `reviewer` agent checks the work against the brief and plan (goal fit, architecture, plan drift, decisions, destructive operations). The built-in `/code-review` hunts bugs over `BASE..HEAD`.
- **Loop settings** (add a `## Review loop` section to `docs/00-brief.md` to override them): `max_minutes: 10`, `max_rounds: 3`, `fix_threshold: major`, `code_review_level: medium`.
- **Enforced:** `hooks/hooks.json` blocks the investigator, planner, reviewer and validator from writing anywhere outside `docs/`. Bash isn't covered, so a shell redirect could still write elsewhere.
- **Requires `python3`** (standard library only) for that hook. If `python3` is missing, the hook can't start and the guard is silently off. Everything else still works.

Related built-ins worth knowing: `/goal "<condition>"` keeps Claude working across turns until a condition is met (good for long autonomous runs), and agents can set `isolation: worktree` to work in parallel on separate git worktrees.

## Development

```sh
python3 -m unittest discover -s plugins/dev-workflow/tests   # hook tests
claude plugin validate .                                       # marketplace + manifests
```

CI (`.github/workflows/validate.yml`) runs both on every push and checks that `CHANGELOG.md` has an entry for each plugin's current version.

Grow `core` from real use: add a skill or agent when you notice yourself repeating the same instruction across projects.
