.intel_syntax noprefix
.text
.global run_dispatch
run_dispatch:
 mov eax,edi
 lea rcx,[rsi+24]
 mov edx,0xdeadbeef
 vmovups xmm5,[rip+position]
 vmovss xmm7,[rip+height]
 vmovss xmm8,[rip+height]
 vmovss xmm9,[rip+step]
 vmovss xmm10,[rip+left]
 vmovss xmm11,[rip+step]
 jmp arcade_dispatch
.section .rodata
.align 16
position: .float 10,20,30,40
height: .float 12
step: .float 0.0625
left: .float 0.0
.section .note.GNU-stack,"",@progbits
