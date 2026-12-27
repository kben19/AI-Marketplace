# Dispatching a fresh agent

One agent, one stage, one skill besides anime3d-pipeline. Split work by part only when the parts do not touch (hair and boots yes, collar and neck no).

## Brief

```
Character: <id>   Folder: <path>   Stage: <n name>
Load skills: anime3d-pipeline, <one stage skill>
Read first: STATE.md, character.json, <newest review>
Start from: work/<id>_v###.blend
Do: <one outcome, e.g. "replace the bangs and side locks; leave everything else unchanged">
Must hold: <the 2-4 constraints most likely to be broken here>
Known defects and dead ends: <from STATE.md>
Done when: <script result> and <named sheet> show <visible result>
Return: new master path, review sheet paths, what is still wrong, STATE.md updated
Do not: pass an owner gate, touch other parts, edit the skills
```

The brief must stand alone. "As discussed", "the usual style" and "fix the issues" mean nothing to a fresh agent: name the file, the view and the defect.

## Reviewer brief

Give a reviewer the model, `character.json`, the references and the previous sheets. Do not give the maker's explanation or claims, so that the review is not led by them. Load anime3d-qa only.

## Taking work back

Open the returned sheets yourself. A report that says "fixed" without a new sheet from the same view is not evidence.
