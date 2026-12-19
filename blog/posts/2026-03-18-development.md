---
title: From the bootloader up
summary: The first changelog: a custom UEFI bootloader, a kernel with virtual memory and a scheduler, FAT32 behind Windows-style drive letters, a network stack and the first windowed desktop.
image: images/covers/2026-03-18-development.jpg
---
The first entry in the changelog covers the whole history of the project up to March 2026, so it is long: more than seven hundred changes, grouped by area. Read together, they are the foundation everything since is built on.

![The CHOSENV OS logo at each of the sizes the kernel embeds, from 16 to 256 pixels](../images/2026-03-18/logo-sizes.png)

## What the foundation holds

- **Its own bootloader.** A custom UEFI bootloader replaced GRUB, and it shows a boot splash while the kernel starts.
- **A kernel.** Physical and virtual memory management, a scheduler, work queues, atomic operations and memory barriers, and one logging system (`klog`) used everywhere, which can also be written to disk.
- **Programs.** `fork`, `exec` and an ELF loader run user programs, which carry the `.exe` extension.
- **Storage the Windows way.** AHCI SATA and VirtIO disk drivers, FAT32 with reading, writing and long file names, and a virtual file system that names drives by letter, like `C:\`.
- **A network stack** for IP, UDP and ICMP.
- **A registry** with a tree of keys, 32 default values and storage on disk.
- **A desktop.** A stacking window manager, window frames in the style of Windows 11 with smooth, anti-aliased corners, a graphical terminal for the shell, desktop icons, image decoding, scaling and saving, and the operating system's logo embedded at every native size it is drawn at.
- **A panic screen** that shows a stack trace when something goes badly wrong.

The full list follows, exactly as the changelog records it.
