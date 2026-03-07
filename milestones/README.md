# Milestones

The `milestones/` directory is ClawNeuro's durable execution-state layer.
It keeps milestone scope, stage, blockers, and issue sequencing explicit for future Codex sessions and human contributors.

This system exists to keep project governance aligned with ClawNeuro's core identity:

- standards-native
- local-first
- reproducibility-first
- BIDS/NWB-centered
- benchmark-gated
- permissive-core licensed
- academically citable
- reviewable by scientists and research software engineers

## File Roles

- `CURRENT_MILESTONE.md` is the authoritative summary of the current milestone, stage, status, blockers, next unresolved issue, exit checklist, and next milestone.
- The active milestone file referenced from `CURRENT_MILESTONE.md` holds the detailed objective, scope, quality gates, risks, artifacts, and progress log for the current milestone.
- `templates/MILESTONE_TEMPLATE.md` is the required structure for creating or refreshing milestone files without inventing a new schema.

## Stage Vocabulary

- `Ready`: the milestone is active and the next unresolved issue is ready to begin.
- `In Progress`: implementation work for the current milestone is actively underway.
- `Validation`: milestone work is implemented and the session is focused on verification, artifact checks, and closeout.
- `Blocked`: progress is paused by an explicit blocker that should be recorded in both milestone files.
- `Complete`: the milestone exit criteria are satisfied and the next milestone should be activated immediately.

## Operating Protocol

1. Read `milestones/CURRENT_MILESTONE.md` before any substantive work.
2. Read the active milestone file referenced there before deciding what to do next.
3. Treat the first unchecked in-scope issue in the active milestone as the next unresolved issue unless the user explicitly redirects the session.
4. Do not ask the user for next steps when the milestone files already define them.
5. At the end of every substantive session, update both `CURRENT_MILESTONE.md` and the active milestone file so future sessions inherit accurate state.
6. Advance to the next milestone as soon as the current milestone exit criteria are satisfied.

## Progress Logging Rules

- Record only facts observed in the current session or facts directly visible in the repository.
- If prior completion is inferred from existing repository state, say so explicitly instead of inventing a historical narrative.
- Keep detailed progress, blockers, and stage notes in `milestones/`, not in `AGENTS.md`.

## Queue Boundary

Milestone tracking follows the numbered issue queue defined in `docs/issue-map.md`.
Do not invent a numbered milestone issue for `neuro-orchestrator` unless the repository later adds a dedicated issue spec for it.
