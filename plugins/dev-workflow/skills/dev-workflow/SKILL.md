---
name: dev-workflow
description: Runs a gated, verification-driven build workflow with subagents (investigator, planner, implementer, reviewer, validator). Sizes the process to the task (quick / standard / full), loops implement↔review until the Verify commands pass and review is clean, within a configurable time and round cap. Use when the user gives a build task or says "dev-workflow".
---

# Dev Workflow

The main session runs this workflow and hands each stage to a subagent: `investigator`, `planner`, `implementer`, `reviewer`, `validator`. Every agent has this skill preloaded, so the rules below reach them without being repeated in each agent file.

Core idea: **every task has a runnable check (Verify), and loops end on evidence, not on an agent saying "done".**

## Rules for every agent
1. **Keep the mission in view.** Before you start, read `docs/00-brief.md`: why we're doing this, the goal, how, and how we verify it. Re-check your work against it before you finish. If the brief is missing, stop and ask for it.
2. **Don't guess.** If anything is unclear, stop and ask.
3. **Don't choose tradeoffs alone.** If a tradeoff isn't settled by a constraint in the brief, lay out the options and ask.
4. **How to ask.** You can't talk to the user directly. Put questions in an `## Open questions` section at the top of your output, each with options and your recommendation. If a question blocks you, stop and return. Don't continue on an assumption.
5. **Stay in your role.** Hand off to the next agent instead of doing its job. Doc-producing agents can only write inside `docs/` (enforced by a hook).
6. **Evidence over claims.** Any statement that something works must come with the command you ran and its actual output.
7. **Keep returns short.** Put the detail in your doc; return 5 lines or fewer plus open questions, so the main session's context stays clean.

## Rules for the main session
- **Handoffs carry context:** each prompt names the docs to read, what the user just approved or decided, and the exact deliverable.
- **Open questions stop the line.** Put them to the user with AskUserQuestion, one decision per question, recommended option first. Record answers in the brief or plan, then continue.
- **Log the user's guidance:** append a row to `docs/guidance-log.md` whenever the user approves, corrects, or decides something.
- **Run Verify yourself.** Never accept an agent's word that tests pass; run the brief's Verify commands in the main session.
- After each stage, tell the user in 5 lines or fewer what came back and what you need from them.

## Stage 0: Preflight, brief and tier (main session)
Preflight: tools, repo state (`git status`), stack, and how tests/the app are run. Then ask the user, one question at a time with a recommendation each, and write `docs/00-brief.md`:

- **Why**, **Goal**, **How**, **Constraints**, **Out of scope**
- **Verify** (required): the exact command(s) that prove it works, with what passing looks like. E.g. `uv run pytest -q` → all pass; `curl -s localhost:8000/health` → `{"ok":true}`. If no check is possible yet, the first implementation step is to create one.
- **Tier**: quick / standard / full (see below). Recommend one; the user confirms.
- **Review loop**: only if the user wants to change the defaults below.

→ **GATE: the user approves the brief.** (For the quick tier, Goal + Verify + Tier is enough.)

## Tiers

| Tier | When | Stages |
|---|---|---|
| **quick** | Small, well-understood change (a function, a fix, a config tweak) | 0 → 3 → 4 with `max_rounds: 1` |
| **standard** | A feature in a known stack | 0 → 2 (plan gate) → 3 → 4 → 5. Run 1 only if the planner flags unknowns. |
| **full** | New project, unfamiliar tech, or risky change | 0 → 1 (gate) → 2 (gate) → 3 → 4 → 5 → 6 |

Recommend the smallest tier that fits. If a quick task turns out bigger than expected, stop and propose moving up a tier.

## Stage 1: Investigate (full tier, or when the planner asks)
Launch `investigator` → `docs/01-investigation.md`. Present the summary, key findings and open questions.
→ **GATE: the user approves the investigation.**

## Stage 2: Plan (standard, full)
Launch `planner` with the brief, the investigation if any, and user decisions → `docs/02-plan.md`. Present the architecture, each decision with pros/cons and the recommendation, and the risks.
→ **GATE: the user approves the plan**, including their picks on open decisions. No code before this.

## Stage 3: Implement (first build, not timed)
`git init` if needed. Note the starting commit: `git rev-parse HEAD` → `BASE` (record it in the guidance log). Launch `implementer` with the plan (or, in the quick tier, the brief). It runs Verify after each slice and commits each working step. Then run Verify yourself and report the result.

## Stage 4: Implement ↔ review loop
### Settings (defaults; the brief's `## Review loop` section overrides any of them)
```
max_minutes: 10          # wall-clock cap; timer starts when the first review starts
max_rounds: 3            # review→fix cycles
fix_threshold: major     # fix blocker+major in the loop; minors are listed, not fixed
code_review_level: medium  # level for the built-in /code-review (low|medium|high); never max unless the user asks
```

### Each round
1. First round only: `LOOP_START=$(date +%s)`.
2. **Context review:** launch `reviewer` (fit with the brief, architecture, plan drift, decisions, destructive operations). It writes `## Context review` in `docs/04-review.md`.
3. **Bug review:** run the built-in code review yourself with the Skill tool: `code-review` with args `<code_review_level> <BASE>..HEAD`. It starts its own subagents, so it can't run inside an agent. Always pass the explicit range; without it, a repo with no `main` branch gets only the last commit reviewed. Make sure the implementer's work is committed first, because the range doesn't include uncommitted changes. Replace the `## Bug review` section of `docs/04-review.md` with its findings.
4. **Run Verify.**
5. Decide:
   - **Done:** Verify passes AND no findings at or above `fix_threshold` → exit the loop.
   - **Open questions** → stop the loop and ask the user (the clock keeps running).
   - **Otherwise** → launch `implementer` with the findings at or above `fix_threshold` plus any Verify failure. In-loop fixes don't need user approval. Next round.
6. **Before starting any new agent**, check the caps: `echo $(( $(date +%s) - LOOP_START ))` against `max_minutes*60`, and the round count against `max_rounds`. If either is reached, don't start another agent (a running one is allowed to finish, so code is never left half-edited) and stop.
7. **No progress:** if a round repeats the same findings or the same Verify failure as the last, stop and ask the user.

When the loop ends, report: rounds run, time used, findings fixed, findings remaining (with severity), the last Verify output, and why it stopped (done, questions, time cap, round cap, no progress).
→ **GATE: the user approves moving on**, or says how to handle what's left.

## Stage 5: Validate (standard, full)
Launch `validator` → `docs/05-validation.md`. Present the verdict and failures. Walk the user through each manual check one step at a time and record what they see. Failures go back to the `implementer` only with the user's approval, then the validator runs again.

## Stage 6: Wrap up (full; brief summary for others)
Give the user a walkthrough they can present: architecture, key decisions and tradeoffs, current status, what you'd do next.
