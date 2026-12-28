.intel_syntax noprefix
.section .text.bridge,"ax"
.global bridge,bridge_end
bridge:
 sub rsp,40
 # Original R4 bridge semantics, original EXE SHA gate precedes this call.
 mov rcx,rbx
 call geometry_init
 mov rcx,rbx
 call italic_init
ifdef_placeholder:
 # MAP & arcade calls inserted by build.py only when verified implementation supplied
 lea r12,[rip+feature_label]
 add rsp,40
 ret
bridge_end:
.section .note.GNU-stack,"",@progbits
