.intel_syntax noprefix
.text
.global run_relay
# SysV rdi=ptr, esi=mode, xmm0=origin, xmm1=shear, rdx=output
run_relay:
 sub rsp,0x78
 vmovss [rsp+0x5c],xmm0 # after CALL push, relay [rsp+0x64] points here
 vmovaps xmm11,xmm1
 xor eax,eax
 cmp eax,eax
 call rdi
 pushfq
 pop rax
 cmp esi,0
 jne .b
 vmovaps xmm0,xmm2
.b:
 vmovss [rdx],xmm0
 vaddss xmm1,xmm0,xmm11
 vmovss [rdx+4],xmm1
 vmovss [rdx+8],xmm0
 vmovss xmm3,[rip+.width]
 vaddss xmm1,xmm1,xmm3
 vmovss [rdx+12],xmm1
 vaddss xmm0,xmm0,xmm3
 vmovss [rdx+16],xmm0
 # before call CMP 0,0 ZF=PF=1, CF/SF/OF/AF=0.
 and eax,0x8d5
 cmp eax,0x44
 sete al
 movzx eax,al
 add rsp,0x78
 ret
.width: .float 21
.section .note.GNU-stack,"",@progbits
