#!/bin/bash
# GNU binutils only. tiny.s -> out/tiny.exe (54 weights) and out/tiny1k.exe (83 weights); tiny-linux.s -> out/tiny-linux (83 weights).
# Both file headers are written by hand in the sources, no Windows tool is involved.
set -e; cd "$(dirname "$0")"; mkdir -p out
make() {                                # source, output, number of weights
  as --32 --defsym NF=$3 -o out/$2.o $1
  ld -m elf_i386 -Ttext 0x401000 -e start -o out/$2.elf out/$2.o 2>/dev/null
  objcopy -O binary -j .text out/$2.elf out/$2; chmod +x out/$2
}
make tiny.s tiny.exe 54; make tiny.s tiny1k.exe 83; make tiny-linux.s tiny-linux 83
stat -c '%s bytes  %n' out/tiny.exe out/tiny1k.exe out/tiny-linux tiny.html tiny.pl
