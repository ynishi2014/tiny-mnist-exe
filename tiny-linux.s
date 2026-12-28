# tiny-linux: the same classifier in a Linux terminal. Draw with the mouse, the digit appears on the right. No libraries, only system calls.
.intel_syntax noprefix
.code32
.set BASE, 0x401000
.include "classifier.s"
.set VIEW, CANVAS + (4 * 32 + 4) * 4    # the middle 20 x 20 of the picture is shown, two characters per pixel
.set TIOS, 0x402100                     # struct termios, local flags at +12
.set OUT, 0x404000
.set BUF, 112
file:
  .ascii "\177ELF\1\1\1"
  .zero 1
turn: .float 0.00103889968              # 2 pi / 6048, in the unused part of e_ident
  .zero 4
  .word 2, 3
  .long 1, start, ph - file, 0, 0
  .word 52, 32
ph:                                     # the program header starts inside the last 8 bytes of the ELF header
  .long 1, 0, file, 0, file_end - file, 0x6000, 7, 0x1000

start:
  mov ebp, offset VARS
  mov ecx, 0x5401                       # TCGETS
  call ioctl
  call mode
main:
  xor ebx, ebx
  classify
  xor ebx, ebx                          # an empty picture shows no digit
  mov edi, offset CANVAS
  mov ecx, 1024
  xor eax, eax
  repe scasd
  je empty
  mov bl, [ebp + DIGIT]
  mov bx, [ebx*2 + font - 96]
empty:
  mov edi, offset OUT
  push edi
  mov eax, 0x0D485B1B                   # cursor to the top left
  stosd
  xor edx, edx
row:
  xor ecx, ecx
cell:
  cmp cl, 20
  jae right
  mov esi, edx                          # left: the picture
  shl esi, 5
  add esi, ecx
  cmp byte ptr [esi*4 + VIEW], 255      # carry set if the pixel is off
  cmc
  jmp emit
right:                                  # right: the answer, 3 x 5 bits, each 4 x 4 pixels
  jne no_gap
  mov al, 32
  stosb
no_gap:
  mov eax, edx
  shr eax, 2
  lea esi, [eax + eax*2]
  lea eax, [ecx - 20]
  shr eax, 2
  add esi, eax
  bt ebx, esi
emit:                                   # carry: full block, no carry: light shade; twice
  sbb eax, eax
  and eax, 0x190000
  xor eax, 0x9196E2
  stosd
  dec edi
  stosd
  dec edi
  inc ecx
  cmp cl, 32
  jb cell
  mov al, 10
  stosb
  inc edx
  cmp dl, 20
  jb row
  mov esi, offset help
  push help_end - help
  pop ecx
  rep movsb
  pop ecx
  mov edx, edi
  sub edx, ecx
  call write
  push 3                                # read one mouse report: ESC [ M button x y
  pop eax
  xor ebx, ebx
  lea ecx, [ebp + BUF]
  push 6
  pop edx
  int 0x80
  cmp al, 6                             # anything shorter is a key: leave
  jne bye
  mov al, [ecx + 3]
  cmp al, 0x60                          # wheel
  jae main
  and al, 3
  jz paint
  cmp al, 2
  jne main
  mov edi, offset CANVAS                # right button: clear
  xor eax, eax
  mov ecx, 1024
  rep stosd
to_main:
  jmp main
paint:
  movzx eax, byte ptr [ecx + 4]
  sub eax, 33
  shr eax, 1
  movzx edx, byte ptr [ecx + 5]
  sub edx, 33
  cmp eax, 20
  jae to_main
  cmp edx, 20
  jae to_main
  shl edx, 5
  add eax, edx
  lea edi, [eax*4 + VIEW]
  or eax, -1                            # the same 2 x 2 pen as the Windows program
  stosd
  stosd
  add edi, 120
  stosd
  stosd
  jmp main

bye:
  call mode
  xor ebx, ebx
  xor eax, eax
  inc eax
  int 0x80

mode:                                   # called twice: set up the terminal, put it back
  xor byte ptr [TIOS + 12], 0x0B        # ISIG, ICANON, ECHO
  mov ecx, 0x5402                       # TCSETS
  call ioctl
  mov ecx, offset codes
  push codes_end - codes
  pop edx
  call write
  xor byte ptr [codes1], 4              # h <-> l
  xor byte ptr [codes2], 4
  ret
write:
  push 4
  pop eax
  push 1
  pop ebx
  int 0x80
  ret
ioctl:
  push 54
  pop eax
  xor ebx, ebx
  mov edx, offset TIOS
  int 0x80
  ret

  subroutines
codes: .ascii "\33[?1002;1049"           # mouse reports, second screen, cursor
codes1: .ascii "h\33[?25"
codes2: .ascii "l"
codes_end:
help: .ascii "left: draw  right: clear  any key: quit"
help_end:
font: .word 0x7B6F, 0x749A, 0x73E7, 0x79E7, 0x49ED, 0x79CF, 0x7BCF, 0x4927, 0x7BEF, 0x79EF
weights:
  weight_bytes
file_end:
