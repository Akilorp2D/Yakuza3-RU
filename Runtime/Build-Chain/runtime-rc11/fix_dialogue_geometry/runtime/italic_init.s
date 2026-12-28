.intel_syntax noprefix
.section .text.italic,"ax"
.global italic_init, italic_init_end
# Windows x64: RCX = validated game base. No game disk changes. Two atomic sites
# managed by existing branch installer (VirtualProtect, exact source checks,
# signed rel32 allocation near game, write/flush/protect, verified rollback).
italic_init:
  sub rsp,88
  mov [rsp+0x40],rcx
  cmp DWORD PTR [rcx+0x47588b],0x5410fac5
  jne .blocked
  cmp WORD PTR [rcx+0x47588f],0x6424
  jne .blocked
  cmp DWORD PTR [rcx+0x475984],0x4410fac5
  jne .blocked
  cmp WORD PTR [rcx+0x475988],0x6424
  jne .blocked
  cmp DWORD PTR [rcx+0x4758a0],0xc258a2c5
  jne .blocked
  cmp DWORD PTR [rcx+0x47598a],0xd058a2c5
  jne .blocked
  cmp DWORD PTR [rcx+0xc4fd1c],0x41000000
  jne .blocked
  mov eax,DWORD PTR [rip+hook_count]
  mov [rsp+0x48],eax
  lea rax,[rcx+0x475891]
  mov [rsp+0x30],rax
  mov DWORD PTR [rsp+0x28],24
  lea rax,[rip+shear_a_start]
  mov [rsp+0x20],rax
  lea rcx,[rcx+0x47588b]
  lea rdx,[rip+.expect_a]
  mov r8d,6
  mov r9d,1
  call yui_hook_branch
  test eax,eax
  jz .failed
  mov rcx,[rsp+0x40]
  lea rax,[rcx+0x47598a]
  mov [rsp+0x30],rax
  mov DWORD PTR [rsp+0x28],24
  lea rax,[rip+shear_b_start]
  mov [rsp+0x20],rax
  lea rcx,[rcx+0x475984]
  lea rdx,[rip+.expect_b]
  mov r8d,6
  mov r9d,1
  call yui_hook_branch
  test eax,eax
  jz .failed
  lea rcx,[rip+.okay_text]
  call yui_log
  mov eax,1
  add rsp,88
  ret
.failed:
  mov ecx,[rsp+0x48]
  call rollback_to
  lea rcx,[rip+.fail_text]
  call yui_log
  xor eax,eax
  add rsp,88
  ret
.blocked:
  lea rcx,[rip+.blocked_text]
  call yui_log
  xor eax,eax
  add rsp,88
  ret
italic_init_end:
.section .rodata.italic,"a"
.expect_a: .byte 0xc5,0xfa,0x10,0x54,0x24,0x64
.expect_b: .byte 0xc5,0xfa,0x10,0x44,0x24,0x64
.okay_text: .asciz "Italic: both glyph quad paths centered; game display NOT TESTED"
.fail_text: .asciz "Italic: hook failed; previous glyph geometry restored"
.blocked_text: .asciz "Italic: renderer mismatch; original remains"
.section .note.GNU-stack,"",@progbits
