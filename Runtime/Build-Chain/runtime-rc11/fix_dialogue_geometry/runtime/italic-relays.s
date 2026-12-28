.intel_syntax noprefix
.section .text
.globl shear_a_start,shear_a_end,shear_b_start,shear_b_end
shear_a_start:
  vmovss xmm2,[rsp+0x64]
  vmulss xmm0,xmm11,DWORD PTR [rip+.La_half]
  vsubss xmm2,xmm2,xmm0
  jmp .La_end
.La_half:
  .long 0x3f000000
.La_end:
shear_a_end:
shear_b_start:
  vmovss xmm0,[rsp+0x64]
  vmulss xmm2,xmm11,DWORD PTR [rip+.Lb_half]
  vsubss xmm0,xmm0,xmm2
  jmp .Lb_end
.Lb_half:
  .long 0x3f000000
.Lb_end:
shear_b_end:
