# Changelog

All notable changes to this project.
Format based on [Keep a Changelog](https://keepachangelog.com/); versioning is [SemVer](https://semver.org/).

## [1.7.4] — 2026-12-10

### Changed
- **Replaced the `depsgraph_update_post` handler with a lightweight timer.**
  New data-blocks are now detected by a 0.25 s poll that only compares collection lengths;
  nothing runs during depsgraph evaluation any more. Behaviour is unchanged: new materials,
  lights and objects still pick up their defaults within a fraction of a second.
- Removed the install section from the store description (the platform installs extensions itself).
- Manifest tags reduced to `User Interface` (dropped `Material` and `Pipeline`).
## [1.7.3] — 2026-12-09

### Fixed
- **Deleted defaults came back after restarting Blender.** Add-on preferences never set
  `bpy.context.preferences.is_dirty`, and Blender only writes the preference file on exit when
  that flag is set — so every change made in the panel (delete, edit value, toggle, toggle the
  auto-apply switch, import) was silently discarded. Measured on Blender 5.3:

  | change | sets dirty |
  |---|---|
  | a regular preference (e.g. UI scale) | yes |
  | an add-on preference (bool / collection / item) | **no** |

  The add-on now marks the preferences dirty explicitly after every mutation, and via `update`
  callbacks on the editable item properties.
## [1.7.2] — 2026-12-09

### Fixed
- **Blender Extensions Platform rejected the manifest**: an empty `[permissions]` table is not
  accepted — every permission needs a key and a reason (max 64 characters).
  The add-on now declares `files` with a short justification, since it reads and writes the
  preset-pack `.json` files the user picks in the file browser.
## [1.7.1] — 2026-12-09

### Fixed
- Import crashed with `AttributeError` because a dynamic enum cannot use a string `default`
- `_PENDING_IMPORT` assigned without `global`, so imports silently applied nothing

## [1.7.0] — 2026-12-09

### Added
- **Fully bilingual interface.** Every user-visible string — panel labels, buttons, tooltips,
  dialogs, menus, enum labels and status reports — now follows the UI language.
  Chinese stays the source language; English comes from an `_EN` table (130 entries).
  Switching Blender's language updates the panel immediately, except for a few strings that
  RNA freezes at load time (operator `bl_label`, property names, tooltips).
- The two import-mode dropdowns are dynamic enum callbacks, so their labels follow a live
  language switch.

### Notes
- Adding another language only needs one more table next to `_EN`.

## [1.6.0] — 2026-12-09

### Added
- **Conflict warning before importing.** When a pack contains an entry that already exists with a
  different value — or the same value but a different on/off state — a dialog lists the first 10
  conflicts with `old → new`, and offers three choices:
  - **Overwrite** — take the pack's value
  - **Skip conflicting entries** — keep yours, import the rest
  - **Abort** — change nothing
  A **Show all information** toggle expands the list beyond the first 10.
- Replace mode now asks for confirmation, since it clears every existing entry first.

### Changed
- Panel buttons shortened to **Export** / **Import** (`导出` / `导入`), and they follow the UI language.

## [1.5.1] — 2026-12-09

### Fixed
- **Crash on export** (`NameError: name 'bl_info' is not defined`). Blender deletes the module-level
  `bl_info` when loading an add-on as an extension (`addon_utils` uses the manifest instead),
  so any runtime reference to it fails. The add-on no longer ships `bl_info` at all; version and
  author now live in module constants.
- This also removes Blender's "has a bl_info which will be ignored" warning on enable.

### Added
- The export dialog pre-fills a default file name: `属性默认值-预设-YYYY-MM-DD.json` in a Chinese UI,
  `Property Defaults-Preset-YYYY-MM-DD.json` otherwise. Still fully editable.

### Changed
- Manifest display name and tagline are now bilingual — the add-on list and extension listing are
  read straight from `blender_manifest.toml`, which has no per-language variant:
  - name: `Property Defaults (属性默认值)`
  - tagline: `右键保存任意属性为默认值 / Right-click to save property defaults`

## [1.5.0] — 2026-12-09

### Added
- Preset packs now carry their own identity: `pack.name` (from the file name), `author`,
  `addon_version`, `blender_version`, `created_at` and `count`. The completion message shows them.
- Every entry is exported, including disabled ones; each entry's on/off state is stored and restored.

### Changed
- Panel buttons renamed to **Pack Presets…** / **Load Preset Pack…**; the box is now "Backup & Share".
- Import is two-phase: the whole pack is validated first, and nothing is written if it contains no usable entry,
  so a broken file can no longer leave a half-restored state.
- Import rejects packs whose `format_version` is newer than the add-on, instead of silently misreading them.
- Import tolerates a UTF-8 BOM (files saved by Notepad).

### Verified
- Pack portability across UI languages, both directions: a pack made with Chinese node names applies
  correctly on materials created under an English UI, and vice versa. Only language-neutral identifiers
  are stored (`Material`, `displacement_method`, `ShaderNodeBsdfPrincipled` + `Metallic`).

## [1.4.0] — 2026-12-09

### Added
- **Export / import settings**: write every saved default (plus the auto-apply toggle) to a `.json` file and read it back.
- Import offers two modes: *Merge* (update matching entries, append new ones) and *Replace* (clear existing entries first).
- A *Backup & Migrate* box at the bottom of the preferences panel hosts both buttons, and is available even when no defaults exist yet.

### Notes
- The exported file is UTF-8 with indent, so it stays readable and diff-friendly in version control.
- A `format` field guards against importing unrelated JSON; malformed entries are skipped and counted in the completion report.

## [1.3.0] — 2026-12-07

### Added
- Restored an explicit **Apply** button on every row.
- **Apply All to Current File** button at the bottom of the panel.
- Confirmation dialogs that state the target type, how many data-blocks are affected, and that the change cannot be undone with Ctrl+Z.
- `name` is now blocked: saving names as defaults would give every new data-block the same name.

### Changed
- The automatic toggle now only affects **new projects**. Opening an existing `.blend` is never modified
  (guarded by `bpy.data.filepath` being non-empty).
- Toggle renamed to *Apply on New File* to match the actual behaviour.

### Removed
- Automatic re-apply on every value edit (it could rewrite large files on each keystroke).

## [1.2.0] — 2026-12-07

### Added
- Support for **node socket** properties such as Principled BSDF ▸ Metallic, stored as
  *node type + socket identifier* so node renames and UI language changes do not break them.
- Support for sub-structure paths in general (`render.engine`, `cycles.samples`, modifier settings).

### Fixed
- Paths under a node tree resolve against the tree, not the owning ID.
- `tree.id_data` on an embedded node tree returns the tree itself, so the owning data-block is looked up instead.
- Duplicate entries were created when the right-click context reported a node tree instead of the material.

## [1.1.0] — 2026-12-07

### Added
- Panel grouped by data type, with inline editing per row.
- Live translation of type names, property names and enum items (follows the UI language).
- Auto-apply toggle.

### Fixed
- Crash on install: `'_RestrictData' object has no attribute 'bl_rna'`. Initialization is now deferred
  until `bpy.data` is accessible again.
- `array_length` does not exist on enum properties, which silently aborted every enum default.

## [1.0.0] — 2026-12-07

### Added
- Right-click → **Save as Default** for any writable property.
- Preferences list with per-entry value editing, enable/disable and delete.
- Automatic application to newly created data-blocks.
- De-duplication by pointer, so renamed data is not mistaken for new data.
