# Property Defaults — Documentation

Blender has no generic way to make a value the default for everything created later.
This add-on adds one: right-click any writable property, save its current value as a default,
and every new data-block of that type picks it up automatically.

---

## 1. Installation

1. Download `property_defaults-1.7.3.zip` from your receipt page.
2. In Blender open `Edit ▸ Preferences ▸ Get Extensions`.
3. Open the `⌄` menu in the top-right corner and choose **Install from Disk…**
4. Select the zip file, then enable **Property Defaults** in the list.

You can also drag the zip straight into the Blender window.

**Requirement:** Blender 5.3 or newer. The add-on relies on the property context introduced
in Blender 5.x, so it cannot run on 4.x.

After installing, the settings panel is at
`Edit ▸ Preferences ▸ Add-ons ▸ Property Defaults`.

---

## 2. Saving a default

1. Open the properties you want to remember — for example
   `Material Properties ▸ Settings ▸ Displacement Method`.
2. **Right-click** the property.
3. At the bottom of the context menu choose **Save as Default**.

The current value is stored immediately, and the value is also applied to the data-block you
right-clicked, so nothing changes unexpectedly.

To remove a stored default: right-click the same property again and choose **Remove Default**
(the entry only appears when a default exists for that property).

### What can be saved

- Any writable property of a data-block: materials, objects, lights, cameras, meshes,
  collections, scenes, worlds, curves, armatures, textures and more.
- **Node sockets**, such as `Principled BSDF ▸ Metallic`. These are remembered by node type and
  socket identifier, so renaming the node or switching the interface language does not break them.
- A single component of a vector, such as `location[0]`.

Not supported: names (`name`), read-only properties, object references, and properties that are
driven by a driver or modifier. The add-on tells you when it refuses a property.

---

## 3. Managing defaults

`Edit ▸ Preferences ▸ Add-ons ▸ Property Defaults`

Entries are grouped by data type. Each row has:

| Control | What it does |
|---|---|
| Checkbox | Temporarily disable this default without deleting it |
| Value field | Edit the stored value (menu for enums, number fields for vectors) |
| **Apply** | Write this value into every matching data-block already in the file |
| **✕** | Delete the entry |

Below the list there are two buttons:

- **Apply All to Current File** — the same as pressing *Apply* on every entry at once.
- **Export / Import** — preset packs, see the next section.

Both apply actions are destructive: they overwrite existing data and cannot be undone with
Ctrl+Z. A confirmation dialog tells you exactly how many data-blocks will be affected.

### Apply on new files

The switch **Apply on new files** makes newly created files start with your defaults already
applied to the data they contain — for example the default cube's material.

It only affects *new, unsaved* files. Opening an existing `.blend` never modifies it.
The new file is marked as modified, so Blender will ask to save on exit.

---

## 4. Preset packs

A preset pack is a single `.json` file containing every saved default plus the entry names and
their on/off state.

- **Export** — writes a pack named `Property Defaults-Preset-YYYY-MM-DD.json`
  (`属性默认值-预设-YYYY-MM-DD.json` in a Chinese interface). You can rename it.
- **Import** — reads a pack back. In the file browser sidebar you can choose:
  - **Merge** — entries that already exist are updated, new ones are appended
  - **Replace** — current entries are cleared first

If the pack contains an entry that already exists with a different value or on/off state,
a dialog lists the first ten conflicts as `old → new` and offers three options:

- **Overwrite** — take the pack's value
- **Skip conflicts** — keep yours, import everything else
- **Abort** — change nothing

The whole pack is validated before anything is written, so a broken file never leaves you with
a half-restored state.

**Packs are language independent.** They store only language-neutral identifiers
(`Material`, `displacement_method`, `ShaderNodeBsdfPrincipled` + socket `Metallic`), so a pack
created in a Chinese interface works in an English one and vice versa. No code is ever executed
from a pack — it is data only.

---

## 5. Frequently asked questions

**Does it change Blender's factory defaults?**
No. Blender's built-in defaults are never modified. The add-on stores its own preferences and
reapplies them whenever a new data-block is created.

**Will it overwrite my existing materials?**
Only if you press **Apply** or **Apply All to Current File**, or if you enable
*Apply on new files* and then create a new file. Newly created data always gets the default;
existing data is otherwise left alone.

**I deleted a default but it came back.**
Fixed in 1.7.3. Blender does not flag add-on preferences as modified, so older versions could
lose panel changes when Blender exited. Update to 1.7.3 or newer.

**The entry shows in red / the value does not apply.**
The property no longer exists in this Blender version, or the value could not be written.
Delete the entry and save it again from the property.

**Why does it ask for file access permission?**
Only to read and write the preset-pack `.json` files you pick in the file browser.
The add-on never touches the network.

**Does it work with modifiers or bones?**
Their settings can be saved, but they only apply when the target already has a matching
modifier or bone, which is rarely the case for new data.

**Can I use it in a studio pipeline?**
Yes. Export a pack on one machine and import it on the others — the merge mode lets you keep
local differences.

---

## 6. Support

- Issue tracker: https://github.com/Gowntn/blender-property-defaults/issues
- Source code: https://github.com/Gowntn/blender-property-defaults

Licensed under GPL-3.0-or-later.
