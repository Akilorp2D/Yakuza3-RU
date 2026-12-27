.intel_syntax noprefix
.text
.global patch_peek
# At exact success block of name_peek, RBX=MSG*, EAX=success.
# Preserve native result and original wide-message identity.
patch_peek:
    mov QWORD PTR [rip+wide_msg], rbx
    sub rsp, 0x188
    mov DWORD PTR [rsp+0x168],eax
    cmp DWORD PTR [rbx+8],0x100
    jne done
    mov rax,QWORD PTR [rip+game_base]
    mov rdx,QWORD PTR [rax+0x11c6338]
    test rdx,rdx
    jz done
    cmp QWORD PTR [rbx],rdx
    jne done
    lea rcx,[rip+user32]
    call QWORD PTR [rip+imp_module]
    test rax,rax
    jz done
    mov QWORD PTR [rsp+0x160],rax
    mov rcx,rax
    lea rdx,[rip+getforeground]
    call QWORD PTR [rip+imp_proc]
    test rax,rax
    jz done
    call rax
    cmp rax,QWORD PTR [rbx]
    jne done
    mov rcx,QWORD PTR [rsp+0x160]
    lea rdx,[rip+getstate]
    call QWORD PTR [rip+imp_proc]
    test rax,rax
    jz done
    lea rcx,[rsp+0x40]
    call rax
    test eax,eax
    jz done
    # Ignore control and Alt chords.
    test BYTE PTR [rsp+0x40+0x11],0x80
    jnz done
    test BYTE PTR [rsp+0x40+0x12],0x80
    jnz done
    mov rcx,QWORD PTR [rsp+0x160]
    lea rdx,[rip+tounicode]
    call QWORD PTR [rip+imp_proc]
    test rax,rax
    jz done
    mov QWORD PTR [rsp+0x158],rax
    mov rax,QWORD PTR [rip+game_base]
    xor ecx,ecx
    call QWORD PTR [rax+0xc2aa18]
    mov QWORD PTR [rsp+0x30],rax
    mov ecx,DWORD PTR [rbx+0x10]
    mov edx,DWORD PTR [rbx+0x18]
    shr edx,16
    and edx,0xff
    lea r8,[rsp+0x40]
    lea r9,[rsp+0x140]
    mov DWORD PTR [rsp+0x20],4
    mov DWORD PTR [rsp+0x28],4
    call QWORD PTR [rsp+0x158]
    cmp eax,1
    jne done
    movzx eax,WORD PTR [rsp+0x140]
    cmp eax,0x401
    je synth
    cmp eax,0x451
    je synth
    sub eax,0x410
    cmp eax,0x3f
    ja done
    add eax,0x410
synth:
    # Turn only Russian key-down messages into a Unicode WM_CHAR. The subsequent
    # native TranslateMessage sees a character message and does not enqueue a
    # second ANSI character. Current game-specific dispatch delivers this word.
    mov DWORD PTR [rbx+8],0x102
    mov QWORD PTR [rbx+0x10],rax
    lea rcx,[rip+log_line]
    call log
done:
    mov eax,DWORD PTR [rsp+0x168]
    add rsp,0x188
    ret
.global patch_peek_end
patch_peek_end:
.p2align 2
user32: .short 'u','s','e','r','3','2','.','d','l','l',0
getforeground: .asciz "GetForegroundWindow"
getstate: .asciz "GetKeyboardState"
tounicode: .asciz "ToUnicodeEx"
log_line: .asciz "Name: scoped physical Cyrillic key translated"

.p2align 4
.global match_scope
match_scope:
    # Called after original popup creation, resets queue for every popup,
    # including rejected callers. All pump/editor operations are main-thread.
    mov DWORD PTR [rip+qhead],0
    mov DWORD PTR [rip+qtail],0
    lea rcx,[rdx+0x503edd]
    cmp rsi,rcx
    je scope_done
    lea rcx,[rdx+0x503ff3]
    cmp rsi,rcx
    je scope_done
    lea rcx,[rdx+0x7da3cd]
    cmp rsi,rcx
scope_done:
    ret

.p2align 4
.global queue_char
queue_char:
    # exact scoped HWND WM_CHAR; only recognized Cyrillic or ASCII.
    mov rax,QWORD PTR [rcx+0x10]
    cmp rax,0x7f
    jbe enqueue
    cmp rax,0x401
    je enqueue
    cmp rax,0x451
    je enqueue
    cmp rax,0x410
    jb qdone
    cmp rax,0x44f
    ja qdone
enqueue:
    mov edx,DWORD PTR [rip+qtail]
    lea r9d,[rdx+1]
    and r9d,63
    cmp r9d,DWORD PTR [rip+qhead]
    je qdone
    lea rcx,[rip+qbuf]
    mov WORD PTR [rcx+rdx*2],ax
    mov DWORD PTR [rip+qtail],r9d
qdone:
    xor eax,eax
    ret

.p2align 4
.global pull_char
pull_char:
    # caller has checked exact popup/vtable/cap/engine editor state.
    # Read physical device character unchanged when FIFO empty.
    movzx r9d,WORD PTR [r12+0x138]
    test r9d,r9d
    jnz pdone
    mov eax,DWORD PTR [rip+qhead]
    cmp eax,DWORD PTR [rip+qtail]
    je pdone
    lea rcx,[rip+qbuf]
    movzx r9d,WORD PTR [rcx+rax*2]
    mov WORD PTR [r12+0x138],r9w
    inc eax
    and eax,63
    mov DWORD PTR [rip+qhead],eax
pdone:
    mov eax,r9d
    ret
