---
title: A clock, toasts, Quick Settings and Alt+Tab
summary: The taskbar gains a clock with a calendar, the desktop gains toast notifications, Quick Settings and an Alt+Tab switcher, and the kernel gains a clipboard and a QR code on the panic screen.
image: images/2026-12-19/desktop.jpg
---
This drop makes the CHOSENV OS desktop feel much more like a place you can work in. Five of its ten roadmap sections are things you can see and click: a taskbar clock with a calendar, toast notifications, a Quick Settings flyout, an Alt+Tab switcher and a new checkbox control. The other five are underneath them: a kernel clipboard, one shared record of the modifier keys, fixed-point easing curves for animation, safer bitmap font helpers, and a QR code on the panic screen.

The ten sections were built at the same time, each in its own copy of the tree where it was built, booted in QEMU and screenshotted, and then merged into one build that passes the full unit-test suite.

![The CHOSENV OS desktop after this drop: the Control Gallery with its new Checkboxes card, the welcome toast above the taskbar, and the new tray button and clock](../images/2026-12-19/desktop.jpg)

For comparison, here is the same desktop before:

![The desktop before this drop](../images/2026-12-19/desktop-before.jpg)

## The taskbar clock and calendar

The clock now shows the time over the date. Click it, or press **Win+N**, and a frosted flyout opens with a notifications area and a month calendar: today is highlighted, days from the neighbouring months are dimmed, and the arrows move between months.

![The notifications and calendar flyout, opened with Win+N](../images/2026-12-19/calendar.jpg)

On the todo page: [Taskbar Clock](../../todo/08-graphics-ui/TODO-12-clock-time.html#3-taskbar-clock).

## Toast notifications

Programs and the system can now post toasts. Up to three stack above the taskbar; each slides in, stays while the pointer rests on it, and slides out again, with close and action buttons. User programs post them through a new system call, `SYS_NOTIFY_SEND`, and the system greets you with one at boot, or tells you when a component failed to start.

![Two stacked toasts](../images/2026-12-19/toasts.png)

On the todo page: [Toast Notifications](../../todo/08-graphics-ui/TODO-11-startmenu-tray-notifications.html#5-toast-notifications).

## Quick Settings

A new tray button next to the clock, or **Win+A**, opens Quick Settings: tiles for Wi-Fi, Bluetooth, Airplane mode, Energy saver, Night light and Accessibility, and a volume slider. The tiles do not drive hardware yet; they record the change until the subsystems behind them exist.

![Quick Settings, opened with Win+A](../images/2026-12-19/quick-settings.jpg)

On the todo page: [Quick Settings Panel](../../todo/08-graphics-ui/TODO-09-desktop-shell-features.html#8-quick-settings-panel).

## Alt+Tab

Hold **Alt** and press **Tab** for a frosted switcher with live thumbnails of every window. Tab and Shift+Tab move through them, Escape cancels, and letting go of Alt switches. It works from PS/2 and USB keyboards alike.

![The Alt+Tab switcher with live window thumbnails](../images/2026-12-19/alt-tab.jpg)

On the todo page: [Alt+Tab Task Switcher](../../todo/08-graphics-ui/TODO-08-window-manager.html#6-alttab-task-switcher).

## Checkboxes

The widget library has a checkbox with unchecked, checked, mixed and disabled states, a fill that fades between them and a keyboard focus ring. The Control Gallery shows all four. Fixing it up also fixed three older bugs: freed control slots are reused, buttons fire when you release the mouse rather than when you press it, and clearing a control's text no longer crashes.

![The Checkboxes card in the Control Gallery](../images/2026-12-19/checkboxes.png)

On the todo page: [Checkbox](../../todo/08-graphics-ui/TODO-05-widget-library-core.html#1-checkbox).

## Under the hood

- **A kernel clipboard** holds reference-counted buffers of up to 16 MiB, with a sequence number like the Win32 one, behind two new system calls. Both check that the pointers a program passes are really mapped for it, not only that they lie below the user limit.
- **One record of the modifier keys** (left and right Shift, Ctrl, Alt and Win, plus Caps, Num and Scroll Lock) is shared by the PS/2 and USB keyboard drivers.
- **Easing curves** for animation are computed in 16.16 fixed point, so they need no floating point in the kernel, and the three design curves come from the same design tokens as the rest of the shell.
- **The panic screen** now carries a QR code that links to help for the stop code. The encoder allocates nothing, which matters on a screen drawn after something has already gone wrong, and it was checked against an independent encoder and decoder on the host.

![The panic screen with its QR code](../images/2026-12-19/panic-qr.jpg)

On the todo page: [Kernel Clipboard Buffer](../../todo/09-desktop-shell/TODO-01-clipboard.html#1-kernel-clipboard-buffer), [Modifier Key Tracking](../../todo/06-desktop-foundation/TODO-03-input-system.html#1-modifier-key-tracking), [Easing Functions](../../todo/08-graphics-ui/TODO-04-animation-engine.html#2-easing-functions), [Panic QR Code](../../todo/01-boot-platform/TODO-14-boot-diagnostics.html#6-panic-qr-code-deferred----multi-version-qr-encoder-needs-segno-module-diff--phone-scan-validation-unavailable-in-the-autonomous-env-bootloader-v3-encoder-is-the-reuse-seed), [Embedded 5x7 Bitmap Micro-Font](../../todo/01-boot-platform/TODO-15-visual-post-display.html#3-embedded-5x7-bitmap-micro-font).

Some of these features have pieces still open on the roadmap, such as the system toasts for network, USB and disk events, and the Do not disturb controls in the notification flyout. The full list of what changed follows.
