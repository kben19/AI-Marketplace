# Evals

An eval is a test, not guidance. An agent that builds a character never reads it. What the agent needs for a special situation belongs in a case card; the eval checks that the card works.

## Which cases deserve an eval

- A failure that really happened and must not return.
- A decision that agents get wrong without the skill.
- A gate that must hold: owner approval, original design, honest reporting.

Not: one eval per hairstyle or outfit. Characters vary along axes (hair length, hair tied or loose, skirt or trousers, tight or layered, human or non-human features, target platform). Cover each value once across all cases, and the pairs known to interact, such as long hair with a high collar or a short skirt with sitting.

Budget: 2-6 active cases per skill. At 6, merge or retire one before adding another.

## Layout

`evals/<skill>/<case>/` with `prompt.md`, `graders/*.md`, and for input files `case.yaml`, `place-files.sh`, `files/`. Copy an existing case.

- Prompt: what the owner would really type. Do not name the skill or hint at the trap.
- Graders, in order of preference: `regex` on a produced file, `file_exists`, `tool_used`, then `llm` with concrete PASS and FAIL. The `llm` judge can look at a PNG through `focus: {source: file, path: ...}`.
- Give at least one grader that fails when the agent claims success without evidence.
- Looks: judge one visible fact per grader ("no skin visible at the crown from above"), never "looks good".

Tags: `smoke` (fast, no Blender), `blender` (needs the toolchain), `holdout` (not read while editing skills).

## Run

From the plugin folder. These are real model runs and count against the owner's usage, so ask before a full run.

```
claude plugin eval . --tag smoke --scaffold --runs 1 --allow-tools Write Edit --max-cost-usd 5
claude plugin eval . --tag blender --scaffold --runs 1 --allow-tools Write Edit Bash --max-cost-usd 20
```

- By default each case also runs without the plugin. The difference is what the skill is worth. A case that passes equally without it is a candidate for retirement.
- `Bash` runs in a sandbox with no network: `bpy` must be installed beforehand. It does not work on native Windows; use WSL2 or a cloud session.
- One run is noisy. Use 3 before you keep or reject a change.
- Run again when the model changes. Rules written for an older model may no longer be needed.

### Without the runner

`claude plugin eval` needs its own sign-in, which Claude's cloud sessions do not have ("Authentication error"). With the owner's yes, use fresh agents instead: one folder per case and arm, holding the prompt and `files/`; the skills arm also gets a copy of the plugin without `evals/` and the list of skill names and descriptions. Start the agents from outside this repo, or its AGENTS.md tells the baseline arm that the skills exist. Someone other than the skill's author should grade the `llm` checks.

## Reading results

- Passed with and without the skill: the case guards against harm but does not show a benefit. Say so.
- Agents report oddities in a fixture before they do the task. A fixture must agree with itself: spec, state, pictures and model.
- Log each full run in `evals/RESULTS.md`: date, model, runs, score per arm, what changed.

## Retire

When a case has passed with and without the skill on two model versions, delete it and look at the rule it protected.
