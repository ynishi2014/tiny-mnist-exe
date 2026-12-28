/* Runs the unmodified tiny-linux and answers its system calls itself: every "mouse report" it reads comes with the next MNIST image
   (stdin, 784 bytes each) put on its canvas, and the digit it found for the last one goes to stdout. x86-64 Linux. */
#define _GNU_SOURCE
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ptrace.h>
#include <sys/uio.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <unistd.h>
#ifndef PTRACE_SYSEMU
#define PTRACE_SYSEMU 31
#endif
static pid_t p;
static void put(long to, void *from, long n) { struct iovec a = {from, n}, b = {(void *)to, n}; if (process_vm_writev(p, &a, 1, &b, 1, 0) != n) { perror("write"); kill(p, 9); exit(2); } }
int main(int c, char **v) {
  if (!(p = fork())) { ptrace(PTRACE_TRACEME, 0, 0, 0); execl(v[1], v[1], (char *)0); _exit(127); }
  int st, reads = 0; unsigned char im[784]; int canvas[1024] = {0};
  waitpid(p, &st, 0);
  for (;;) {
    ptrace(PTRACE_SYSEMU, p, 0, 0); waitpid(p, &st, 0);
    if (!WIFSTOPPED(st) || WSTOPSIG(st) != SIGTRAP) { fprintf(stderr, "stopped by status %x\n", st); return 1; }
    struct user_regs_struct r; ptrace(PTRACE_GETREGS, p, 0, &r);
    long n = r.orig_rax; r.rax = n == 4 ? r.rdx : 0;
    if (n == 3) {
      if (reads++) { long d = ptrace(PTRACE_PEEKDATA, p, (void *)0x4020D0, 0); putchar(d & 255); }
      if (fread(im, 1, 784, stdin) != 784) { kill(p, 9); return 0; }
      for (int y = 0; y < 28; y++) for (int x = 0; x < 28; x++) canvas[y * 32 + x] = im[y * 28 + x];
      put(0x403000, canvas, 4096); put(r.rcx, "\33[M#!!", 6); r.rax = 6;
    } else if (n != 4 && n != 54) { fprintf(stderr, "unexpected system call %ld\n", n); kill(p, 9); return 1; }
    ptrace(PTRACE_SETREGS, p, 0, &r);
  }
}
