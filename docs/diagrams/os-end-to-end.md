# CHOSENV OS — End-to-End Diagram

> Auto-generated overview of everything CHOSENV OS does, from UEFI firmware to desktop apps and crash handling. Source of truth for subsystems: `src/kernel/main/boot_phase*.c`, `docs/kernel/*`.

## 1. Overall architecture

```mermaid
flowchart TB
  subgraph FW["UEFI Firmware"]
    FW1["Hardware init, GOP framebuffer, NVRAM/variables"]
  end
  subgraph BL["BOOTX64.EFI (custom bootloader)"]
    BL1["PE/COFF, A/B rollback, boot menu, Secure Boot shim"]
    BL2["Validated boot_info @ 0x10000"]
  end
  FW --> BL
  BL --> K

  subgraph K["Kernel (x86-64, SMP)"]
    direction TB
    P0["Phase 0: serial, PMM/VMM/heap, klog, CPUID, SIMD (ints off)"]
    P1["Phase 1: GDT/IDT, ACPI, LAPIC/IOAPIC, timer, RTC, FB, splash"]
    P2["Phase 2: PCI, storage, VFS, Registry, Object Mgr, SMP, network (deferred)"]
    P3["Phase 3: scheduler, IPC, syscall/SSDT, exec, desktop, compositor (never returns)"]
    P0 --> P1 --> P2 --> P3

    subgraph MM["Memory"]
      PMM["PMM physical pages"]
      VMM["VMM 4-level paging + swap/pagefile"]
      HEAP["kmalloc heap (<=4KiB)"]
    end
    subgraph SCHED["Scheduler"]
      RR["Flat round-robin across CPUs"]
      SYNC["mutex / semaphore / seqlock / DPC"]
    end
    subgraph FS["Storage & VFS"]
      BLK["block layer"]
      PART["GPT / MBR"]
      FSV["FAT32, IXFS, NTFS(partial)"]
      VFS["VFS presents C:\"]
    end
    subgraph DRV["Drivers"]
      AHCI["AHCI"]
      NVME["NVMe"]
      VIO["VirtIO blk/net/input"]
      USB["XHCI + USB MSC/legacy"]
      NIC["RTL8139"]
      INP["PS/2 + USB keyboard/mouse"]
    end
    subgraph NET["Network"]
      ETH["Ethernet, ARP, IPv4, ICMP, UDP, DHCP"]
    end
    subgraph GFX["Graphics"]
      FB2["Framebuffer (GOP)"]
      COMP["Compositor (dirty-rect)"]
      MAT["Acrylic/mica, shadows, blur, TTF"]
    end
    subgraph OB["Objects & Native API"]
      OM["Object manager"]
      REG["Registry (hive, persisted)"]
      SSDT["Native API (SSDT) + syscall"]
    end
  end
  BL2 --> P0

  subgraph DESK["Desktop Shell"]
    WM["Window manager"]
    TASKBAR["Taskbar, Start, icons"]
    TERM["Terminal"]
  end
  P3 --> DESK
  COMP --> DESK

  subgraph APPS["User-mode"]
    NTDLL["ntdll.dll"]
    WIN32["Win32 subsystem"]
    CMD["cmd.exe"]
    APP["Applications"]
  end
  SSDT --> NTDLL --> WIN32 --> APPS
  DESK --> APPS

  subgraph SHUT["Crash / Recovery"]
    PANIC["Panic / BSOD"]
    REC["Graphical recovery screen"]
    DUMP["Crash dump X:\Crash"]
  end
  K --> SHUT
```

## 2. Boot sequence (phase-gated)

```mermaid
flowchart LR
  UEFI["UEFI firmware"] --> BL["BOOTX64.EFI"]
  BL -->|boot_info| P0
  P0["Phase 0
ints off: serial, PMM/VMM/heap,
klog, CPUID, SIMD, TPM, SecureBoot"] --> P1
  P1["Phase 1
GDT, IDT, ACPI, LAPIC/IOAPIC,
timer, RTC, FB, splash"] --> P2
  P2["Phase 2
quota, PCI, xHCI, SMP,
disk drivers, VFS, Registry,
Object Mgr, network(deferred)"] --> P3
  P3["Phase 3
scheduler, IPC, SSDT/syscall,
exec loader, desktop, WM,
compositor_run (never returns)"]
  P3 --> LOOP((Compositor
 event loop))
```

## 3. Syscall path (user -> kernel)

```mermaid
sequenceDiagram
  participant App as User app
  participant NTDLL as ntdll
  participant CPU as SYSCALL/SYSRET or INT 0x80
  participant SSDT as SSDT dispatcher
  participant H as NtXxx handler
  participant OB as Object Mgr / VFS / Registry
  App->>NTDLL: NtCreateFile(...)
  NTDLL->>CPU: syscall number + args
  CPU->>SSDT: dispatch by index
  SSDT->>H: invoke handler
  H->>OB: object/vfs/registry op
  OB-->>H: result / NTSTATUS
  H-->>CPU: return value
  CPU-->>App: back to user mode
```

## 4. Storage stack

```mermaid
flowchart TB
  APP["App read/write"] --> VFS["VFS (C:\)"]
  VFS --> FS["FAT32 / IXFS / NTFS(partial)"]
  FS --> BLK["Block layer"]
  BLK --> PART["GPT / MBR"]
  PART --> DRV["AHCI / NVMe / VirtIO-blk / ATA"]
  DRV --> DISK["(Disk)"]
```

## 5. Network stack

```mermaid
flowchart TB
  APP["App"] --> UDP["UDP"]
  UDP --> IP["IPv4"]
  IP --> ARP["ARP"]
  ARP --> ETH["Ethernet"]
  ETH --> NIC["RTL8139 / VirtIO-net"]
  IP --> ICMP["ICMP"]
  DHCP["DHCP client"] --> UDP
```

## 6. Graphics / compositor pipeline

```mermaid
flowchart LR
  APP["App window"] --> WM["Window manager"]
  WM --> COMP["Compositor (dirty-rect)"]
  COMP --> MAT["Acrylic/mica, shadows, blur"]
  MAT --> FB["Framebuffer (GOP)"]
  FB --> DISP["Display"]
  TTF["TTF fonts"] --> COMP
  CURSOR["Cursor"] --> FB
```

## 7. Memory flow

```mermaid
flowchart LR
  PMM["PMM physical pages"] --> VMM["VMM page tables"]
  VMM --> HEAP["kmalloc (<=4KiB)"]
  VMM --> CONT["pmm_alloc_contiguous (large)"]
  VMM --> SWAP["Swap / pagefile"]
  HEAP --> OBJ["Kernel objects"]
```

## 8. Crash & recovery path

```mermaid
flowchart TB
  FAULT["CPU fault / panic"] --> BSOD["Panic screen (BSOD)"]
  BSOD --> DUMP["Crash dump -> X:\Crash"]
  DUMP --> NVRAM["NVRAM POST code"]
  BOOTFAIL["Boot failure (Phase 2/3)"] --> REC["Graphical recovery screen"]
  REC -->|Retry| REBOOT["Reboot"]
  REC -->|Halt| SERIAL["Serial log"]
  REC -->|Power off| OFF["Power off"]
```

## Key facts

- Boot entry: `kernel_main()` -> `boot_phase0..3()` (see `src/kernel/main.c`).
- Subsystem readiness oracle: 30+ slots (`SUBSYS_*`), degraded mask `uint32_t`.
- Native API: SSDT + syscall (`SYSCALL`/`SYSRET`, fallback `INT 0x80`).
- Filesystem: VFS over FAT32/IXFS (NTFS partial), GPT/MBR, AHCI/NVMe/VirtIO.
- Desktop: compositor with acrylic/mica, taskbar, Start, terminal; compositor loop never returns.
