#ifndef BAREMETAL_H
#define BAREMETAL_H
#include <stdint.h>

#define UART_TX (*(volatile unsigned char *)0x40600004UL)

__asm__(
    ".section .text.init\n"
    ".globl _start\n"
    "_start:\n"
    "  li sp, 0x80200000\n"
    "  li t0, 0x600\n"
    "  csrs mstatus, t0\n"
    "  call kmain\n"
    "  mv a0, zero\n"
    "  .word 0x0000006b\n"
    "1:\n"
    "  wfi\n"
    "  j 1b\n");

static inline void putc_u(char c) { UART_TX = (unsigned char)c; }
static inline void puts_u(const char *s) { while (*s) putc_u(*s++); }

static inline void puthex8(uint32_t v) {
    const char *d = "0123456789abcdef";
    for (int i = 28; i >= 0; i -= 4) putc_u(d[(v >> i) & 0xF]);
}

static inline void putdec(uint64_t v) {
    char buf[24];
    int n = 0;
    if (v == 0) { putc_u('0'); return; }
    while (v) { buf[n++] = (char)('0' + (v % 10)); v /= 10; }
    while (n--) putc_u(buf[n]);
}

static inline uint32_t xorshift32(uint32_t *s) {
    uint32_t x = *s;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *s = x;
    return x;
}
#endif
