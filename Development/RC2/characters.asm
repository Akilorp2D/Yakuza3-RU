
recovered/Yakuza3.exe:     file format pei-x86-64


Disassembly of section .text:

00000001407f18d0 <.text+0x7f08d0>:
   1407f18d0:	c2 00 00             	ret    0x0
   1407f18d3:	cc                   	int3
   1407f18d4:	cc                   	int3
   1407f18d5:	cc                   	int3
   1407f18d6:	cc                   	int3
   1407f18d7:	cc                   	int3
   1407f18d8:	cc                   	int3
   1407f18d9:	cc                   	int3
   1407f18da:	cc                   	int3
   1407f18db:	cc                   	int3
   1407f18dc:	cc                   	int3
   1407f18dd:	cc                   	int3
   1407f18de:	cc                   	int3
   1407f18df:	cc                   	int3
   1407f18e0:	48 8b c4             	mov    rax,rsp
   1407f18e3:	57                   	push   rdi
   1407f18e4:	48 81 ec 90 00 00 00 	sub    rsp,0x90
   1407f18eb:	48 c7 40 88 fe ff ff 	mov    QWORD PTR [rax-0x78],0xfffffffffffffffe
   1407f18f2:	ff 
   1407f18f3:	48 89 58 10          	mov    QWORD PTR [rax+0x10],rbx
   1407f18f7:	48 89 68 18          	mov    QWORD PTR [rax+0x18],rbp
   1407f18fb:	48 89 70 20          	mov    QWORD PTR [rax+0x20],rsi
   1407f18ff:	48 8b 05 da 73 96 00 	mov    rax,QWORD PTR [rip+0x9673da]        # 0x141158ce0
   1407f1906:	48 33 c4             	xor    rax,rsp
   1407f1909:	48 89 84 24 80 00 00 	mov    QWORD PTR [rsp+0x80],rax
   1407f1910:	00 
   1407f1911:	48 8b e9             	mov    rbp,rcx
   1407f1914:	48 8b 35 fd 68 9a 00 	mov    rsi,QWORD PTR [rip+0x9a68fd]        # 0x141198218
   1407f191b:	48 85 f6             	test   rsi,rsi
   1407f191e:	74 10                	je     0x1407f1930
   1407f1920:	48 8b be c8 04 00 00 	mov    rdi,QWORD PTR [rsi+0x4c8]
   1407f1927:	48 8b b6 f8 04 00 00 	mov    rsi,QWORD PTR [rsi+0x4f8]
   1407f192e:	eb 04                	jmp    0x1407f1934
   1407f1930:	33 ff                	xor    edi,edi
   1407f1932:	8b f7                	mov    esi,edi
   1407f1934:	83 79 10 00          	cmp    DWORD PTR [rcx+0x10],0x0
   1407f1938:	75 5a                	jne    0x1407f1994
   1407f193a:	48 8b cf             	mov    rcx,rdi
   1407f193d:	e8 de 70 a2 ff       	call   0x140218a20
   1407f1942:	85 c0                	test   eax,eax
   1407f1944:	74 4e                	je     0x1407f1994
   1407f1946:	c7 45 10 01 00 00 00 	mov    DWORD PTR [rbp+0x10],0x1
   1407f194d:	48 85 f6             	test   rsi,rsi
   1407f1950:	74 42                	je     0x1407f1994
   1407f1952:	e8 f9 32 aa ff       	call   0x140294c50
   1407f1957:	48 8b d8             	mov    rbx,rax
   1407f195a:	ba 04 00 00 00       	mov    edx,0x4
   1407f195f:	48 8b c8             	mov    rcx,rax
   1407f1962:	e8 29 ea b4 ff       	call   0x140340390
   1407f1967:	45 33 c0             	xor    r8d,r8d
   1407f196a:	41 8d 50 02          	lea    edx,[r8+0x2]
   1407f196e:	48 8b 48 10          	mov    rcx,QWORD PTR [rax+0x10]
   1407f1972:	e8 89 39 b5 ff       	call   0x140345300
   1407f1977:	ba 07 00 00 00       	mov    edx,0x7
   1407f197c:	48 8b cb             	mov    rcx,rbx
   1407f197f:	e8 0c ea b4 ff       	call   0x140340390
   1407f1984:	45 33 c0             	xor    r8d,r8d
   1407f1987:	41 8d 50 02          	lea    edx,[r8+0x2]
   1407f198b:	48 8b 48 10          	mov    rcx,QWORD PTR [rax+0x10]
   1407f198f:	e8 6c 39 b5 ff       	call   0x140345300
   1407f1994:	48 8b cf             	mov    rcx,rdi
   1407f1997:	e8 54 70 a2 ff       	call   0x1402189f0
   1407f199c:	85 c0                	test   eax,eax
   1407f199e:	74 07                	je     0x1407f19a7
   1407f19a0:	c7 45 14 01 00 00 00 	mov    DWORD PTR [rbp+0x14],0x1
   1407f19a7:	48 85 f6             	test   rsi,rsi
   1407f19aa:	0f 84 90 00 00 00    	je     0x1407f1a40
   1407f19b0:	48 8b ce             	mov    rcx,rsi
   1407f19b3:	e8 98 37 aa ff       	call   0x140295150
   1407f19b8:	85 c0                	test   eax,eax
   1407f19ba:	0f 85 80 00 00 00    	jne    0x1407f1a40
   1407f19c0:	48 8d 4c 24 30       	lea    rcx,[rsp+0x30]
   1407f19c5:	e8 46 fc 08 00       	call   0x140881610
   1407f19ca:	90                   	nop
   1407f19cb:	48 8b cf             	mov    rcx,rdi
   1407f19ce:	e8 ed 6f a2 ff       	call   0x1402189c0
   1407f19d3:	85 c0                	test   eax,eax
   1407f19d5:	74 25                	je     0x1407f19fc
   1407f19d7:	83 f8 02             	cmp    eax,0x2
   1407f19da:	74 3c                	je     0x1407f1a18
   1407f19dc:	48 8b cf             	mov    rcx,rdi
   1407f19df:	e8 ec 6f a2 ff       	call   0x1402189d0
   1407f19e4:	85 c0                	test   eax,eax
   1407f19e6:	75 30                	jne    0x1407f1a18
   1407f19e8:	48 8b cf             	mov    rcx,rdi
   1407f19eb:	e8 40 70 a2 ff       	call   0x140218a30
   1407f19f0:	85 c0                	test   eax,eax
   1407f19f2:	74 24                	je     0x1407f1a18
   1407f19f4:	41 b8 3d 00 00 00    	mov    r8d,0x3d
   1407f19fa:	eb 10                	jmp    0x1407f1a0c
   1407f19fc:	48 8b cf             	mov    rcx,rdi
   1407f19ff:	e8 cc 6f a2 ff       	call   0x1402189d0
   1407f1a04:	85 c0                	test   eax,eax
   1407f1a06:	75 10                	jne    0x1407f1a18
   1407f1a08:	44 8d 40 16          	lea    r8d,[rax+0x16]
   1407f1a0c:	33 d2                	xor    edx,edx
   1407f1a0e:	48 8d 4c 24 30       	lea    rcx,[rsp+0x30]
   1407f1a13:	e8 88 fc 08 00       	call   0x1408816a0
   1407f1a18:	ba 01 00 00 00       	mov    edx,0x1
   1407f1a1d:	44 8d 42 02          	lea    r8d,[rdx+0x2]
   1407f1a21:	48 8d 4c 24 30       	lea    rcx,[rsp+0x30]
   1407f1a26:	e8 75 fc 08 00       	call   0x1408816a0
   1407f1a2b:	48 8d 4c 24 30       	lea    rcx,[rsp+0x30]
   1407f1a30:	e8 7b fc 08 00       	call   0x1408816b0
   1407f1a35:	90                   	nop
   1407f1a36:	48 8d 4c 24 30       	lea    rcx,[rsp+0x30]
   1407f1a3b:	e8 10 fc 08 00       	call   0x140881650
   1407f1a40:	48 8b 8c 24 80 00 00 	mov    rcx,QWORD PTR [rsp+0x80]
   1407f1a47:	00 
   1407f1a48:	48 33 cc             	xor    rcx,rsp
   1407f1a4b:	e8 60 77 35 00       	call   0x140b491b0
   1407f1a50:	4c 8d 9c 24 90 00 00 	lea    r11,[rsp+0x90]
   1407f1a57:	00 
   1407f1a58:	49 8b 5b 18          	mov    rbx,QWORD PTR [r11+0x18]
   1407f1a5c:	49 8b 6b 20          	mov    rbp,QWORD PTR [r11+0x20]
   1407f1a60:	49 8b 73 28          	mov    rsi,QWORD PTR [r11+0x28]
   1407f1a64:	49 8b e3             	mov    rsp,r11
   1407f1a67:	5f                   	pop    rdi
   1407f1a68:	c3                   	ret
   1407f1a69:	cc                   	int3
   1407f1a6a:	cc                   	int3
   1407f1a6b:	cc                   	int3
   1407f1a6c:	cc                   	int3
   1407f1a6d:	cc                   	int3
   1407f1a6e:	cc                   	int3
   1407f1a6f:	cc                   	int3
   1407f1a70:	48 8b 05 a1 67 9a 00 	mov    rax,QWORD PTR [rip+0x9a67a1]        # 0x141198218
   1407f1a77:	48 85 c0             	test   rax,rax
   1407f1a7a:	74 10                	je     0x1407f1a8c
   1407f1a7c:	48 8b 88 c8 04 00 00 	mov    rcx,QWORD PTR [rax+0x4c8]
   1407f1a83:	48 85 c9             	test   rcx,rcx
   1407f1a86:	0f 85 04 d8 9f ff    	jne    0x1401ef290
   1407f1a8c:	c3                   	ret
   1407f1a8d:	cc                   	int3
   1407f1a8e:	cc                   	int3
   1407f1a8f:	cc                   	int3
   1407f1a90:	8b 41 14             	mov    eax,DWORD PTR [rcx+0x14]
   1407f1a93:	c3                   	ret
   1407f1a94:	cc                   	int3
   1407f1a95:	cc                   	int3
   1407f1a96:	cc                   	int3
   1407f1a97:	cc                   	int3
   1407f1a98:	cc                   	int3
   1407f1a99:	cc                   	int3
   1407f1a9a:	cc                   	int3
   1407f1a9b:	cc                   	int3
   1407f1a9c:	cc                   	int3
   1407f1a9d:	cc                   	int3
   1407f1a9e:	cc                   	int3
   1407f1a9f:	cc                   	int3
   1407f1aa0:	8b 41 14             	mov    eax,DWORD PTR [rcx+0x14]
   1407f1aa3:	c3                   	ret
   1407f1aa4:	cc                   	int3
   1407f1aa5:	cc                   	int3
   1407f1aa6:	cc                   	int3
   1407f1aa7:	cc                   	int3
   1407f1aa8:	cc                   	int3
   1407f1aa9:	cc                   	int3
   1407f1aaa:	cc                   	int3
   1407f1aab:	cc                   	int3
   1407f1aac:	cc                   	int3
   1407f1aad:	cc                   	int3
   1407f1aae:	cc                   	int3
   1407f1aaf:	cc                   	int3
   1407f1ab0:	40 53                	rex push rbx
   1407f1ab2:	48 83 ec 20          	sub    rsp,0x20
   1407f1ab6:	33 db                	xor    ebx,ebx
   1407f1ab8:	45 33 c0             	xor    r8d,r8d
   1407f1abb:	48 89 59 10          	mov    QWORD PTR [rcx+0x10],rbx
   1407f1abf:	48 8b 0d 52 67 9a 00 	mov    rcx,QWORD PTR [rip+0x9a6752]        # 0x141198218
   1407f1ac6:	8d 53 5c             	lea    edx,[rbx+0x5c]
   1407f1ac9:	e8 b2 de a7 ff       	call   0x14026f980
   1407f1ace:	48 8b 05 43 67 9a 00 	mov    rax,QWORD PTR [rip+0x9a6743]        # 0x141198218
   1407f1ad5:	48 85 c0             	test   rax,rax
   1407f1ad8:	74 07                	je     0x1407f1ae1
   1407f1ada:	48 8b 98 c8 04 00 00 	mov    rbx,QWORD PTR [rax+0x4c8]
   1407f1ae1:	4c 8d 0d 70 9e 55 00 	lea    r9,[rip+0x559e70]        # 0x140d4b958
   1407f1ae8:	48 8b cb             	mov    rcx,rbx
   1407f1aeb:	4c 8d 05 8e 9e 55 00 	lea    r8,[rip+0x559e8e]        # 0x140d4b980
   1407f1af2:	48 8d 15 af 9e 55 00 	lea    rdx,[rip+0x559eaf]        # 0x140d4b9a8
   1407f1af9:	e8 e2 6d a2 ff       	call   0x1402188e0
   1407f1afe:	48 8b 05 13 67 9a 00 	mov    rax,QWORD PTR [rip+0x9a6713]        # 0x141198218
   1407f1b05:	48 85 c0             	test   rax,rax
   1407f1b08:	74 79                	je     0x1407f1b83
   1407f1b0a:	48 83 b8 f8 04 00 00 	cmp    QWORD PTR [rax+0x4f8],0x0
   1407f1b11:	00 
   1407f1b12:	74 6f                	je     0x1407f1b83
   1407f1b14:	48 89 7c 24 30       	mov    QWORD PTR [rsp+0x30],rdi
   1407f1b19:	e8 32 31 aa ff       	call   0x140294c50
   1407f1b1e:	ba 04 00 00 00       	mov    edx,0x4
   1407f1b23:	48 8b c8             	mov    rcx,rax
   1407f1b26:	48 8b d8             	mov    rbx,rax
   1407f1b29:	e8 62 e8 b4 ff       	call   0x140340390
   1407f1b2e:	bf 00 e0 00 00       	mov    edi,0xe000
   1407f1b33:	ba 04 00 00 00       	mov    edx,0x4
   1407f1b38:	48 8b 48 10          	mov    rcx,QWORD PTR [rax+0x10]
   1407f1b3c:	66 89 79 4c          	mov    WORD PTR [rcx+0x4c],di
   1407f1b40:	48 8b cb             	mov    rcx,rbx
   1407f1b43:	e8 48 e8 b4 ff       	call   0x140340390
   1407f1b48:	48 8b c8             	mov    rcx,rax
   1407f1b4b:	33 d2                	xor    edx,edx
   1407f1b4d:	e8 ae ec b4 ff       	call   0x140340800
   1407f1b52:	ba 07 00 00 00       	mov    edx,0x7
   1407f1b57:	48 8b cb             	mov    rcx,rbx
   1407f1b5a:	e8 31 e8 b4 ff       	call   0x140340390
   1407f1b5f:	ba 07 00 00 00       	mov    edx,0x7
   1407f1b64:	48 8b 48 10          	mov    rcx,QWORD PTR [rax+0x10]
   1407f1b68:	66 89 79 4c          	mov    WORD PTR [rcx+0x4c],di
   1407f1b6c:	48 8b cb             	mov    rcx,rbx
   1407f1b6f:	e8 1c e8 b4 ff       	call   0x140340390
   1407f1b74:	48 8b c8             	mov    rcx,rax
   1407f1b77:	33 d2                	xor    edx,edx
   1407f1b79:	e8 82 ec b4 ff       	call   0x140340800
   1407f1b7e:	48 8b 7c 24 30       	mov    rdi,QWORD PTR [rsp+0x30]
   1407f1b83:	48 83 c4 20          	add    rsp,0x20
   1407f1b87:	5b                   	pop    rbx
   1407f1b88:	c3                   	ret
   1407f1b89:	cc                   	int3
   1407f1b8a:	cc                   	int3
   1407f1b8b:	cc                   	int3
   1407f1b8c:	cc                   	int3
   1407f1b8d:	cc                   	int3
   1407f1b8e:	cc                   	int3
   1407f1b8f:	cc                   	int3
