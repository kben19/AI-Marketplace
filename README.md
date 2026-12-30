# AI Marketplace

AI skills, grouped into plugins. Each plugin is a set of skills that work together, with scripts and evals.

| Plugin | What it does | Status |
|---|---|---|
| [anime-character-3d](plugins/anime-character-3d/README.md) | Original 3D anime characters from 2D art to game, VRM and VRChat files | 0.2, draft |

## Use

Claude Code:

```
/plugin marketplace add kben19/AI-Marketplace
/plugin install anime-character-3d@kben19-ai-marketplace
```

Any other agent: clone the repo and point it to [AGENTS.md](AGENTS.md).

## Change

Read [docs/skill-standard.md](docs/skill-standard.md), then run `python3 tools/lint_skills.py` before each commit.
