ENTRY(bridge)
SECTIONS {
 . = 0x52000;
 .text : { *(.text.bridge) *(.text .text.*) *(.rodata .rodata.*) }
 /DISCARD/ : { *(.eh_frame*) *(.note*) *(.comment*) *(.data*) *(.bss*) }
}
game_base = 0x3a8d0;
hook_count = 0xa028;
yui_hook_call = 0x1e60;
rollback_to = 0x1f90;
yui_log = 0x1800;
feature_label = 0x61a8;
