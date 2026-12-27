SECTIONS {
 .  =  0x58000;
 .rx : { *(.text*) *(.rodata*) }
 .  =  0x5a000;
 __data_start  =  .;
 .rw (NOLOAD) : { *(.bss*) *(COMMON) }
 __data_end  =  .;
 /DISCARD/ : { *(.eh_frame*) *(.note*) *(.comment*) }
}
imp_module = 0x3c300;
imp_proc = 0x3c310;
imp_protect = 0x3c390;
imp_dispatchw = 0x3c448;
imp_peekw = 0x3c450;
oldlog = 0x1800;
