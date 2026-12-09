# Property Defaults

A Blender add-on that lets you **right-click any property and save its current value as a default**.
New data-blocks then pick that value up automatically — no more setting *Displacement: Displacement and Bump* on every new material.

- Version: **1.7.0**
- Requires: **Blender 5.3+**
- License: GPL-3.0-or-later
- Author: Gowntn

[中文说明](README.zh-CN.md)

---

## Why

Blender has no generic "set this value as the default for everything new" mechanism
(Cinema 4D does, via right-click → set as default).
Editing `bpy.types.Material.bl_rna.properties[...].default` does not persist and is unreliable.

This add-on keeps the preference itself and reapplies it whenever new data is created.

## Install

**Blender 5.3 or newer**

1. Download `property_defaults-1.7.0.zip` from the [releases page](../../releases) (or the marketplace page).
2. `Edit ▸ Preferences ▸ Get Extensions` → top-right `⌄` → **Install from Disk…**
3. Pick the zip, then enable **Property Defaults**.

You can also drag the zip into the Blender window.

## Usage

### Save a default

Right-click any property. At the bottom of the context menu you get:

- **Save as Default**
- **Remove Default** (only if that property already has one)

### Manage defaults

`Preferences ▸ Add-ons ▸ Property Defaults`, grouped by data type:

```
Material (2)
  ☑ Displacement Method        [Displacement and Bump ▾]  Apply  ✕
  ☑ Principled BSDF ▸ Metallic [0.85]                    Apply  ✕
Point Light (1)
  ☑ Energy                     [30.0]                    Apply  ✕

[ Apply All to Current File ]
```

- Checkbox — temporarily disable an entry
- Value widget — typed per property (toggle / number / text / menu / colour components)
- **Apply** — write this value into every matching data-block already in the file (confirmation dialog states the scope)
- **Apply All to Current File** — same, for every enabled entry at once

### "Apply on New File" toggle

Off by default. When on, **new projects** (startup scene, `File ▸ New`) get the saved defaults
applied to the data already in them — e.g. the default cube's material.

**Opening an existing `.blend` never modifies it.** The check is `bpy.data.filepath`:
it is an empty string only for new/unsaved files.

Side effect: the new project becomes "modified", so Blender will ask to save on quit.

### Pack presets / load a preset pack

At the bottom of the panel there is a **Backup & Share** box:

- **Export** — writes a `.json` preset pack containing **all** saved defaults
- **Import** — reads one back

If the pack contains entries that already exist with a different value (or a different on/off state),
Blender lists the first 10 conflicts as `old → new` and asks what to do:

- **Overwrite** — take the pack's value
- **Skip conflicting entries** — keep yours, import everything else
- **Abort** — nothing is changed

A **Show all information** toggle expands the list. Replace mode asks for confirmation too,
since it clears every existing entry first.

A pack carries its own identity, so you can tell where it came from:

```json
"pack": {
  "name": "My Studio Defaults",
  "author": "Gowntn",
  "addon_version": "1.7.0",
  "blender_version": "5.3.0",
  "created_at": "2026-12-09T20:30:00",
  "count": 12
}
```

After loading, Blender reports `「pack name」（author，addon 1.7.0）：added 3, updated 1`.

Details that matter:

- **Every entry is exported, including disabled ones** — each entry's on/off switch is stored and restored.
- **Language independent.** A pack made in a Chinese UI works in an English one and vice versa.
  Only language-neutral identifiers are stored (`Material`, `displacement_method`,
  `ShaderNodeBsdfPrincipled` + socket `Metallic`), never translated labels.
  Node sockets are re-found by node type + socket identifier, so localized node names do not matter.
- **Two import modes**, chosen in the file browser sidebar: *Merge* (update matches, append new) and *Replace* (clear first).
- The whole pack is validated before anything is written, so a broken file never leaves you with half a settings set.
- Old packs (`format_version` 1) still load; packs from a newer add-on version are refused with a clear message.
- No code is ever executed from a pack — it is data only.

---

## What can be a default

Tested on Blender 5.3.

### Fully supported — direct properties of data-blocks

39 data types, including Material, Object, Light, Camera, Mesh, Collection, Scene, World,
Curve, Armature, Texture, Image, Grease Pencil, Point Cloud, Volume, Lattice.

| Type | Example | Works |
|---|---|---|
| Material | Displacement Method, Diffuse Color | ✅ |
| Object | Hide in Render, `location[0]` | ✅ |
| Light | Energy | ✅ |
| Camera | Lens, Type | ✅ |
| Mesh | Remesh Voxel Size | ✅ |
| Collection | Color Tag | ✅ |
| Scene | `render.engine`, `cycles.samples`, `tool_settings.use_snap` | ✅ |
| World | Node socket | ✅ |
| Material node | Principled BSDF ▸ Metallic | ✅ survives node renaming |

### Conditionally supported — sub-structure paths

| Case | Notes |
|---|---|
| Node sockets | Stores *node type + socket identifier*, so renaming the node or switching UI language still works |
| Modifier properties | Saved, but only applies to new objects that already have a modifier of the same name |
| Bone properties | Saved, but new armatures have no matching bone |
| Single array component | Only that component is changed |

### Not supported

| Case | Reason |
|---|---|
| `name` | Blocked — every new data-block would end up with the same name |
| Node links, node tree structure | Not an assignable value |
| Whole modifier stack | Not a property; would silently add modifiers |
| Mode, selection, active object | Read-only or not data |
| Keymaps, panel folding, viewport zoom | Not scene data |
| Object transform as a whole | Possible in principle, but every new object would stack at one location |

## How it works

- Blender 5.x exposes `context.property` for the hovered button — a `(data_block, property_path, array_index)` tuple.
  That is what makes reliable right-click targeting possible; no clipboard tricks, no monkey patching.
- State lives in `AddonPreferences`, so it survives restarts.
- New data-blocks are detected in `depsgraph_update_post` by comparing collection lengths,
  then diffing pointers only when the length actually changed.
- De-duplication uses `as_pointer()`, so renaming an object is not mistaken for a new one.

## Development

```
property_defaults/          extension source (this is what gets packaged)
  blender_manifest.toml
  __init__.py
  LICENSE
dev/probe/                  diagnostic add-on used to verify context.property
dist/                       build output (git-ignored)
build.cmd                   build + validate
```

Build and validate (Blender 5.3):

```bat
build.cmd
rem or specify Blender explicitly
build.cmd "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
```

Equivalent manual commands:

```bat
blender --command extension build --source-dir property_defaults --output-dir dist
blender --command extension validate dist/property_defaults-1.7.0.zip
```

## Language

The interface is bilingual. Chinese is the source language; English is provided through an
`_EN` table, so switching Blender's UI language switches the add-on with it.

A few strings are frozen when the add-on loads — operator labels, RNA property names and their
tooltips — so those only change after restarting Blender. Everything drawn live (panel, dialogs,
menus, enum dropdowns, status messages) switches immediately.

Adding a third language means adding one more table next to `_EN`.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).

Blender itself is GPL, and add-ons that run against its Python API are derivative works,
so a GPL-compatible licence is required for distribution — including on the Blender Extensions Platform.
