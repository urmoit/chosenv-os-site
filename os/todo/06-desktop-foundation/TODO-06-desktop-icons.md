---
schema_version: 1
id: desktop-icons
domain: 06-desktop-foundation
status: active
title: "TODO-06 -- Desktop Icon System"
---

# TODO-06 -- Desktop Icon System

> **Goal:** A complete desktop icon system: special folder icons, user-created shortcuts, file type icons, grid layout, drag-to-reposition, rename, delete, and right-click context menu per icon. The current desktop has hardcoded icons -- this makes icons a real, dynamic system.

## Inputs

- [`src/desktop/desktop.c`](../../src/desktop/desktop.c) -- existing 3 hardcoded icons with alpha-blended rendering
- [`include/desktop/desktop.h`](../../include/desktop/desktop.h) -- icon constants, draw functions
- `08-graphics-ui/TODO-08-window-manager.md` §4 -- canonical desktop icon list, drawing, select, launch and drag (this file keeps special folders, rename/delete, `.lnk`, file-type icons and icon menu items)
- `08-graphics-ui/TODO-09-desktop-shell-features.md` §1 -- the context menu engine (`context_menu_show()`)

## Outcome

- Desktop icons loaded dynamically from `C:\Users\Default\Desktop\` directory
- Special folder icons: This PC, Recycle Bin, user folder, Network, Control Panel (always present, in that order)
- Shortcut files (`.lnk`): icon + target path, double-click launches target
- File type icons: `.exe` shows embedded icon, `.txt` shows text icon, etc.
- Grid: 76 x 86 cells with 48 px icons (`docs/design/shell.md#desktop`), owned by `08-graphics-ui/TODO-08` §4
- Drag-to-reposition: drag icon to new grid position
- Right-click icon: context menu with Open, Rename, Delete, Properties
- Auto-arrange and sort options (name, size, date, type)

## Implementation Order

| ⭐  | Order | Deliverable                             | Depends On     | Status |
| --- | :---: | --------------------------------------- | -------------- | :----: |
| 💎  |   1   | Icon data model and grid layout         | --             |  [/]   |
| 💎  |   2   | Special folder icons (always present)   | §1             |  [/]   |
| 💎  |   3   | Dynamic icons from Desktop directory    | §1             |  [/]   |
| 💎  |   4   | Icon interaction (select, drag, rename) | §1             |  [/]   |
| 💎  |   5   | Shortcut (.lnk) file support            | §3             |  [ ]   |
| 💎  |   6   | File type icon association              | §3             |  [ ]   |
| 💎  |   7   | Icon right-click context menu           | §4, D08 T09 §1 |  [ ]   |

---

## 1. Icon Data Model and Grid Layout

**Design:** [`shell.md#desktop`](../../docs/design/shell.md#desktop), [`icons.md#system-icons`](../../docs/design/icons.md#system-icons)
The desktop icon list, grid and drawing are owned by `08-graphics-ui/TODO-08` §4: column-major grid from the top-left, `THEME_SIZE_DESKTOP_MARGIN` (8) from the edges, `THEME_SIZE_DESKTOP_CELL_WIDTH` x `THEME_SIZE_DESKTOP_CELL_HEIGHT` (76 x 86) cells, 48 px icons 6 px from the cell top, two-line caption labels.

**Files:** `src/desktop/desktop.c`, `include/desktop/desktop.h`

> **Deferred:** [L] superseded: owned by `08-graphics-ui/TODO-08-window-manager.md` -> XREF: 08-graphics-ui/TODO-08 §4 (item: "struct desktop_icon + desktop_icon_t + max-64 array in desktop_ic" at line 153)

- [/] Superseded: implemented by `todo/08-graphics-ui/TODO-08-window-manager.md §4`, which follows `docs/design/shell.md#desktop`; do not build a second desktop icon list or grid here

**Test checkpoint:** Desktop shows icons from dynamic list. Same visual as before but data-driven.

## 2. Special Folder Icons (Always Present)

**Design:** [`shell.md#desktop`](../../docs/design/shell.md#desktop), [`icons.md#system-icons`](../../docs/design/icons.md#system-icons)

The five default desktop icons, in order: This PC, Recycle Bin, the user folder, Network and Control Panel (`docs/design/shell.md#desktop`). They are added to the canonical icon list of `08-graphics-ui/TODO-08` §4 at boot, sit at the top of the grid, and cannot be renamed or deleted.

**Files:** `src/desktop/desktop_icons.c` (the canonical file from 08 TODO-08 §4)

- [x] `desktop_init_special_icons()` in `src/desktop/desktop_icons.c` -- add the 5 special icons, in the design order, through the canonical `desktop_icons` API
  - `include/desktop/desktop_icons.h` + `src/desktop/desktop_icons.c` hold the canonical list (the file 08 TODO-08 §4 names); `desktop_init()` calls it at boot with `USERNAME` from the system environment; idempotent, and a missing special is re-inserted at its design slot ahead of Desktop items
- [ ] This PC (`computer` icon) → File Explorer at This PC (`09-desktop-shell/TODO-09`)
  - Icon, label and target `shell:MyComputerFolder` on `DESKTOP_TARGET_EXPLORER` ship; the open waits on File Explorer registering its handler with `desktop_icons_register_target()` (09-desktop-shell/TODO-09 not built)
- [ ] Recycle Bin (`recycle_bin_empty` / `recycle_bin_full`, switched by `09-desktop-shell/TODO-02` §6) → Recycle Bin window (`09-desktop-shell/TODO-04` §2)
  - Icon, `shell:RecycleBinFolder` target and the `desktop_icons_set_recycle_full()` switch ship; the window (09 TODO-04 §2) and the store that calls the switch (09 TODO-02 §6) do not exist yet
- [ ] User folder (`user_folder` icon, labelled with the user name) → File Explorer at `C:\Users\<user>\`
  - Icon (`ICON_USER_FOLDER`, added to the IRES set), user-name label (unsafe names fall back to `Default`) and `C:\Users\<user>\` path ship; the open waits on File Explorer (09 TODO-09)
- [ ] Network (`network` icon) → File Explorer at Network
  - Icon (`ICON_NETWORK`, added to the IRES set) and `shell:NetworkPlacesFolder` target ship; the open waits on File Explorer (09 TODO-09)
- [ ] Control Panel (`control_panel` icon) → Control Panel host (`09-desktop-shell/TODO-11`)
  - Icon and `shell:ControlPanelFolder` target on `DESKTOP_TARGET_CONTROL_PANEL` ship; the open waits on the Control Panel host (09 TODO-11) registering its handler
- [x] Special icons have `ICON_SPECIAL_FOLDER` type: no Rename or Delete; icons come from the original set in `resources/icons/src/` at 48 px
  - `desktop_icon_can_rename/can_delete()` return 0 and `desktop_icon_rename/remove()` return `DESKTOP_ICON_ERR_DENIED` for them; the 48 px PNGs are the renders of the original SVGs already in `resources/icons/color/48/`
- [x] Commit: `"desktop: five special icons -- This PC, Recycle Bin, user folder, Network, Control Panel"`
  - Shipped as `desktop: special folder icons`

Built 2026-12-08: the canonical desktop icon list (`desktop_icons.[ch]`, per-list spinlock, copy-out readers, handlers called with no lock held) with the five special icons in design order, the `user_folder` and `network` icons wired into the icon store and `irespack`, `desktop_draw_icons()` redrawn on the design grid (column-major from the top-left, 8 px margin, 76 x 86 cells, 48 px icon 6 px down, two-line 12 px caption in `desktop_label` over `desktop_label_shadow`), a column-major hit test, and 10 unit tests in `src/kernel/test/test_desktop_icons.c` (TEST_CAT_DESKTOP, private fixture list). Still open: each icon's open needs its program (File Explorer, Recycle Bin window, Control Panel host) to register a handler, and nothing calls `desktop_icon_activate()` until 08 TODO-08 §4 wires select and double-click; selection, hover and drag drawing stay with 08 TODO-08 §4. The list's 64 entries come from the PMM at boot, not BSS: the kernel image had about 4 KiB left below the user base, and the 20 KB static buffer in `test_argv_frame_bytes_and_cap` moved to `TEST_SCRATCH_KBUF` to make room. Verified: build 2000.2580 OK; QEMU TCG 2-CPU `test_suite=desktop` 401 passed, 0 failed, 0 leaked. Not yet checked against `chosenvos.co/design/` by eye, and the desktop has not been booted interactively.

Reviewed 2026-12-08 by a Sonnet subagent at the operator's direction (the Astra reviewer is not installed on this host): no P1 or P2. Fixed in the same change: the user-name check now refuses Win32 reserved device names (CON, PRN, AUX, NUL, COM1-9, LPT1-9, with or without an extension) and a leading or trailing dot or space, and `desktop_icons_attach()` refuses a second attach of the live list (it would orphan the PMM storage and drop the special icons). Tracked from the review:

- [ ] Caption wrapping is re-measured every frame; cache the wrapped lines per icon
  - `desktop_caption_lines()` shrinks a long unbroken name one character at a time with a full `ttf_measure_width()` each pass; cut by running width once instead (reachable when the Desktop-directory scan lands)
- [ ] The caption shadow token `THEME_DARK_DESKTOP_LABEL_SHADOW` carries 60% alpha that `ttf_draw_string()` appears to ignore, and the desktop theme is fixed to dark; check against docs/design/shell.md and blend the shadow
- [ ] Non-ASCII user names (for example "José") fall back to the Default profile; accept UTF-8 profile names once the profile layer defines them
- [ ] Test seams for the live path: `desktop_init_special_icons()` (USERNAME read, PMM allocation and its failure branch) and the caption splitter have no unit coverage

**Test checkpoint:** Desktop shows This PC, Recycle Bin, the user folder, Network and Control Panel top-left in that order on the 76 x 86 grid, matching `chosenvos.co/design/`.

## 3. Dynamic Icons from Desktop Directory

**Design:** [`shell.md#desktop`](../../docs/design/shell.md#desktop), [`icons.md#system-icons`](../../docs/design/icons.md#system-icons)
Scan `C:\Users\Default\Desktop\` and create icons for each file/folder found.

**Files:** `src/desktop/desktop.c`

- [/] Superseded: implemented by `todo/08-graphics-ui/TODO-08-window-manager.md §4`, which follows `docs/design/shell.md#desktop`; do not build a second Desktop-directory scan here
- [ ] Subdirectories get the `folder_closed` icon; `.lnk` entries show their target icon (§5)
- [ ] Re-scan on the desktop menu "Refresh" (08 TODO-09 §2) and on F5

**Test checkpoint:** Create `C:\Users\Default\Desktop\test.txt` -- icon appears on desktop after refresh.

## 4. Icon Interaction (Select, Drag, Rename)

**Design:** [`shell.md#desktop`](../../docs/design/shell.md#desktop), [`icons.md#system-icons`](../../docs/design/icons.md#system-icons)
Click to select, drag to reposition, F2 or slow double-click to rename.

**Files:** `src/desktop/desktop.c`

- [/] Superseded: implemented by `todo/08-graphics-ui/TODO-08-window-manager.md §4 (select, double-click launch, drag)`, which follows `docs/design/shell.md#desktop`; do not build a second select/launch/drag path here
- [ ] Ctrl+click toggles selection; rubber-band selection on empty desktop draws a `selection_fill` / `selection_stroke` rectangle
- [ ] F2 or slow double-click on a selected icon: inline rename in a text box per `controls.md#text-box-password-box-and-search-box`
- [ ] Delete moves the selection to the Recycle Bin (Shift+Delete deletes)

**Test checkpoint:** Click icon -- highlights. Drag icon -- repositions. F2 -- rename inline. Delete -- icon removed.

## 5. Shortcut (.lnk) File Support

**Design:** [`shell.md#desktop`](../../docs/design/shell.md#desktop), [`icons.md#system-icons`](../../docs/design/icons.md#system-icons)
Simple shortcut format: target path + optional icon override.

**Files:** `src/desktop/desktop.c`, new `include/desktop/shortcut.h`

- [ ] `.lnk` file format: plain text, line 1 = target path, line 2 = icon name (optional)
- [ ] `shortcut_parse(path, target_out, icon_out)` -- read .lnk file
- [ ] Desktop shows shortcut icon with small arrow overlay (bottom-left)
- [ ] Double-click shortcut: launch the target
- [ ] "Create Shortcut" in context menu: create .lnk pointing to selected file
- [ ] Commit

**Test checkpoint:** Create `test.lnk` with target `C:\cmd.exe` -- shows on desktop with arrow overlay. Double-click launches cmd.

## 6. File Type Icon Association

**Design:** [`shell.md#desktop`](../../docs/design/shell.md#desktop), [`icons.md#system-icons`](../../docs/design/icons.md#system-icons)
Show correct icon based on file extension.

**Files:** `src/kernel/icon_store.c`, `include/icon_store.h`

- [ ] Icons by extension from the closed set in `docs/design/icons.md#system-icons`: `.exe` = `exe_default`, `.dll` = `dll_default`, `.txt`/`.md`/`.log`/`.cfg`/`.conf`/`.ini` = `text_file`, `.jpg`/`.png`/`.bmp` = `file_image`, `.zip` = `file_archive`
- [ ] Directories use `folder_closed`
- [ ] Unknown extension: `file_default`; never invent an icon outside the set (a new type needs a new icon in `resources/icons/src/` first)
- [ ] Extend the shipped `icon_for_extension(ext)` (`icon_store.c`, returns `system_icon_t`) rather than adding a second lookup
  - Add icon IDs for `file_image`, `file_archive`, `user_folder` and `network`, whose SVGs exist but have no `system_icon_t` entry
- [ ] Accept an extension without its leading dot and compare case-insensitively (`TXT`, `txt`); today both fall to `ICON_FILE_DEFAULT`, and the comment claiming the dot is skipped has no code
- [ ] Future: read icon from `.exe` PE resources (deferred)
- [ ] Commit

**Test checkpoint:** Desktop shows different icons for `.txt`, `.exe`, `.jpg` files.

## 7. Icon Right-Click Context Menu

**Design:** [`shell.md#context-menus`](../../docs/design/shell.md#context-menus)

**Inventory:** `win11.desktop.file-menu`, `win11.desktop.folder-menu`, `win11.desktop.shortcut-menu`, `win11.desktop.recycle-bin-menu`
Per-icon context menu with standard actions.

**Files:** `src/desktop/desktop.c`

- [ ] Right-click on icon: `context_menu_show()` from `08-graphics-ui/TODO-09` §1 (the only menu engine), drawn per `docs/design/shell.md#context-menus`
- [ ] Menu items: Open, Open With..., Rename, Delete, Properties
- [ ] "Open" = double-click action
- [ ] "Rename" = enter inline rename mode
- [ ] "Delete" = move to Recycle Bin
- [ ] "Properties" = show Properties dialog (placeholder)
- [ ] Special folder icons: no Delete or Rename options
- [ ] Right-click on empty desktop: the desktop menu owned by `08-graphics-ui/TODO-09` §2
- [ ] Commit

**Test checkpoint:** Right-click icon -- context menu. Click "Rename" -- inline rename. Click "Delete" -- icon removed.

---

## OS Comparison

| ⭐  | Feature             | 🪟 Win11    | 🐧 Linux (GNOME) | 🚀 CHOSENV OS |
| --- | ------------------- | ----------- | ---------------- | ------------- |
| 💎  | Desktop icons       | ✅ Built-in | ✅ Nautilus      | ⬜ §1-§2      |
| 💎  | Dynamic from folder | ✅ Built-in | ✅ ~/Desktop     | ⬜ §3         |
| 💎  | Drag to reposition  | ✅ Built-in | ✅ Built-in      | ⬜ §4         |
| 💎  | Shortcuts (.lnk)    | ✅ Built-in | ✅ .desktop      | ⬜ §5         |
| 💎  | File type icons     | ✅ Registry | ✅ MIME          | ⬜ §6         |
| 💎  | Icon context menu   | ✅ Built-in | ✅ Built-in      | ⬜ §7         |
