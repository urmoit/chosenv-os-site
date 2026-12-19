// The boot error registry the recovery pages are written from: one entry per
// BOOT_ERR_* code in src/boot/uefi/efi.h, each with a page at err/<code>/.
// The lookup form on err/index.html reads it.
(function () {
  'use strict';
  var ERRORS = [
    {
      "code": "0000",
      "name": "BOOT_ERR_OK",
      "title": "No error recorded"
    },
    {
      "code": "0001",
      "name": "BOOT_ERR_ELF_CORRUPT",
      "title": "The kernel image is damaged"
    },
    {
      "code": "0002",
      "name": "BOOT_ERR_EXIT_BS_FAIL",
      "title": "The firmware did not hand over the machine"
    },
    {
      "code": "0003",
      "name": "BOOT_ERR_KERNEL_NOT_FOUND",
      "title": "The kernel was not found"
    },
    {
      "code": "0004",
      "name": "BOOT_ERR_NO_SERIAL",
      "title": "No serial port was found"
    },
    {
      "code": "0005",
      "name": "BOOT_ERR_NO_GOP",
      "title": "No usable display mode"
    },
    {
      "code": "0006",
      "name": "BOOT_ERR_MMAP_OVERFLOW",
      "title": "The memory map did not fit"
    },
    {
      "code": "0007",
      "name": "BOOT_ERR_CONF_INVALID",
      "title": "boot.conf could not be read"
    },
    {
      "code": "0008",
      "name": "BOOT_ERR_ALLOC_FAIL",
      "title": "Memory could not be reserved for the kernel"
    },
    {
      "code": "0009",
      "name": "BOOT_ERR_MMAP_GEOMETRY",
      "title": "The memory map is malformed"
    },
    {
      "code": "000a",
      "name": "BOOT_ERR_MMAP_GETMAP_FAIL",
      "title": "The memory map could not be read"
    },
    {
      "code": "000b",
      "name": "BOOT_ERR_WATCHDOG_TIMEOUT",
      "title": "A boot step took too long"
    },
    {
      "code": "000c",
      "name": "BOOT_ERR_EBS_MMAP_FAIL",
      "title": "The memory map could not be refreshed"
    },
    {
      "code": "000d",
      "name": "BOOT_ERR_BOOT_INFO_RESERVED",
      "title": "The hand-over area is in use"
    },
    {
      "code": "000e",
      "name": "BOOT_ERR_ESP_TYPE_GUID",
      "title": "The boot partition has the wrong type"
    },
    {
      "code": "000f",
      "name": "BOOT_ERR_ESP_BPB",
      "title": "The boot partition's file system is damaged"
    },
    {
      "code": "0010",
      "name": "BOOT_ERR_ESP_MISSING_FILES",
      "title": "Files are missing from the boot partition"
    },
    {
      "code": "0011",
      "name": "BOOT_ERR_ROLLBACK_REFUSE",
      "title": "This kernel is older than allowed"
    },
    {
      "code": "0012",
      "name": "BOOT_ERR_UKI_PAYLOAD",
      "title": "The signed boot image could not be unpacked"
    },
    {
      "code": "0013",
      "name": "BOOT_ERR_UKI_DISK_OVERRIDE",
      "title": "A disk setting tried to override the signed image"
    },
    {
      "code": "0014",
      "name": "BOOT_ERR_FW_SETUP_RESET_RET",
      "title": "The firmware did not open its setup screen"
    },
    {
      "code": "0015",
      "name": "BOOT_ERR_TFTP_NOT_FOUND",
      "title": "The network boot server has no such file"
    },
    {
      "code": "0016",
      "name": "BOOT_ERR_TFTP_TIMEOUT",
      "title": "The network boot server did not answer"
    },
    {
      "code": "0017",
      "name": "BOOT_ERR_TFTP_OVER_CAP",
      "title": "A network boot file is too large"
    },
    {
      "code": "0018",
      "name": "BOOT_ERR_TFTP_DEVICE",
      "title": "The network transfer failed"
    },
    {
      "code": "0019",
      "name": "BOOT_ERR_HHDM_FAIL",
      "title": "The kernel's memory window could not be built"
    },
    {
      "code": "001a",
      "name": "BOOT_ERR_STORE_REJECTED",
      "title": "The boot entry store was not used"
    }
  ];
  var form = document.getElementById('lookup');
  if (!form) return;
  var input = document.getElementById('code'), msg = document.getElementById('code-msg');
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var raw = input.value.trim().toLowerCase().replace(/^0x/, '');
    if (!/^[0-9a-f]{1,8}$/.test(raw)) { msg.textContent = 'Type the code as hexadecimal digits, for example 0003.'; input.focus(); return; }
    var code = ('0000' + raw.replace(/^0+(?=.)/, '')).slice(-4);
    for (var i = 0; i < ERRORS.length; i++) {
      if (ERRORS[i].code === code) { location.href = code + '/'; return; }
    }
    msg.textContent = 'No boot error ' + code + ' is known. Check the digits on the screen.';
    input.focus();
  });
})();
