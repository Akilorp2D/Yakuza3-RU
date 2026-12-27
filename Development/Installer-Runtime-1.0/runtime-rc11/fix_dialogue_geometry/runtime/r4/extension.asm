
extension.elf:     file format elf64-x86-64


Disassembly of section .text:

0000000000052000 <bridge>:
   52000:	48 83 ec 28          	sub    rsp,0x28
   52004:	48 89 d9             	mov    rcx,rbx
   52007:	e8 b4 04 00 00       	call   524c0 <geometry_init>
   5200c:	4c 8d 25 95 41 fb ff 	lea    r12,[rip+0xfffffffffffb4195]        # 61a8 <feature_label>
   52013:	48 83 c4 28          	add    rsp,0x28
   52017:	c3                   	ret
   52018:	0f 1f 84 00 00 00 00 	nop    DWORD PTR [rax+rax*1+0x0]
   5201f:	00 

0000000000052020 <stat_draw>:
   52020:	57                   	push   rdi
   52021:	56                   	push   rsi
   52022:	53                   	push   rbx
   52023:	48 83 ec 40          	sub    rsp,0x40
   52027:	48 85 d2             	test   rdx,rdx
   5202a:	74 05                	je     52031 <stat_draw+0x11>
   5202c:	80 3a e2             	cmp    BYTE PTR [rdx],0xe2
   5202f:	74 1f                	je     52050 <stat_draw+0x30>
   52031:	48 8b 05 98 88 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe8898]        # 3a8d0 <game_base>
   52038:	48 83 c4 40          	add    rsp,0x40
   5203c:	5b                   	pop    rbx
   5203d:	5e                   	pop    rsi
   5203e:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   52044:	5f                   	pop    rdi
   52045:	ff e0                	jmp    rax
   52047:	66 0f 1f 84 00 00 00 	nop    WORD PTR [rax+rax*1+0x0]
   5204e:	00 00 
   52050:	80 7a 01 96          	cmp    BYTE PTR [rdx+0x1],0x96
   52054:	75 db                	jne    52031 <stat_draw+0x11>
   52056:	0f b6 7a 02          	movzx  edi,BYTE PTR [rdx+0x2]
   5205a:	40 80 ff b2          	cmp    dil,0xb2
   5205e:	74 06                	je     52066 <stat_draw+0x46>
   52060:	40 80 ff bc          	cmp    dil,0xbc
   52064:	75 cb                	jne    52031 <stat_draw+0x11>
   52066:	41 ba 03 00 00 00    	mov    r10d,0x3
   5206c:	45 31 db             	xor    r11d,r11d
   5206f:	48 be 00 00 00 00 01 	movabs rsi,0x3ff200100000000
   52076:	20 ff 03 
   52079:	0f 1f 80 00 00 00 00 	nop    DWORD PTR [rax+0x0]
   52080:	42 0f b6 04 12       	movzx  eax,BYTE PTR [rdx+r10*1]
   52085:	84 c0                	test   al,al
   52087:	74 27                	je     520b0 <stat_draw+0x90>
   52089:	8d 58 d0             	lea    ebx,[rax-0x30]
   5208c:	3c 39                	cmp    al,0x39
   5208e:	77 20                	ja     520b0 <stat_draw+0x90>
   52090:	48 0f a3 c6          	bt     rsi,rax
   52094:	73 1a                	jae    520b0 <stat_draw+0x90>
   52096:	80 fb 0a             	cmp    bl,0xa
   52099:	41 83 d3 00          	adc    r11d,0x0
   5209d:	49 83 c2 01          	add    r10,0x1
   520a1:	49 83 fa 0f          	cmp    r10,0xf
   520a5:	75 d9                	jne    52080 <stat_draw+0x60>
   520a7:	eb 88                	jmp    52031 <stat_draw+0x11>
   520a9:	0f 1f 80 00 00 00 00 	nop    DWORD PTR [rax+0x0]
   520b0:	42 80 3c 12 00       	cmp    BYTE PTR [rdx+r10*1],0x0
   520b5:	0f 85 76 ff ff ff    	jne    52031 <stat_draw+0x11>
   520bb:	45 85 db             	test   r11d,r11d
   520be:	0f 84 6d ff ff ff    	je     52031 <stat_draw+0x11>
   520c4:	66 0f ef c0          	pxor   xmm0,xmm0
   520c8:	44 89 d6             	mov    esi,r10d
   520cb:	48 8d 5c 24 20       	lea    rbx,[rsp+0x20]
   520d0:	48 c7 44 24 20 e3 80 	mov    QWORD PTR [rsp+0x20],0x8080e3
   520d7:	80 00 
   520d9:	48 c7 44 24 28 00 00 	mov    QWORD PTR [rsp+0x28],0x0
   520e0:	00 00 
   520e2:	0f 29 44 24 30       	movaps XMMWORD PTR [rsp+0x30],xmm0
   520e7:	41 83 fa 03          	cmp    r10d,0x3
   520eb:	74 25                	je     52112 <stat_draw+0xf2>
   520ed:	b8 03 00 00 00       	mov    eax,0x3
   520f2:	48 8d 5c 24 20       	lea    rbx,[rsp+0x20]
   520f7:	66 0f 1f 84 00 00 00 	nop    WORD PTR [rax+rax*1+0x0]
   520fe:	00 00 
   52100:	44 0f b6 1c 02       	movzx  r11d,BYTE PTR [rdx+rax*1]
   52105:	44 88 1c 03          	mov    BYTE PTR [rbx+rax*1],r11b
   52109:	48 83 c0 01          	add    rax,0x1
   5210d:	4c 39 d0             	cmp    rax,r10
   52110:	75 ee                	jne    52100 <stat_draw+0xe0>
   52112:	89 f0                	mov    eax,esi
   52114:	ba 20 e2 ff ff       	mov    edx,0xffffe220
   52119:	66 89 54 04 20       	mov    WORD PTR [rsp+rax*1+0x20],dx
   5211e:	8d 46 02             	lea    eax,[rsi+0x2]
   52121:	48 89 da             	mov    rdx,rbx
   52124:	c6 44 04 20 96       	mov    BYTE PTR [rsp+rax*1+0x20],0x96
   52129:	8d 46 03             	lea    eax,[rsi+0x3]
   5212c:	40 88 7c 04 20       	mov    BYTE PTR [rsp+rax*1+0x20],dil
   52131:	8d 46 04             	lea    eax,[rsi+0x4]
   52134:	c6 44 04 20 00       	mov    BYTE PTR [rsp+rax*1+0x20],0x0
   52139:	48 8b 05 90 87 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe8790]        # 3a8d0 <game_base>
   52140:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   52146:	ff d0                	call   rax
   52148:	48 83 c4 40          	add    rsp,0x40
   5214c:	5b                   	pop    rbx
   5214d:	5e                   	pop    rsi
   5214e:	5f                   	pop    rdi
   5214f:	c3                   	ret

0000000000052150 <warning_draw>:
   52150:	53                   	push   rbx
   52151:	48 89 cb             	mov    rbx,rcx
   52154:	48 83 ec 30          	sub    rsp,0x30
   52158:	0f 29 74 24 20       	movaps XMMWORD PTR [rsp+0x20],xmm6
   5215d:	48 85 d2             	test   rdx,rdx
   52160:	74 76                	je     521d8 <warning_draw+0x88>
   52162:	80 3a 28             	cmp    BYTE PTR [rdx],0x28
   52165:	48 89 d1             	mov    rcx,rdx
   52168:	48 8d 05 91 06 00 00 	lea    rax,[rip+0x691]        # 52800 <warning>
   5216f:	75 67                	jne    521d8 <warning_draw+0x88>
   52171:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
   52178:	00 00 00 00 
   5217c:	0f 1f 40 00          	nop    DWORD PTR [rax+0x0]
   52180:	48 83 c0 01          	add    rax,0x1
   52184:	48 83 c1 01          	add    rcx,0x1
   52188:	44 0f b6 11          	movzx  r10d,BYTE PTR [rcx]
   5218c:	44 3a 10             	cmp    r10b,BYTE PTR [rax]
   5218f:	75 47                	jne    521d8 <warning_draw+0x88>
   52191:	45 84 d2             	test   r10b,r10b
   52194:	75 ea                	jne    52180 <warning_draw+0x30>
   52196:	f3 0f 7e b3 78 0d 00 	movq   xmm6,QWORD PTR [rbx+0xd78]
   5219d:	00 
   5219e:	48 89 d9             	mov    rcx,rbx
   521a1:	66 0f 70 c6 e5       	pshufd xmm0,xmm6,0xe5
   521a6:	66 0f 7e c0          	movd   eax,xmm0
   521aa:	83 c0 19             	add    eax,0x19
   521ad:	89 83 7c 0d 00 00    	mov    DWORD PTR [rbx+0xd7c],eax
   521b3:	48 8b 05 16 87 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe8716]        # 3a8d0 <game_base>
   521ba:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   521c0:	ff d0                	call   rax
   521c2:	66 0f d6 b3 78 0d 00 	movq   QWORD PTR [rbx+0xd78],xmm6
   521c9:	00 
   521ca:	0f 28 74 24 20       	movaps xmm6,XMMWORD PTR [rsp+0x20]
   521cf:	48 83 c4 30          	add    rsp,0x30
   521d3:	5b                   	pop    rbx
   521d4:	c3                   	ret
   521d5:	0f 1f 00             	nop    DWORD PTR [rax]
   521d8:	48 8b 05 f1 86 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe86f1]        # 3a8d0 <game_base>
   521df:	0f 28 74 24 20       	movaps xmm6,XMMWORD PTR [rsp+0x20]
   521e4:	48 83 c4 30          	add    rsp,0x30
   521e8:	48 89 d9             	mov    rcx,rbx
   521eb:	5b                   	pop    rbx
   521ec:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   521f2:	ff e0                	jmp    rax
   521f4:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
   521fb:	00 00 00 00 
   521ff:	90                   	nop

0000000000052200 <page_label>:
   52200:	53                   	push   rbx
   52201:	48 89 cb             	mov    rbx,rcx
   52204:	48 83 ec 30          	sub    rsp,0x30
   52208:	0f 29 74 24 20       	movaps XMMWORD PTR [rsp+0x20],xmm6
   5220d:	f3 0f 7e b1 78 0d 00 	movq   xmm6,QWORD PTR [rcx+0xd78]
   52214:	00 
   52215:	66 0f 7e f0          	movd   eax,xmm6
   52219:	83 e8 1f             	sub    eax,0x1f
   5221c:	89 81 78 0d 00 00    	mov    DWORD PTR [rcx+0xd78],eax
   52222:	48 8b 05 a7 86 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe86a7]        # 3a8d0 <game_base>
   52229:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   5222f:	ff d0                	call   rax
   52231:	66 0f d6 b3 78 0d 00 	movq   QWORD PTR [rbx+0xd78],xmm6
   52238:	00 
   52239:	0f 28 74 24 20       	movaps xmm6,XMMWORD PTR [rsp+0x20]
   5223e:	48 83 c4 30          	add    rsp,0x30
   52242:	5b                   	pop    rbx
   52243:	c3                   	ret
   52244:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
   5224b:	00 00 00 00 
   5224f:	90                   	nop

0000000000052250 <page_number>:
   52250:	53                   	push   rbx
   52251:	48 89 cb             	mov    rbx,rcx
   52254:	48 83 ec 30          	sub    rsp,0x30
   52258:	0f 29 74 24 20       	movaps XMMWORD PTR [rsp+0x20],xmm6
   5225d:	f3 0f 7e b1 78 0d 00 	movq   xmm6,QWORD PTR [rcx+0xd78]
   52264:	00 
   52265:	66 0f 7e f0          	movd   eax,xmm6
   52269:	83 c0 0f             	add    eax,0xf
   5226c:	89 81 78 0d 00 00    	mov    DWORD PTR [rcx+0xd78],eax
   52272:	48 8b 05 57 86 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe8657]        # 3a8d0 <game_base>
   52279:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   5227f:	ff d0                	call   rax
   52281:	66 0f d6 b3 78 0d 00 	movq   QWORD PTR [rbx+0xd78],xmm6
   52288:	00 
   52289:	0f 28 74 24 20       	movaps xmm6,XMMWORD PTR [rsp+0x20]
   5228e:	48 83 c4 30          	add    rsp,0x30
   52292:	5b                   	pop    rbx
   52293:	c3                   	ret
   52294:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
   5229b:	00 00 00 00 
   5229f:	90                   	nop

00000000000522a0 <material_draw>:
   522a0:	55                   	push   rbp
   522a1:	4c 89 cd             	mov    rbp,r9
   522a4:	57                   	push   rdi
   522a5:	4c 89 c7             	mov    rdi,r8
   522a8:	56                   	push   rsi
   522a9:	48 89 d6             	mov    rsi,rdx
   522ac:	53                   	push   rbx
   522ad:	48 89 cb             	mov    rbx,rcx
   522b0:	48 83 ec 58          	sub    rsp,0x58
   522b4:	8b 91 78 0d 00 00    	mov    edx,DWORD PTR [rcx+0xd78]
   522ba:	0f 29 7c 24 40       	movaps XMMWORD PTR [rsp+0x40],xmm7
   522bf:	f3 0f 10 b9 9c 0d 00 	movss  xmm7,DWORD PTR [rcx+0xd9c]
   522c6:	00 
   522c7:	8d 82 44 fd ff ff    	lea    eax,[rdx-0x2bc]
   522cd:	0f 29 74 24 30       	movaps XMMWORD PTR [rsp+0x30],xmm6
   522d2:	8d 4a 24             	lea    ecx,[rdx+0x24]
   522d5:	3d 96 00 00 00       	cmp    eax,0x96
   522da:	77 05                	ja     522e1 <material_draw+0x41>
   522dc:	48 85 f6             	test   rsi,rsi
   522df:	75 57                	jne    52338 <material_draw+0x98>
   522e1:	66 0f 6e f2          	movd   xmm6,edx
   522e5:	89 8b 78 0d 00 00    	mov    DWORD PTR [rbx+0xd78],ecx
   522eb:	49 89 e9             	mov    r9,rbp
   522ee:	49 89 f8             	mov    r8,rdi
   522f1:	66 0f 6e 93 7c 0d 00 	movd   xmm2,DWORD PTR [rbx+0xd7c]
   522f8:	00 
   522f9:	48 8b 05 d0 85 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe85d0]        # 3a8d0 <game_base>
   52300:	48 89 f2             	mov    rdx,rsi
   52303:	48 89 d9             	mov    rcx,rbx
   52306:	66 0f 62 f2          	punpckldq xmm6,xmm2
   5230a:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   52310:	ff d0                	call   rax
   52312:	f3 0f 11 bb 9c 0d 00 	movss  DWORD PTR [rbx+0xd9c],xmm7
   52319:	00 
   5231a:	66 0f d6 b3 78 0d 00 	movq   QWORD PTR [rbx+0xd78],xmm6
   52321:	00 
   52322:	0f 28 74 24 30       	movaps xmm6,XMMWORD PTR [rsp+0x30]
   52327:	0f 28 7c 24 40       	movaps xmm7,XMMWORD PTR [rsp+0x40]
   5232c:	48 83 c4 58          	add    rsp,0x58
   52330:	5b                   	pop    rbx
   52331:	5e                   	pop    rsi
   52332:	5f                   	pop    rdi
   52333:	5d                   	pop    rbp
   52334:	c3                   	ret
   52335:	0f 1f 00             	nop    DWORD PTR [rax]
   52338:	0f 2f 3d ed 04 00 00 	comiss xmm7,DWORD PTR [rip+0x4ed]        # 5282c <warning+0x2c>
   5233f:	76 a0                	jbe    522e1 <material_draw+0x41>
   52341:	f3 0f 10 05 e7 04 00 	movss  xmm0,DWORD PTR [rip+0x4e7]        # 52830 <warning+0x30>
   52348:	00 
   52349:	0f 2f c7             	comiss xmm0,xmm7
   5234c:	72 93                	jb     522e1 <material_draw+0x41>
   5234e:	66 0f ef c0          	pxor   xmm0,xmm0
   52352:	f3 0f 10 35 da 04 00 	movss  xmm6,DWORD PTR [rip+0x4da]        # 52834 <warning+0x34>
   52359:	00 
   5235a:	f3 0f 2a c1          	cvtsi2ss xmm0,ecx
   5235e:	f3 0f 5c f0          	subss  xmm6,xmm0
   52362:	0f 2f 35 cf 04 00 00 	comiss xmm6,DWORD PTR [rip+0x4cf]        # 52838 <warning+0x38>
   52369:	0f 86 72 ff ff ff    	jbe    522e1 <material_draw+0x41>
   5236f:	48 8b 05 5a 85 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe855a]        # 3a8d0 <game_base>
   52376:	45 31 c0             	xor    r8d,r8d
   52379:	48 89 f2             	mov    rdx,rsi
   5237c:	48 89 d9             	mov    rcx,rbx
   5237f:	48 c7 44 24 20 00 00 	mov    QWORD PTR [rsp+0x20],0x0
   52386:	00 00 
   52388:	45 31 c9             	xor    r9d,r9d
   5238b:	48 05 80 13 47 00    	add    rax,0x471380
   52391:	ff d0                	call   rax
   52393:	8b 93 78 0d 00 00    	mov    edx,DWORD PTR [rbx+0xd78]
   52399:	44 8d 40 ff          	lea    r8d,[rax-0x1]
   5239d:	8d 4a 24             	lea    ecx,[rdx+0x24]
   523a0:	41 81 f8 da 05 00 00 	cmp    r8d,0x5da
   523a7:	0f 87 34 ff ff ff    	ja     522e1 <material_draw+0x41>
   523ad:	66 0f ef c0          	pxor   xmm0,xmm0
   523b1:	f3 0f 2a c0          	cvtsi2ss xmm0,eax
   523b5:	0f 28 c8             	movaps xmm1,xmm0
   523b8:	f3 0f 59 cf          	mulss  xmm1,xmm7
   523bc:	0f 2f ce             	comiss xmm1,xmm6
   523bf:	0f 86 1c ff ff ff    	jbe    522e1 <material_draw+0x41>
   523c5:	f3 0f 5e f0          	divss  xmm6,xmm0
   523c9:	f3 0f 11 b3 9c 0d 00 	movss  DWORD PTR [rbx+0xd9c],xmm6
   523d0:	00 
   523d1:	e9 0b ff ff ff       	jmp    522e1 <material_draw+0x41>
   523d6:	66 2e 0f 1f 84 00 00 	cs nop WORD PTR [rax+rax*1+0x0]
   523dd:	00 00 00 

00000000000523e0 <mark_draw>:
   523e0:	53                   	push   rbx
   523e1:	49 89 d2             	mov    r10,rdx
   523e4:	48 89 cb             	mov    rbx,rcx
   523e7:	48 83 ec 30          	sub    rsp,0x30
   523eb:	0f 29 74 24 20       	movaps XMMWORD PTR [rsp+0x20],xmm6
   523f0:	48 85 d2             	test   rdx,rdx
   523f3:	74 7b                	je     52470 <mark_draw+0x90>
   523f5:	0f b6 0a             	movzx  ecx,BYTE PTR [rdx]
   523f8:	48 8d 05 64 03 00 00 	lea    rax,[rip+0x364]        # 52763 <yes.1>
   523ff:	80 f9 e2             	cmp    cl,0xe2
   52402:	0f 85 87 00 00 00    	jne    5248f <mark_draw+0xaf>
   52408:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
   5240f:	00 00 00 00 
   52413:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
   5241a:	00 00 00 00 
   5241e:	66 90                	xchg   ax,ax
   52420:	48 83 c0 01          	add    rax,0x1
   52424:	48 83 c2 01          	add    rdx,0x1
   52428:	0f b6 0a             	movzx  ecx,BYTE PTR [rdx]
   5242b:	3a 08                	cmp    cl,BYTE PTR [rax]
   5242d:	75 41                	jne    52470 <mark_draw+0x90>
   5242f:	84 c9                	test   cl,cl
   52431:	75 ed                	jne    52420 <mark_draw+0x40>
   52433:	f3 0f 7e b3 78 0d 00 	movq   xmm6,QWORD PTR [rbx+0xd78]
   5243a:	00 
   5243b:	48 89 d9             	mov    rcx,rbx
   5243e:	4c 89 d2             	mov    rdx,r10
   52441:	66 0f 7e f0          	movd   eax,xmm6
   52445:	83 c0 20             	add    eax,0x20
   52448:	89 83 78 0d 00 00    	mov    DWORD PTR [rbx+0xd78],eax
   5244e:	48 8b 05 7b 84 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe847b]        # 3a8d0 <game_base>
   52455:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   5245b:	ff d0                	call   rax
   5245d:	66 0f d6 b3 78 0d 00 	movq   QWORD PTR [rbx+0xd78],xmm6
   52464:	00 
   52465:	0f 28 74 24 20       	movaps xmm6,XMMWORD PTR [rsp+0x20]
   5246a:	48 83 c4 30          	add    rsp,0x30
   5246e:	5b                   	pop    rbx
   5246f:	c3                   	ret
   52470:	48 8b 05 59 84 fe ff 	mov    rax,QWORD PTR [rip+0xfffffffffffe8459]        # 3a8d0 <game_base>
   52477:	0f 28 74 24 20       	movaps xmm6,XMMWORD PTR [rsp+0x20]
   5247c:	48 83 c4 30          	add    rsp,0x30
   52480:	48 89 d9             	mov    rcx,rbx
   52483:	4c 89 d2             	mov    rdx,r10
   52486:	5b                   	pop    rbx
   52487:	48 05 f0 1f 47 00    	add    rax,0x471ff0
   5248d:	ff e0                	jmp    rax
   5248f:	80 f9 c3             	cmp    cl,0xc3
   52492:	75 dc                	jne    52470 <mark_draw+0x90>
   52494:	48 8d 05 c5 02 00 00 	lea    rax,[rip+0x2c5]        # 52760 <no.0>
   5249b:	0f 1f 44 00 00       	nop    DWORD PTR [rax+rax*1+0x0]
   524a0:	48 83 c0 01          	add    rax,0x1
   524a4:	48 83 c2 01          	add    rdx,0x1
   524a8:	0f b6 0a             	movzx  ecx,BYTE PTR [rdx]
   524ab:	3a 08                	cmp    cl,BYTE PTR [rax]
   524ad:	75 c1                	jne    52470 <mark_draw+0x90>
   524af:	84 c9                	test   cl,cl
   524b1:	75 ed                	jne    524a0 <mark_draw+0xc0>
   524b3:	e9 7b ff ff ff       	jmp    52433 <mark_draw+0x53>
   524b8:	0f 1f 84 00 00 00 00 	nop    DWORD PTR [rax+rax*1+0x0]
   524bf:	00 

00000000000524c0 <geometry_init>:
   524c0:	41 56                	push   r14
   524c2:	41 55                	push   r13
   524c4:	41 54                	push   r12
   524c6:	55                   	push   rbp
   524c7:	57                   	push   rdi
   524c8:	48 8d 3d f1 02 00 00 	lea    rdi,[rip+0x2f1]        # 527c0 <sites>
   524cf:	56                   	push   rsi
   524d0:	48 8d 35 a9 02 00 00 	lea    rsi,[rip+0x2a9]        # 52780 <original>
   524d7:	49 89 fa             	mov    r10,rdi
   524da:	53                   	push   rbx
   524db:	4c 8d 5e 32          	lea    r11,[rsi+0x32]
   524df:	48 89 cb             	mov    rbx,rcx
   524e2:	49 89 f1             	mov    r9,rsi
   524e5:	48 83 ec 30          	sub    rsp,0x30
   524e9:	41 8b 02             	mov    eax,DWORD PTR [r10]
   524ec:	4c 89 ca             	mov    rdx,r9
   524ef:	44 8d 40 05          	lea    r8d,[rax+0x5]
   524f3:	89 c1                	mov    ecx,eax
   524f5:	0f b6 2a             	movzx  ebp,BYTE PTR [rdx]
   524f8:	40 38 2c 0b          	cmp    BYTE PTR [rbx+rcx*1],bpl
   524fc:	0f 85 ee 00 00 00    	jne    525f0 <geometry_init+0x130>
   52502:	83 c0 01             	add    eax,0x1
   52505:	48 83 c2 01          	add    rdx,0x1
   52509:	44 39 c0             	cmp    eax,r8d
   5250c:	75 e5                	jne    524f3 <geometry_init+0x33>
   5250e:	49 83 c1 05          	add    r9,0x5
   52512:	49 83 c2 04          	add    r10,0x4
   52516:	4d 39 d9             	cmp    r9,r11
   52519:	75 ce                	jne    524e9 <geometry_init+0x29>
   5251b:	80 bb f0 1f 47 00 4c 	cmp    BYTE PTR [rbx+0x471ff0],0x4c
   52522:	0f 85 e8 00 00 00    	jne    52610 <geometry_init+0x150>
   52528:	80 bb f1 1f 47 00 8b 	cmp    BYTE PTR [rbx+0x471ff1],0x8b
   5252f:	0f 85 db 00 00 00    	jne    52610 <geometry_init+0x150>
   52535:	80 bb 80 13 47 00 48 	cmp    BYTE PTR [rbx+0x471380],0x48
   5253c:	0f 85 ce 00 00 00    	jne    52610 <geometry_init+0x150>
   52542:	80 bb 81 13 47 00 83 	cmp    BYTE PTR [rbx+0x471381],0x83
   52549:	0f 85 c1 00 00 00    	jne    52610 <geometry_init+0x150>
   5254f:	48 89 1d 7a 83 fe ff 	mov    QWORD PTR [rip+0xfffffffffffe837a],rbx        # 3a8d0 <game_base>
   52556:	44 8b 35 cb 7a fb ff 	mov    r14d,DWORD PTR [rip+0xfffffffffffb7acb]        # a028 <hook_count>
   5255d:	31 ed                	xor    ebp,ebp
   5255f:	b8 0c 7b 7b 00       	mov    eax,0x7b7b0c
   52564:	4c 8d 25 b5 fa ff ff 	lea    r12,[rip+0xfffffffffffffab5]        # 52020 <stat_draw>
   5256b:	4c 8d 2d 6e fe ff ff 	lea    r13,[rip+0xfffffffffffffe6e]        # 523e0 <mark_draw>
   52572:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
   52579:	00 00 00 00 
   5257d:	0f 1f 00             	nop    DWORD PTR [rax]
   52580:	48 83 fd 02          	cmp    rbp,0x2
   52584:	0f 86 94 00 00 00    	jbe    5261e <geometry_init+0x15e>
   5258a:	48 83 fd 04          	cmp    rbp,0x4
   5258e:	0f 86 b9 00 00 00    	jbe    5264d <geometry_init+0x18d>
   52594:	48 83 fd 06          	cmp    rbp,0x6
   52598:	0f 86 b4 00 00 00    	jbe    52652 <geometry_init+0x192>
   5259e:	48 83 fd 07          	cmp    rbp,0x7
   525a2:	0f 84 c9 00 00 00    	je     52671 <geometry_init+0x1b1>
   525a8:	48 83 fd 08          	cmp    rbp,0x8
   525ac:	0f 84 c8 00 00 00    	je     5267a <geometry_init+0x1ba>
   525b2:	48 8d 0c 03          	lea    rcx,[rbx+rax*1]
   525b6:	45 31 c9             	xor    r9d,r9d
   525b9:	48 8d 05 90 fc ff ff 	lea    rax,[rip+0xfffffffffffffc90]        # 52250 <page_number>
   525c0:	45 31 c0             	xor    r8d,r8d
   525c3:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   525c8:	48 8d 15 de 01 00 00 	lea    rdx,[rip+0x1de]        # 527ad <original+0x2d>
   525cf:	e8 8c f8 fa ff       	call   1e60 <yui_hook_call>
   525d4:	85 c0                	test   eax,eax
   525d6:	0f 84 7f 00 00 00    	je     5265b <geometry_init+0x19b>
   525dc:	48 8d 0d 3d 01 00 00 	lea    rcx,[rip+0x13d]        # 52720 <geometry_init+0x260>
   525e3:	e8 18 f2 fa ff       	call   1800 <yui_log>
   525e8:	b8 01 00 00 00       	mov    eax,0x1
   525ed:	eb 0f                	jmp    525fe <geometry_init+0x13e>
   525ef:	90                   	nop
   525f0:	48 8d 0d 91 00 00 00 	lea    rcx,[rip+0x91]        # 52688 <geometry_init+0x1c8>
   525f7:	e8 04 f2 fa ff       	call   1800 <yui_log>
   525fc:	31 c0                	xor    eax,eax
   525fe:	48 83 c4 30          	add    rsp,0x30
   52602:	5b                   	pop    rbx
   52603:	5e                   	pop    rsi
   52604:	5f                   	pop    rdi
   52605:	5d                   	pop    rbp
   52606:	41 5c                	pop    r12
   52608:	41 5d                	pop    r13
   5260a:	41 5e                	pop    r14
   5260c:	c3                   	ret
   5260d:	0f 1f 00             	nop    DWORD PTR [rax]
   52610:	48 8d 0d a9 00 00 00 	lea    rcx,[rip+0xa9]        # 526c0 <geometry_init+0x200>
   52617:	e8 e4 f1 fa ff       	call   1800 <yui_log>
   5261c:	eb de                	jmp    525fc <geometry_init+0x13c>
   5261e:	4d 89 e0             	mov    r8,r12
   52621:	4c 89 44 24 20       	mov    QWORD PTR [rsp+0x20],r8
   52626:	48 8d 54 ad 00       	lea    rdx,[rbp+rbp*4+0x0]
   5262b:	45 31 c9             	xor    r9d,r9d
   5262e:	45 31 c0             	xor    r8d,r8d
   52631:	48 01 f2             	add    rdx,rsi
   52634:	48 8d 0c 03          	lea    rcx,[rbx+rax*1]
   52638:	e8 23 f8 fa ff       	call   1e60 <yui_hook_call>
   5263d:	85 c0                	test   eax,eax
   5263f:	74 1a                	je     5265b <geometry_init+0x19b>
   52641:	48 83 c5 01          	add    rbp,0x1
   52645:	8b 04 af             	mov    eax,DWORD PTR [rdi+rbp*4]
   52648:	e9 33 ff ff ff       	jmp    52580 <geometry_init+0xc0>
   5264d:	4d 89 e8             	mov    r8,r13
   52650:	eb cf                	jmp    52621 <geometry_init+0x161>
   52652:	4c 8d 05 47 fc ff ff 	lea    r8,[rip+0xfffffffffffffc47]        # 522a0 <material_draw>
   52659:	eb c6                	jmp    52621 <geometry_init+0x161>
   5265b:	44 89 f1             	mov    ecx,r14d
   5265e:	e8 2d f9 fa ff       	call   1f90 <rollback_to>
   52663:	48 8d 0d 86 00 00 00 	lea    rcx,[rip+0x86]        # 526f0 <geometry_init+0x230>
   5266a:	e8 91 f1 fa ff       	call   1800 <yui_log>
   5266f:	eb 8b                	jmp    525fc <geometry_init+0x13c>
   52671:	4c 8d 05 d8 fa ff ff 	lea    r8,[rip+0xfffffffffffffad8]        # 52150 <warning_draw>
   52678:	eb a7                	jmp    52621 <geometry_init+0x161>
   5267a:	4c 8d 05 7f fb ff ff 	lea    r8,[rip+0xfffffffffffffb7f]        # 52200 <page_label>
   52681:	eb 9e                	jmp    52621 <geometry_init+0x161>
   52683:	0f 1f 44 00 00       	nop    DWORD PTR [rax+rax*1+0x0]
   52688:	4b 61                	rex.WXB (bad)
   5268a:	6d                   	ins    DWORD PTR es:[rdi],dx
   5268b:	69 79 61 6d 61 3a 20 	imul   edi,DWORD PTR [rcx+0x61],0x203a616d
   52692:	63 61 6c             	movsxd esp,DWORD PTR [rcx+0x6c]
   52695:	6c                   	ins    BYTE PTR es:[rdi],dx
   52696:	20 73 69             	and    BYTE PTR [rbx+0x69],dh
   52699:	74 65                	je     52700 <geometry_init+0x240>
   5269b:	20 6d 69             	and    BYTE PTR [rbp+0x69],ch
   5269e:	73 6d                	jae    5270d <geometry_init+0x24d>
   526a0:	61                   	(bad)
   526a1:	74 63                	je     52706 <geometry_init+0x246>
   526a3:	68 3b 20 67 65       	push   0x6567203b
   526a8:	6f                   	outs   dx,DWORD PTR ds:[rsi]
   526a9:	6d                   	ins    DWORD PTR es:[rdi],dx
   526aa:	65 74 72             	gs je  5271f <geometry_init+0x25f>
   526ad:	79 20                	jns    526cf <geometry_init+0x20f>
   526af:	75 6e                	jne    5271f <geometry_init+0x25f>
   526b1:	63 68 61             	movsxd ebp,DWORD PTR [rax+0x61]
   526b4:	6e                   	outs   dx,BYTE PTR ds:[rsi]
   526b5:	67 65 64 00 00       	gs add BYTE PTR fs:[eax],al
   526ba:	00 00                	add    BYTE PTR [rax],al
   526bc:	00 00                	add    BYTE PTR [rax],al
   526be:	00 00                	add    BYTE PTR [rax],al
   526c0:	4b 61                	rex.WXB (bad)
   526c2:	6d                   	ins    DWORD PTR es:[rdi],dx
   526c3:	69 79 61 6d 61 3a 20 	imul   edi,DWORD PTR [rcx+0x61],0x203a616d
   526ca:	72 65                	jb     52731 <geometry_init+0x271>
   526cc:	6e                   	outs   dx,BYTE PTR ds:[rsi]
   526cd:	64 65 72 65          	fs gs jb 52736 <geometry_init+0x276>
   526d1:	72 20                	jb     526f3 <geometry_init+0x233>
   526d3:	6d                   	ins    DWORD PTR es:[rdi],dx
   526d4:	69 73 6d 61 74 63 68 	imul   esi,DWORD PTR [rbx+0x6d],0x68637461
   526db:	3b 20                	cmp    esp,DWORD PTR [rax]
   526dd:	67 65 6f             	outs   dx,DWORD PTR gs:[esi]
   526e0:	6d                   	ins    DWORD PTR es:[rdi],dx
   526e1:	65 74 72             	gs je  52756 <geometry_init+0x296>
   526e4:	79 20                	jns    52706 <geometry_init+0x246>
   526e6:	75 6e                	jne    52756 <geometry_init+0x296>
   526e8:	63 68 61             	movsxd ebp,DWORD PTR [rax+0x61]
   526eb:	6e                   	outs   dx,BYTE PTR ds:[rsi]
   526ec:	67 65 64 00 4b 61    	gs add BYTE PTR fs:[ebx+0x61],cl
   526f2:	6d                   	ins    DWORD PTR es:[rdi],dx
   526f3:	69 79 61 6d 61 3a 20 	imul   edi,DWORD PTR [rcx+0x61],0x203a616d
   526fa:	68 6f 6f 6b 20       	push   0x206b6f6f
   526ff:	62 6c 6f 63 6b       	(bad)
   52704:	65 64 3b 20          	gs cmp esp,DWORD PTR fs:[rax]
   52708:	72 65                	jb     5276f <yes.1+0xc>
   5270a:	73 74                	jae    52780 <original>
   5270c:	6f                   	outs   dx,DWORD PTR ds:[rsi]
   5270d:	72 65                	jb     52774 <yes.1+0x11>
   5270f:	64 20 61 6c          	and    BYTE PTR fs:[rcx+0x6c],ah
   52713:	6c                   	ins    BYTE PTR es:[rdi],dx
   52714:	20 6e 65             	and    BYTE PTR [rsi+0x65],ch
   52717:	77 20                	ja     52739 <geometry_init+0x279>
   52719:	73 69                	jae    52784 <original+0x4>
   5271b:	74 65                	je     52782 <original+0x2>
   5271d:	73 00                	jae    5271f <geometry_init+0x25f>
   5271f:	00 4b 61             	add    BYTE PTR [rbx+0x61],cl
   52722:	6d                   	ins    DWORD PTR es:[rdi],dx
   52723:	69 79 61 6d 61 3a 20 	imul   edi,DWORD PTR [rcx+0x61],0x203a616d
   5272a:	31 30                	xor    DWORD PTR [rax],esi
   5272c:	20 67 65             	and    BYTE PTR [rdi+0x65],ah
   5272f:	6f                   	outs   dx,DWORD PTR ds:[rsi]
   52730:	6d                   	ins    DWORD PTR es:[rdi],dx
   52731:	65 74 72             	gs je  527a6 <original+0x26>
   52734:	79 20                	jns    52756 <geometry_init+0x296>
   52736:	73 69                	jae    527a1 <original+0x21>
   52738:	74 65                	je     5279f <original+0x1f>
   5273a:	73 20                	jae    5275c <geometry_init+0x29c>
   5273c:	69 6e 73 74 61 6c 6c 	imul   ebp,DWORD PTR [rsi+0x73],0x6c6c6174
   52743:	65 64 3b 20          	gs cmp esp,DWORD PTR fs:[rax]
   52747:	67 61                	addr32 (bad)
   52749:	6d                   	ins    DWORD PTR es:[rdi],dx
   5274a:	65 20 73 63          	and    BYTE PTR gs:[rbx+0x63],dh
   5274e:	72 65                	jb     527b5 <original+0x35>
   52750:	65 6e                	outs   dx,BYTE PTR gs:[rsi]
   52752:	20 4e 4f             	and    BYTE PTR [rsi+0x4f],cl
   52755:	54                   	push   rsp
   52756:	20 54 45 53          	and    BYTE PTR [rbp+rax*2+0x53],dl
   5275a:	54                   	push   rsp
   5275b:	45                   	rex.RB
   5275c:	44 00 66 90          	add    BYTE PTR [rsi-0x70],r12b

0000000000052760 <no.0>:
   52760:	c3 97 00                                            ...

0000000000052763 <yes.1>:
   52763:	e2 97 8b 00 00 00 00 00 00 00 00 00 00 00 00 00     ................
	...

0000000000052780 <original>:
   52780:	e8 df a4 cb ff e8 d7 a3 cb ff e8 79 a2 cb ff e8     ...........y....
   52790:	26 a1 cb ff e8 e4 9f cb ff e8 e2 96 cb ff e8 04     &...............
   527a0:	96 cb ff e8 1b dd c9 ff e8 11 a6 cb ff e8 ce a5     ................
   527b0:	cb ff 00 00 00 00 00 00 00 00 00 00 00 00 00 00     ................

00000000000527c0 <sites>:
   527c0:	0c 7b 7b 00 14 7c 7b 00 72 7d 7b 00 c5 7e 7b 00     .{{..|{.r}{..~{.
   527d0:	07 80 7b 00 09 89 7b 00 e7 89 7b 00 d0 42 7d 00     ..{...{...{..B}.
   527e0:	da 79 7b 00 1d 7a 7b 00 00 00 00 00 00 00 00 00     .y{..z{.........
	...

0000000000052800 <warning>:
   52800:	28 c3 89 c3 8d 20 c2 a1 c3 ad c3 ae c3 92 c3 ae     (.... ..........
   52810:	c3 8d c3 92 20 c3 b9 c3 ae c3 92 c3 8d c2 a2 c3     .... ...........
   52820:	86 c3 ae c3 b1 c3 be c3 ad 29 00 90 cd cc cc 3e     .........).....>
   52830:	00 00 00 40 00 40 92 44 00 00 48 43                 ...@.@.D..HC
