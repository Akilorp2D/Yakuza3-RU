SECTIONS {
 . = 0x53000;
 .text : { *(.text) }
 /DISCARD/ : { *(.note*) *(.eh_frame*) *(.data*) *(.bss*) }
}
wide_msg = 0x3a780;
game_base = 0x3a7d8;
imp_module = 0x3c300;
imp_proc = 0x3c310;
log = 0x1800;
