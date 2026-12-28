/* Runs the unmodified bytes of out/tiny.exe (or tiny1k.exe) under Linux: the file sits at 0x401000 as Windows would map it, and the six imported
   functions are stand-ins. "GetMessageA" puts the next MNIST image (stdin, 784 bytes) on the canvas, "TextOutA" records the answer. */
#define API __attribute__((stdcall, used))
#define CANVAS ((int *)0x403000)
__asm__(".section .image,\"awx\",@progbits\n.incbin \"" EXE "\"\n.org 0x4000\n.text\n");
static int sys(int n, int a, int b, int c) { int r; __asm__ volatile("int $0x80" : "=a"(r) : "a"(n), "b"(a), "c"(b), "d"(c) : "memory"); return r; }
static unsigned char im[784]; static char out[70000]; static int n;
API int Create(int a, int b, int c, int d, int e, int f, int g, int h, int i, int j, int k, int l) { return 1; }
API int DC(int a) { return 1; }
API int Text(int dc, int x, int y, char *s, int len) { out[n++] = *s; return 1; }
API int Blt(int a, int b, int c, int d, int e, int f, int g, int h, int i, int j, int k) { return 1; }
API int Dib(int a, int b, int c, int d, int e, int f, int g, int h, int i, int j, int k, int l, int m) { return 1; }
API int Msg(int *m, int w, int lo, int hi) {
  int got = 0, r;
  while (got < 784 && (r = sys(3, 0, (int)im + got, 784 - got)) > 0) got += r;
  if (got < 784) { sys(4, 1, (int)out + 1, n - 1); sys(1, 0, 0, 0); }
  for (int v = 0; v < 28; v++) for (int u = 0; u < 28; u++) CANVAS[v * 32 + u] = im[v * 28 + u];
  m[1] = 0x200; m[2] = 0; return 1;
}
void _start(void) {
  int *iat = (int *)IAT;
  iat[0] = (int)Create; iat[1] = (int)Msg; iat[2] = (int)DC; iat[4] = (int)Text; iat[5] = (int)Blt; iat[6] = (int)Dib;
  ((void (*)(void))START)(); sys(1, 1, 0, 0);
}
