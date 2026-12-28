.intel_syntax noprefix
.section .text.skip_guard,"ax"
.global skip_guarded_init,skip_guarded_init_end
skip_guarded_init:
 sub rsp,40
 mov [rsp+32],rcx
 lea rcx,[rip+.path]
 lea rdx,[rip+.sha]
 mov r8d,5568512
 call verify_asset
 test eax,eax
 jz .blocked
 mov rcx,[rsp+32]
 call skip_init
 add rsp,40
 ret
.blocked:
 lea rcx,[rip+.log]
 call yui_log
 xor eax,eax
 add rsp,40
 ret
skip_guarded_init_end:
.section .rodata.skip_guard,"a"
.path: .asciz "data\\2d\\sprite_en.par"
.log: .asciz "Skip: exact sprite SHA mismatch; blocked"
.sha: .byte 0x7c,0xe5,0xbb,0x4b,0x40,0x62,0x9f,0x46,0x3a,0x51,0x52,0x80,0xd4,0x80,0x09,0xc5,0xcd,0x29,0x7c,0x18,0xde,0x5e,0xf4,0x71,0xfd,0x53,0x91,0x34,0x59,0x88,0xad,0x0f
.section .note.GNU-stack,"",@progbits
.size skip_guarded_init,skip_guarded_init_end-skip_guarded_init
