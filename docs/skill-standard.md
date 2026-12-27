# Skill standard

How skills in this repo stay accurate over many iterations without growing.

## Four layers, loaded at different times

| Layer | Holds | Who reads it, when | Limit |
|---|---|---|---|
| `SKILL.md` | purpose, done-when, constraints, workflow, pointers | the working agent, on every use | 120 lines |
| `references/` | how-to for one topic | the working agent, when the step needs it | 200 lines each |
| `references/cases/` | one situation that needed its own solution | the working agent, when a tag matches | 40 lines each |
| `scripts/` | anything measurable or repeatable | run, not read | |
| `evals/` (plugin root) | tests of the above | the test runner and whoever edits skills, never the working agent | 2-6 active cases per skill |

`lessons.md` in each plugin is the raw log that feeds these layers.

**Cases and evals are two different things.** A case card tells the agent what to do in a special situation. An eval checks whether the agent does it. If agents read the evals while working, the evals stop measuring anything, because the agent has seen the answers.

## SKILL.md shape

1. Frontmatter: `name` equal to the folder, `description` in the third person: what it does and "Use when ...". At most 600 characters, because all descriptions are always loaded.
2. **Purpose** and **Done when**, one line each. "Done when" must be checkable.
3. **Constraints:** what must always or never happen, with the reason where it is not obvious.
4. **Workflow:** numbered, naming the scripts.
5. **Load when needed:** links to references, one level deep.

Leave out what the model already knows. Each reference opens with a `Basis:` line that says whether its content was tested in this project or is general practice.

## Growth rules

- A lesson seen once goes to `lessons.md`. Seen twice, it is promoted to the lowest level that solves it: script, check, case card, reference, constraint.
- At a limit, merge or delete. Limits are not raised.
- Coverage grows by adding case cards, which cost nothing until opened, not by adding rules.
- A rule that no eval or lesson supports is a candidate for deletion.

## Accepting a change

1. An eval shows the problem (it fails before the change).
2. The change makes it pass, and no other case of that skill drops.
3. The `holdout` cases, which the editor did not read, do not drop.
4. The owner merges.

Compare each case with and without the plugin. A skill that adds nothing over the bare model should be cut.
