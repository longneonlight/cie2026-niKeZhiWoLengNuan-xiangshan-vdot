/* wave_min.c -- 最小单块程序: setup -> fence -> N 轮 -> fence -> 打印 delta
 *
 *   -DUSE_VDOT : 内核改成 vdot.vv v3,v2,v1 (1 条/轮), 其余完全相同
 *   (默认)     : baseline 4 条/轮
 *   -DNBLK=n   : 轮数(默认 800)
 *
 * 用途: 一个程序里只有一块, 总代码 < 13 KB, 不会把 L1I 挤爆;
 *       用来排除"多块程序导致的取指miss"这个混杂因素。
 */
#define UART_TX (*(volatile unsigned char *)0x40600004UL)
__asm__(".section .text\n.globl _start\n_start:\n li sp, 0x80100000\n call kmain\n1:\n wfi\n j 1b\n");

#ifndef NBLK
#define NBLK 800
#endif
#define STR2(x) #x
#define STR(x) STR2(x)

static signed char a[16], b[16];
static void putc_u(char c) { UART_TX = (unsigned char)c; }
static void putdec(unsigned long v) {
  char b[24]; int n = 0;
  if (!v) { putc_u('0'); return; }
  while (v) { b[n++] = (char)('0' + v % 10); v /= 10; }
  while (n) putc_u(b[--n]);
}
static inline unsigned long rd_mcycle(void) {
  unsigned long x; __asm__ volatile("csrr %0, mcycle" : "=r"(x)); return x;
}

#ifdef USE_VDOT
#  define KERNEL ".word 0xFA20A1D7\n\t"
#  define KPREC "li t0, 8\n\t vsetvli t1, t0, e8, m1, ta, ma\n\t"
#else
#  define KERNEL "vsetvli t1, t0, e8, m1, ta, ma\n\t"   \
                 "vwmul.vv v6, v1, v2\n\t"              \
                 "vsetvli t1, t0, e16, m1, ta, ma\n\t"  \
                 "vwredsum.vs v3, v6, v0\n\t"
#  define KPREC  "li t0, 8\n\t"
#endif
#define BODY ".rept " STR(NBLK) "\n\t" KERNEL ".endr\n\t"

void kmain(void) {
  for (int i = 0; i < 16; i++) { a[i] = (signed char)(i + 1); b[i] = (signed char)(i + 1); }
  __asm__ volatile(
      "li t5, 0x600\n\t csrs mstatus, t5\n\t"
      "li t0, 16\n\t vsetvli t1, t0, e8, m1, ta, ma\n\t"
      "vle8.v v1, (%0)\n\t vle8.v v2, (%1)\n\t"
      "vmv.v.x v0, zero\n\t vmv.v.x v3, zero\n\t vmv.v.x v6, zero\n\t"
      : : "r"(a), "r"(b) : "t0", "t1", "memory");

  unsigned long m0, m1;
  __asm__ volatile(
      "csrr %0, mcycle\n\t"
      "fence rw, rw\n\t"
      KPREC
      BODY
      "fence rw, rw\n\t"
      "csrr %1, mcycle\n\t"
      : "=r"(m0), "=r"(m1) : : "t0", "t1", "memory");

  putc_u('D'); putc_u('=');
  putdec(m1 - m0);
  putc_u('\n');
  for (;;) { }
}
