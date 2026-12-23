---
title: Naming new folders, plugging in USB devices and many fixes
summary: New folders can be named as you make them, desktop settings survive a restart, USB devices work when plugged in while the system runs, and a long list of bugs is fixed.
image: images/2026-12-23/right-click-new.jpg
---
This drop finishes what [yesterday's post](../2026-12-22-development/) started. New folders get a name box, the desktop remembers its settings, and USB devices can be plugged in while the system is running. The rest is mostly fixes: to clicks and windows, to USB and to how files are saved.

Everything here was tested in virtual machines only, not yet on a real PC, and the final code review is not finished.

![The desktop's right-click menu with its New submenu open](../images/2026-12-23/right-click-new.jpg)

## Name a folder when you make it

**New > Folder** and **New > Text Document** now open a name box on the new icon. Type a name and press Enter, or click somewhere else. Escape keeps the name it came with. If a name is already taken, too long or not allowed, a toast says so.

![The name box on a new folder, zoomed in](../images/2026-12-23/name-box.png)

The desktop also keeps your **icon size and sort order** after a restart. Renaming an icon that is already there does not work yet.

On the todo page: [Desktop Right-Click Menu](../../todo/08-graphics-ui/TODO-09-desktop-shell-features.html#2-desktop-right-click-menu), [Context Menu Engine](../../todo/08-graphics-ui/TODO-09-desktop-shell-features.html#1-context-menu-engine).

## Quick Settings and notifications

Quick Settings has six tiles. **Night light** works; the other five say "Not available", because the parts they would control do not exist yet. The network icon shows whether you are really connected.

![Quick Settings with Night light available and the other five tiles marked Not available](../images/2026-12-23/quick-settings.png)

New toasts tell you about a network connection, a USB device you plugged in, and a disk that is almost full. The notification list keeps the last 32, with **Clear all** and **Do not disturb**, above the calendar.

![The notification list with Clear all, above the calendar](../images/2026-12-23/notifications-calendar.png)

On the todo page: [Quick Settings Panel](../../todo/08-graphics-ui/TODO-09-desktop-shell-features.html#8-quick-settings-panel), [Toast Notifications](../../todo/08-graphics-ui/TODO-11-startmenu-tray-notifications.html#5-toast-notifications), [Taskbar Clock](../../todo/08-graphics-ui/TODO-12-clock-time.html#3-taskbar-clock).

## Windows, menus and clicks

- **Alt+Tab** shows live previews, on several pages when there are many windows. Click a preview to switch to it, or click outside to cancel.
- **Clicks go to what is on top**, in snap layouts, menus and toasts alike.
- **Dragging a window** and opening Quick Settings at the same time no longer leaves the window stuck to the pointer.
- **Check boxes** have three states, a colour fade and a focus ring.
- **Quick typing and clicking** is handled in the order you did it.

![Alt+Tab with a preview of each window. This picture is from an earlier build of the same day](../images/2026-12-23/alt-tab.jpg)

![The Start menu, with the Welcome toast on the right](../images/2026-12-23/start-menu.jpg)

On the todo page: [Alt+Tab Task Switcher](../../todo/08-graphics-ui/TODO-08-window-manager.html#6-alttab-task-switcher), [Snap Layouts](../../todo/08-graphics-ui/TODO-08-window-manager.html#3-snap-layouts), [Checkbox](../../todo/08-graphics-ui/TODO-05-widget-library-core.html#1-checkbox).

## USB devices while the system runs

A USB device plugged in after startup now works, and unplugging a keyboard or mouse lets go of any key or button it was holding. This needs a USB controller with a feature called MSI. Pulling out a USB drive makes reading from it fail at once instead of after a long wait.

![The toast after a USB mouse was plugged into the virtual machine](../images/2026-12-23/usb-mouse-toast.png)

Shift, Ctrl and Alt are now shared by all keyboards, and Caps, Num and Scroll Lock work on USB keyboards.

On the todo page: [Hot-Plug Interrupt Handling](../../todo/04-drivers-hardware/TODO-10-usb-stack.html#8-hot-plug-interrupt-handling), [Modifier Key Tracking](../../todo/06-desktop-foundation/TODO-03-input-system.html#1-modifier-key-tracking).

## Safer memory and files

- **Memory:** two processors could be handed the same piece of memory. They no longer can.
- **Files:** several bugs in IXFS, the system's own file system, are fixed, among them one that lost the last 16 bytes of a block and one that could turn a deleted file into a different one.
- **Settings:** your settings are saved in two copies, each with a check that finds damage.

## What was checked

These are from build 2000.2631. The tests ran in three virtual machine setups:

| Setup | Checks | Failed |
| --- | ---: | ---: |
| WHPX, 1 processor | 40,035 | 20 |
| WHPX, 2 processors | 40,082 | 20 |
| TCG | 39,985 | 11 |

WHPX uses the PC's own processor, and TCG imitates one in software. None of the failures are new; all of them were known before this drop.

- **Tests that run as ordinary programs:** 17 passed, none failed.
- **Automatic code analysis:** no findings in 57 files. It ran just before one last small edit to the toast code and was not repeated after it.
- **Code style and todo files:** no style errors, and all 10 todo file checks passed.
- **USB:** plugging in, unplugging and pulling out a drive worked with 1 and 2 processors.
- **Seen on screen:** Start, Quick Settings, the calendar and notifications, the right-click menu, its New submenu and naming a folder.

## What is not done

- Nothing here has run on a real PC yet.
- The final code review is not finished.
- Two fixes need better tests. The one for a program killed while saving settings has no test of its own, and the one for a USB freeze is only partly tested.
- A program killed in the middle of a USB transfer can still block USB until you restart. It is [on the todo page](../../todo/04-drivers-hardware/TODO-10-usb-stack.html#8-hot-plug-interrupt-handling).
- The checks that normally run online on GitHub are not running at the moment, so all results above are from our own computer.

The full list of what changed follows.
