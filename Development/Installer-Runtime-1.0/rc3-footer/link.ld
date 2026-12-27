ENTRY(new_init)
SECTIONS {
 .  =  0x57000;
 .text : { *(.text.bridge) *(.text .text.*) *(.rodata .rodata.*) }
 /DISCARD/ : { *(.eh_frame*) *(.note*) *(.comment*) *(.data*) *(.bss*) }
}
old_init = 0x55f40;
game_base = 0x3a8d0;
yui_hook_call = 0x1e60;
yui_log = 0x1800;
