# tiny.exe: draw a digit with the mouse, read the answer. Header, imports, code and the classifier's 54 weights in one file.
# The method (second differences, a few Fourier terms, weights from overflowing powers) is Miles Cranmer's 154-byte NumPy classifier.
# The file is mapped once more at 0x401000 as a single read/write/execute section, so an address is 0x401000 + file offset.
.intel_syntax noprefix
.code32
.set BASE, 0x401000
.include "classifier.s"
.set CELLS, 20                          # the middle 20 x 20 of the 28 x 28 picture is shown: MNIST digits fill exactly that box
.set PX, CELLS * 32                     # 32 screen pixels per cell
.set VIEW, CANVAS + (4 * 32 + 4) * 4
.set SRCCOPY, 0x00CC0020
file:
  .ascii "MZ"
n3: .asciz "\0\0GetDC"                   # unused DOS fields
  .zero 2
pe:                                     # PE header inside the MZ header: e_lfanew (offset 0x3C) falls on BaseOfData
  .ascii "PE\0\0"
  .word 0x14C, 1
user32: .asciz "user32"                 # time stamp and symbol table
  .zero 1
turn: .float 0.00103889968               # 2 pi / 6048
  .word opt_end - opt, 0x103
opt:
  .word 0x10B
n4: .asciz "\0\0TextOutA"                # linker version and code sizes
  .zero 3
  .long start - file + 0x1000, 0
  .long 12                              # BaseOfData = e_lfanew
  .long 0x400000, 0x1000, 0x200
  .word 0, 0, 0, 0, 4, 0
  .long 0, 0x5000, 0xBC, 0
  .word 2, 0
  .long 0x100000, 0x1000, 0x100000, 0x1000, 0, 2
  .long 0, 0
  .long imports - file + 0x1000, 40
opt_end:
gdi32: .asciz "gdi32"                   # section name
  .zero 2
  .long 0x4000, 0x1000, file_end - file - 1, 1
  .long 0, 0, 0
  .long 0xE0000020

start:
  mov ebp, offset VARS
  xor ebx, ebx
  mov esi, PX
  push ebx; push ebx; push ebx; push ebx
  push esi
  push PX * 3 / 2
  push 99
  push 99
  push 0x90000100                       # WS_POPUP | WS_VISIBLE | SS_NOTIFY
  push ebx
  push 0xC019                           # the "static" class
  push ebx
  call [CreateWindowExA]
  push eax
  call [GetDC]
  xchg edi, eax                         # edi = window DC

main:
  pushad
# ---- classifier -------------------------------------------------------------------------------------------------------
  classify
  popad
# ---- picture ----------------------------------------------------------------------------------------------------------
  push 1                                # a small digit in the corner, blown up into the right-hand panel
  lea eax, [ebp + DIGIT]
  push eax
  push ebx
  push ebx
  push edi
  call [TextOutA]
  push SRCCOPY
  push 16
  push 8
  push ebx
  push ebx
  push edi
  push esi
  push PX / 2
  push ebx
  push esi
  push edi
  call [StretchBlt]
  push SRCCOPY
  push ebx
  push offset bmi
  push VIEW
  push CELLS
  push CELLS
  push ebx
  push ebx
  push esi
  push esi
  push ebx
  push ebx
  push edi
  call [StretchDIBits]
  push 0x20E                            # wait for a key or mouse message (paint messages are filtered out)
  push 0x7F
  push ebx
  lea eax, [ebp + MSG]
  push eax
  call [GetMessageA]
  cmp byte ptr [ebp + MSG + 8], 27      # Esc ends the program
  je quit
  push edi
  cmp byte ptr [ebp + MSG + 5], 2       # 0x2xx = mouse; system timers also arrive here
  jne done
  mov al, [ebp + MSG + 8]
  shr al, 1
  jc paint
  shr al, 1
  jnc done
  mov edi, offset CANVAS
  xor eax, eax                          # right button: clear
  mov ecx, 1024
  rep stosd
  jmp done
paint:
  mov eax, [ebp + MSG + 12]
  cmp ax, si
  jae done
  mov edx, 0x03E003E0
  pext eax, eax, edx                    # x / 32 + 32 * (y / 32)
  lea edi, [eax*4 + VIEW]
  or eax, -1
  stosd
  stosd
  add edi, 120
  stosd
  stosd
done:
  pop edi
  jmp main

  subroutines
weights:
  weight_bytes
.set n1, . - 2
  .asciz "CreateWindowExA"
.set n2, . - 2
  .asciz "GetMessageA"
.set n5, . - 2
  .asciz "StretchBlt"
.set n6, . - 2
  .asciz "StretchDIBits"
iat:
CreateWindowExA: .long n1 - file + 0x1000
GetMessageA: .long n2 - file + 0x1000
GetDC: .long n3 - file + 0x1000
  .long 0
TextOutA: .long n4 - file + 0x1000
StretchBlt: .long n5 - file + 0x1000
StretchDIBits: .long n6 - file + 0x1000
  .long 0
imports:
  .long 0, 0, 0, user32 - file + 0x1000, iat - file + 0x1000
  .long 0, 0, 0, gdi32 - file + 0x1000, TextOutA - file + 0x1000
  .long 0, 0, 0, 0                      # ends the import list
bmi:                                    # 32 x -20 pixels, 32 bits each; the rest of the structure is zero memory after the file
  .long 40, 32, -CELLS
  .word 1, 32
file_end:
