# The classifier shared by the Windows and the Linux program: 28 x 28 picture at CANVAS -> digit (ASCII) at [ebp+DIGIT].
# Method: Miles Cranmer's 154-byte NumPy classifier, with the Fourier transform written as cosine sums and the digit's centre of mass moved to the middle.
.ifndef NF
.set NF, 54                             # number of features = number of weight bytes
.endif
.set VARS, 0x402080                     # ebp
.set CANVAS, 0x403000                   # 32 x 32 dwords, 28 x 28 used
.set SC, -128                           # double score[21]; [ebp+SC+8*(10-digit)] for the ten digits
.set MSG, 48                            # message +4, wParam +8, lParam +12
.set DIGIT, 80
.set N, 84                              # phase, in 1/6048 of a turn
.set SIG, 88
.set A252, 92
.set FU, 96
.set FV, 100
.set CV, 104                            # centre of mass, in 1/8 pixel, minus where MNIST has it
.set CU, 108
.ifndef MID
.set MID, 112
.endif

.macro classify                         # keeps ebp and esi's users safe only inside pushad/popad
  lea edi, [ebp + SC]
  xor eax, eax
  push 42
  pop ecx
  rep stosd
  mov esi, offset CANVAS
  xor edi, edi
mass:
  call uv
  imul eax, [esi]
  add ecx, eax
  imul edx, [esi]
  add edi, edx
  add ebx, [esi]
  add esi, 4
  test si, 0xFFF
  jnz mass
  or ebx, 1                             # an empty picture must not divide by zero
  xchg eax, ecx
  cdq
  idiv ebx
  sub eax, MID
  mov [ebp + CV], eax
  xchg eax, edi
  cdq
  idiv ebx
  sub eax, MID
  mov [ebp + CU], eax
  xor ebx, ebx
feature:                                # ebx = 0..NF-1 = ((fu*3 + fv)*2 + b)*3 + a
  mov eax, ebx
  aam 3
  movzx ecx, al
  imul ecx, ecx, 2016
  mov [ebp + A252], ecx
  mov al, ah
  shr al, 1
  sbb ecx, ecx
  or ecx, 1
  mov [ebp + SIG], ecx                  # +1 for b = 0, -1 for b = 1
  aam 3
  mov [ebp + FV], al
  mov [ebp + FU], ah
  fldz
  mov esi, offset CANVAS
pixel:
  mov ecx, [esi]
  jecxz next
  call uv                               # phase = 27 fv (8v - cv) + 14 fu (8u - cu)
  sub eax, [ebp + CV]
  imul eax, [ebp + FV]
  imul eax, eax, 27
  sub edx, [ebp + CU]
  imul edx, [ebp + FU]
  imul edx, edx, 14
  add eax, edx
  mov [ebp + N], eax
  xor edi, edi                          # i = 0: 4 (gx - gy) if b = 0
  neg dword ptr [ebp + SIG]
  call H
  neg dword ptr [ebp + SIG]
  imul ecx, eax, -2
  mov eax, [ebp + SIG]
  inc eax
  imul ecx, eax
  call term
  mov edi, 128                          # i = 1: H one row down - one row up
  call diff
  push 4                                # i = 2: H one pixel right - left
  pop edi
  call diff
next:
  add esi, 4
  test si, 0xFFF
  jnz pixel
  movzx esi, byte ptr [ebx + weights]
  push 20
  pop ecx
  push 1
  pop eax
  cdq
digit:                                  # weight = c ** (21 - ecx), wrapped to 64 bits
  imul edx, esi
  xchg edi, edx
  mul esi
  add edx, edi
  push edx
  push eax
  fild qword ptr [esp]
  fmul st, st(1)
  fadd qword ptr [ebp + ecx*8 + SC]
  fstp qword ptr [ebp + ecx*8 + SC]
  pop eax
  pop edx
  loop digit
  fstp st(0)
  inc ebx
  cmp bl, NF
  jb feature
  mov cl, 10                            # the lowest score wins
  fld qword ptr [ebp + SC + 80]
best:
  fld qword ptr [ebp + ecx*8 + SC]
  fcomi st, st(1)
  ja worse
  fst st(1)
  mov al, 58
  sub al, cl
  mov [ebp + DIGIT], al
worse:
  fstp st(0)
  loop best
  fstp st(0)
.endm

.macro subroutines
diff:                                   # ecx = H(edi) - H(-edi)
  call H
  push eax
  neg edi
  call H
  pop ecx
  sub ecx, eax
term:                                   # st0 += cos(2 pi N / 6048) * ecx * pixel; N += 2016 a
  fild dword ptr [ebp + N]
  fmul dword ptr [turn]
  fcos
  push ecx
  fimul dword ptr [esp]
  pop ecx
  fimul dword ptr [esi]
  faddp
  mov eax, [ebp + A252]
  add [ebp + N], eax
quit:
  ret

uv:                                     # eax = 8 v, edx = 8 u of the pixel at esi
  mov eax, esi
  lea edx, [eax + eax]
  movzx edx, dl
  shr eax, 4
  and eax, 0xF8
  ret

H:                                      # eax = 2 (gy + sig * gx) at pixel esi + edi
  mov eax, [esi + edi + 4]
  sub eax, [esi + edi - 4]
  imul eax, [ebp + SIG]
  add eax, [esi + edi + 128]
  sub eax, [esi + edi - 128]
  ret
.endm

.if NF == 83
.include "weights83.s"
.else
.include "weights54.s"
.endif
