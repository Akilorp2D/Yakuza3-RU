ENTRY(bridge)
SECTIONS {
 . = 0x54000;
 .text : { *(.text.bridge) *(.text.italic) *(.text .text.*) *(.rodata .rodata.*) }
 /DISCARD/ : { *(.eh_frame*) *(.note*) *(.comment*) *(.data*) *(.bss*) }
}
game_base = 0x3a8d0;
hook_count = 0xa028;
geometry_init = 0x524c0;
yui_hook_branch = 0x1820;
yui_hook_call = 0x1e60;
rollback_to = 0x1f90;
yui_log = 0x1800;
feature_label = 0x61a8;
write_code = 0x1380;
TerminateProcess = 0x4c10;
GetCurrentProcess = 0x4ca0;
yui_GetCurrentProcess = 0x5030;
yui_FlushInstructionCache = 0x5038;
yui_VirtualProtect = 0x5040;
exe_path = 0x2a760;
read_hash_expected = 0x1420;
GetModuleHandleW = 0x4c80;
GetProcAddress = 0x4c70;
CreateFileW = 0x4cd0;
ReadFile = 0x4c20;
GetFileSizeEx = 0x4c98;
CloseHandle = 0x4cd8;
GetProcessHeap = 0x4c68;
HeapAlloc = 0x4c50;
HeapFree = 0x4c48;
BCryptOpenAlgorithmProvider = 0x3bc0;
BCryptGetProperty = 0x3bd0;
BCryptCreateHash = 0x3be8;
BCryptHashData = 0x3bc8;
BCryptFinishHash = 0x3bd8;
BCryptDestroyHash = 0x3be0;
BCryptCloseAlgorithmProvider = 0x3bf0;
