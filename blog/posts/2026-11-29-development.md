---
title: A new name, a new logo and a sturdier boot
summary: The project becomes CHOSENV OS with a new logo, the boot path gains three fixes from a review, and every build now carries its own number in the Welcome window.
image: images/2026-11-29/desktop.jpg
---
This is the drop where the project took the name **CHOSENV OS** and the glowing C as its logo. The logo sits on the start button at the left of the taskbar, and the Welcome window lists what changed in the build you are running.

![The CHOSENV OS desktop of this drop: the Welcome window, a Command Prompt and the Control Gallery](../images/2026-11-29/desktop.jpg)

![The start button with the new logo, and the taskbar buttons of the open windows](../images/2026-11-29/taskbar-start.png)

## A sturdier boot

A review of the boot path found three defects, and all three are fixed:

- if the firmware's clock stops answering while a fatal boot error is on screen, a timer based on the processor's own counter still ends the wait;
- a kernel image that fails to load now records *why* it failed, as a distinct reason code, instead of one generic error;
- the boot history keeps its order when its sequence counter wraps around.

The documentation gained an end-to-end diagram of the whole system, from the firmware to the desktop.

## Every build has a number

The build number now rises by one on every build, and the Welcome window shows the number of the build you booted, so a screenshot or a bug report always says exactly which build it came from. The Welcome window's notes are the short form of this changelog:

![The Welcome window's notes for this build, ending with the rebrand](../images/2026-11-29/welcome-notes.png)

## Behind the scenes

Most of the rest is tooling that builds and checks CHOSENV OS: several sessions can now work on the code side by side without touching the same files, review records are written so that a crash cannot corrupt them, and the planning and build tools run on a plain Windows host.
