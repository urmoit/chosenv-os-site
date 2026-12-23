---
title: Right-click menu, snap layouts and instant typing
summary: The desktop gets a right-click menu and snap layouts, typing in the Command Prompt shows at once, and a crash on AMD processors is fixed.
image: images/2026-12-22/right-click-menu.jpg
---
This drop is about using the desktop. You can right-click it and make a folder, snap two windows side by side, and see letters in the Command Prompt as you type them. It also fixes a crash on AMD processors.

Everything here was tested in a virtual machine only, not yet on a real PC.

![The desktop's right-click menu with its New submenu open](../images/2026-12-22/right-click-menu.jpg)

## A right-click menu on the desktop

Right-click an empty part of the desktop, or press **Shift+F10**, to change the icon size, sort the icons, refresh, make a folder or a text document, or open the Command Prompt. The submenus work with the mouse and the arrow keys, and a menu near a screen edge opens the other way so that all of it fits.

![A new folder and a new text document, made from the menu, below the other icons on the left](../images/2026-12-22/new-folder-and-text-file.jpg)

Some of it is not finished:

- The icon size and sort order go back to normal after a restart.
- A new folder cannot be renamed yet.
- Display settings, Personalize and New > Shortcut are greyed out, because the parts they open do not exist yet.

**Fixed on 23 December:** the icon size and sort order are kept after a restart, and a new folder or text document can be named when you make it. See [the next post](../2026-12-23-development/).

On the todo page: [Context Menu Engine](../../todo/08-graphics-ui/TODO-09-desktop-shell-features.html#1-context-menu-engine), [Desktop Right-Click Menu](../../todo/08-graphics-ui/TODO-09-desktop-shell-features.html#2-desktop-right-click-menu).

## Snap layouts

Windows now snap into place, and there are three ways to do it:

- **The layout picker:** rest the pointer on a window's maximize button, or press **Win+Z**, and pick a spot in one of six layouts.
- **The keyboard:** **Win+Left** and **Win+Right** fill half the screen, **Win+Up** maximizes and **Win+Down** restores.
- **Dragging:** pull a window to the edge of the screen, and a blue preview shows where it will land.

A snapped window goes back to its old size when you restore it. The maximize button itself now works too.

![Two windows snapped to the two halves of the screen](../images/2026-12-22/snap-side-by-side.jpg)

![The picker with its six layouts, opened with Win+Z](../images/2026-12-22/snap-flyout.png)

![The blue preview while a window is dragged to the right edge. This picture is from a slightly earlier build, so its Welcome window shows an older list](../images/2026-12-22/snap-edge-preview.jpg)

On the todo page: [Snap Layouts](../../todo/08-graphics-ui/TODO-08-window-manager.html#3-snap-layouts).

## Typing shows at once

Letters typed in the Command Prompt could take more than 3 seconds to appear, because nothing told the screen to redraw until you clicked or the clock changed. The Command Prompt now asks for a redraw itself, and letters show in about 0.1 seconds.

You can also open the Command Prompt again after closing it. Anything typed while it is closed is ignored, and a half-typed command is thrown away; before, reopening the window ran it.

![The Command Prompt after running uname](../images/2026-12-22/terminal-typing.png)

## Fixes underneath

- **AMD processors:** returning from a fast system call left one processor register with a value that AMD chips do not correct by themselves, and the next interrupt stopped the whole system. The value is now right on both AMD and Intel.
- **Drawing past the right edge of the screen** no longer writes over the kernel's own memory.

The full list of what changed follows.
