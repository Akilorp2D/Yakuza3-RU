.intel_syntax noprefix
.section .text.bridge,"ax"
.global bridge
bridge:
 sub rsp,40
 mov rcx,rbx
 call geometry_init
 lea r12,[rip+feature_label]
 add rsp,40
 ret
