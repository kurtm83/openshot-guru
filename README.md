# openshot-guru

Courier repository. It exists so OpenWork can import the `openshot-guru` skill
through its GitHub marketplace importer, which reads the whole skill (including
the 16 KB inspector script) without the content passing through a chat.

Layout is the standard Claude/OpenCode marketplace shape:

```
.claude-plugin/marketplace.json
.claude-plugin/plugin.json
skills/openshot-guru/
  SKILL.md
  references/gui-map.md      panel and field names, timeline reading, menus
  references/traps.md        eight measured traps, each with a proof command
  references/diagnose.md     symptom -> cause -> fix, GUI action -> .osp field
  references/curriculum.md   ten ordered lessons for the GUI
  scripts/inspect_project.py one-pass structural diagnosis of any .osp
```

The skill teaches and troubleshoots the **OpenShot Video Editor GUI** (3.4 with
libopenshot 0.5.0). Its findings were measured on a Windows install; the
behaviours are properties of that libopenshot build, so they reproduce on any
install of the same versions.

Once the skill has been imported into OpenWork this repository has served its
purpose and can be deleted.
