
.intel_syntax noprefix
.section .text
.global karaoke_init
.global karaoke_init_end
.global dispatch_path
.global label_path
.global reset_path
.global hd_scale_path
.extern oldsafe
.extern imp_protect
.extern imp_flush
.extern imp_process
.extern imp_module
.extern imp_proc
.extern oldlog
.macro chk off,n,src
 lea rsi,[rbx+\off]
 lea rdi,[rip+\src]
 mov ecx,\n
 repe cmpsb
 jne fail
.endm
.macro protect off,slot
 lea rcx,[rbx+\off]
 mov edx,0x1000
 mov r8d,0x40
 lea r9,[rsp+\slot]
 call qword ptr [rip+imp_protect]
 test eax,eax
 jz restore_fail
 inc r13d
.endm
.macro putjmp off,stub,len
 lea rdi,[rbx+\off]
 mov dword ptr [rdi],0x25ff
 mov word ptr [rdi+4],0
 lea rax,[rip+\stub]
 mov qword ptr [rdi+6],rax
 .if \len>14
 lea rdi,[rdi+14]
 mov ecx,\len-14
 mov al,0x90
 rep stosb
 .endif
.endm
.macro restore off,slot,count
 cmp r13d,\count
 jb 1f
 lea rcx,[rbx+\off]
 mov edx,0x1000
 mov r8d,dword ptr [rsp+\slot]
 lea r9,[rsp+0x40]
 call qword ptr [rip+imp_protect]
 test eax,eax
 jnz 1f
 mov r15d,1
1:
.endm
karaoke_init:
 push rbx
 push rsi
 push rdi
 push r12
 push r13
 push r14
 push r15
 sub rsp,0x60
 mov rbx,rcx
 call oldsafe
 mov r12d,eax
 test eax,eax
 jz exit
 cmp qword ptr [rip+game_base],0
 jne exit
 chk 0xfc111c,4,exp_max
 chk 0x58c7c5,4,exp_choice
 chk 0x58c7f1,20,exp_dispatch
 chk 0x81bd70,16,exp_label
 chk 0x861a4d,18,exp_reset
 chk 0x883a70,15,exp_hd
 chk 0x58aecb,5,exp_hud_call
 chk 0x58d861,5,exp_tv_call
 # ensure new local file is present; no external access.
 lea rcx,[rip+kernel32]
 call qword ptr [rip+imp_module]
 test rax,rax
 jz fail
 mov rcx,rax
 lea rdx,[rip+getattrs]
 call qword ptr [rip+imp_proc]
 test rax,rax
 jz fail
 lea rcx,[rip+english_w]
 call rax
 cmp eax,-1
 je fail
 test eax,0x10
 jnz fail
 xor r13d,r13d
 xor r15d,r15d
 protect 0x58c000,0x20
 protect 0x81b000,0x24
 protect 0x861000,0x28
 protect 0xfc1000,0x2c
 protect 0x883000,0x30
 mov qword ptr [rip+game_base],rbx
 mov dword ptr [rbx+0xfc111c],2
 mov dword ptr [rbx+0x58c7c5],0x5574023c
 putjmp 0x58c7f1,dispatch_path,20
 putjmp 0x81bd70,label_path,16
 putjmp 0x861a4d,reset_path,18
 putjmp 0x883a70,hd_scale_path,15
 call qword ptr [rip+imp_process]
 mov rcx,rax
 xor edx,edx
 xor r8d,r8d
 call qword ptr [rip+imp_flush]
 test eax,eax
 jnz patch_ok
 # All pages still writable. Restore original bytes rather than keep partial dispatch.
 mov rax,rbx
 lea rsi,[rip+exp_max]
 lea rdi,[rbx+0xfc111c]
 mov ecx,4
 rep movsb
 lea rsi,[rip+exp_choice]
 lea rdi,[rbx+0x58c7c5]
 mov ecx,4
 rep movsb
 lea rsi,[rip+exp_dispatch]
 lea rdi,[rbx+0x58c7f1]
 mov ecx,20
 rep movsb
 lea rsi,[rip+exp_label]
 lea rdi,[rbx+0x81bd70]
 mov ecx,16
 rep movsb
 lea rsi,[rip+exp_reset]
 lea rdi,[rbx+0x861a4d]
 mov ecx,18
 rep movsb
 lea rsi,[rip+exp_hd]
 lea rdi,[rbx+0x883a70]
 mov ecx,15
 rep movsb
 mov qword ptr [rip+game_base],0
 call qword ptr [rip+imp_process]
 mov rcx,rax
 xor edx,edx
 xor r8d,r8d
 call qword ptr [rip+imp_flush]
 jmp restore_fail
patch_ok:
 mov r14d,1
 jmp restore_all
restore_fail:
 xor r14d,r14d
restore_all:
 restore 0x883000,0x30,5
 restore 0xfc1000,0x2c,4
 restore 0x861000,0x28,3
 restore 0x81b000,0x24,2
 restore 0x58c000,0x20,1
 test r15d,r15d
 jz 2f
 lea rcx,[rip+restore_warn]
 call oldlog
2:
 test r14d,r14d
 jz fail
 lea rcx,[rip+ok_msg]
 call oldlog
 jmp exit
fail:
 lea rcx,[rip+fail_msg]
 call oldlog
exit:
 mov eax,r12d
 add rsp,0x60
 pop r15
 pop r14
 pop r13
 pop r12
 pop rdi
 pop rsi
 pop rbx
 ret
karaoke_init_end:
# Original 58c7f1 setting selects only EN/RU side; JP branch remains native.
# No calls in this stub and no changes to game stack.
dispatch_path:
 mov r10,qword ptr [rip+game_base]
 lea r9,[r10+0xd09e58]
 mov r8d,13
 lea rdx,[r10+0xd09ed0]
 cmp byte ptr [r10+0x11e2b9c],1
 jne 3f
 lea rdx,[rip+english]
3:
 lea r11,[r10+0x58c805]
 jmp r11
# Native row9 only, skip shared On/Off string lookup. R12 already owned by game.
label_path:
 movzx eax,byte ptr [r13+0x11e2b9c]
 lea r12,[rip+label_ru]
 cmp eax,1
 jne 4f
 lea r12,[rip+label_en]
 jmp 5f
4:
 cmp eax,2
 jne 5f
 lea r12,[rip+label_ja]
5:
 lea r11,[r13+0x81be0e]
 jmp r11
# Native Reset Game Settings also resets karaoke to RU.
reset_path:
 mov dword ptr [rbx+0x55],0x01640001
 mov byte ptr [rbx+0x50],1
 mov dword ptr [rbx+0x63],0x32010000
 mov byte ptr [rbx+0x5c],0
 mov r11,qword ptr [rip+game_base]
 lea r11,[r11+0x861a5f]
 jmp r11
# The renderer uses physical DDS dimensions multiplied by XMM2/XMM3.
# Only two chart draw calls and mode 0 use 2x lyric images. No global scale.
# Preserve original ABI and return address; all touched registers volatile.
hd_scale_path:
 mov r10,qword ptr [rip+game_base]
 cmp byte ptr [r10+0x11e2b9c],0
 jne hd_original
 mov r11,qword ptr [rsp]
 sub r11,r10
 cmp r11,0x58aed0
 je hd_do
 cmp r11,0x58d866
 jne hd_original
hd_do:
 vmulss xmm2,xmm2,dword ptr [rip+half]
 vmulss xmm3,xmm3,dword ptr [rip+half]
hd_original:
 mov rax,rsp
 mov qword ptr [rax+8],rbx
 mov qword ptr [rax+16],rbp
 mov qword ptr [rax+24],rsi
 lea r11,[r10+0x883a7f]
 jmp r11
.section .rodata
exp_hd: .byte 0x48,0x8b,0xc4,0x48,0x89,0x58,0x08,0x48,0x89,0x68,0x10,0x48,0x89,0x70,0x18
exp_hud_call: .byte 0xe8,0xa0,0x8b,0x2f,0x00
exp_tv_call: .byte 0xe8,0x0a,0x62,0x2f,0x00
.align 4
half: .float 0.5
exp_max: .byte 1,0,0,0
exp_choice: .byte 0x3c,1,0x75,0x55
exp_dispatch: .byte 0x4c,0x8d,0x0d,0x60,0xd6,0x77,0x00,0x41,0xb8,0x0d,0x00,0x00,0x00,0x48,0x8d,0x15,0xcb,0xd6,0x77,0x00
exp_label: .byte 0x0f,0xb6,0x05,0x25,0x6e,0x9c,0x00,0x48,0x8d,0x4d,0xa0,0xba,0x08,0x00,0x00,0x00
exp_reset: .byte 0xc7,0x43,0x55,0x01,0x00,0x64,0x01,0xc6,0x43,0x50,0x01,0xc7,0x43,0x63,0x00,0x00,0x01,0x32
english: .asciz "data/minigame/karaoke_en_o.par"
english_w: .short 100,97,116,97,47,109,105,110,105,103,97,109,101,47,107,97,114,97,111,107,101,95,101,110,95,111,46,112,97,114,0
kernel32: .short 107,101,114,110,101,108,51,50,46,100,108,108,0
getattrs: .asciz "GetFileAttributesW"
label_ru: .byte 0xc3,0xa1,0xc3,0xac,0xc3,0xbd,0xc3,0xbd,0xc2,0xa7,0xc3,0x86,0xc3,0x94,0
label_en: .byte 0xc3,0xb8,0xc3,0x85,0xc3,0x95,0xc3,0xb1,0xc3,0x86,0xc3,0x94,0xc3,0xbd,0xc2,0xa7,0xc3,0x86,0xc3,0x94,0
label_ja: .byte 0xc3,0x8f,0xc3,0x93,0xc3,0xbe,0xc3,0x85,0xc3,0xbd,0xc2,0xa7,0xc3,0x86,0xc3,0x94,0
ok_msg: .asciz "Karaoke HD prototype: three-state and guarded lyric scale hooks installed"
fail_msg: .asciz "Karaoke prototype: native fallback (guard or patch failure)"
restore_warn: .asciz "Karaoke prototype: page protection restore failed"
.section .bss
.align 8
game_base: .zero 8


