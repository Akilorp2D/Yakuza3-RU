.intel_syntax noprefix
.section .text.bridge,"ax"
.global new_init,new_init_end,footer_relay
new_init:
 sub rsp,40
 mov [rsp+32],rcx
 call old_init
 mov rcx,[rsp+32]
 call footer_init
 add rsp,40
 ret
new_init_end:
footer_relay:
 mov r9,rbx
 jmp footer_draw
.section .note.GNU-stack,"",@progbits
