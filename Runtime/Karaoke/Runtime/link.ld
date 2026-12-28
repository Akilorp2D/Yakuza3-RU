SECTIONS {
 . = 0x5b000;
 .rx : { *(.text*) *(.rodata*) }
 . = 0x5c000;
 .rw (NOLOAD) : { *(.bss*) }
 /DISCARD/ : { *(.note*) *(.comment*) }
}
oldsafe = 0x58db0;
imp_protect = 0x3c390;
imp_flush = 0x3c2d0;
imp_process = 0x3c2e0;
imp_module = 0x3c300;
imp_proc = 0x3c310;
oldlog = 0x1800;

