#include "baremetal.h"

static uint8_t buf_a[16] __attribute__((aligned(16)));
static uint8_t buf_b[16] __attribute__((aligned(16)));
static uint8_t buf_out[16] __attribute__((aligned(16)));

static void run_vadd16(const uint8_t *a, const uint8_t *b, uint8_t *out) {
    __asm__ volatile(
        "li t0, 16\n"
        "vsetvli t1, t0, e8, m1, ta, ma\n"
        "vle8.v v1, (%0)\n"
        "vle8.v v2, (%1)\n"
        "vadd.vv v3, v1, v2\n"
        "vse8.v v3, (%2)\n"
        :
        : "r"(a), "r"(b), "r"(out)
        : "t0", "t1", "memory");
}

static void puthex2(uint8_t v) {
    const char *d = "0123456789abcdef";
    putc_u(d[(v >> 4) & 0xF]);
    putc_u(d[v & 0xF]);
}

static int verify16(const uint8_t *got, const uint8_t *want) {
    int f = 0;
    for (int i = 0; i < 16; i++) if (got[i] != want[i]) f++;
    return f;
}

void kmain(void) {
    int fails = 0;
    uint8_t exp[16];

    /* 1.1 Environment deployment verification output (per Stage 1.1 format) */
    puts_u("hello xiangshan, I am niKeZhiWoLengNuan, 192.168.157.50\n");

    /* 1.3 Basic vadd.vv test (v1 = v2 = 0x01 x 16 -> v3 = 0x02 x 16) */
    for (int i = 0; i < 16; i++) { buf_a[i] = 0x01; buf_b[i] = 0x01; exp[i] = 0x02; buf_out[i] = 0; }
    run_vadd16(buf_a, buf_b, buf_out);
    fails += verify16(buf_out, exp);
    puts_u("vadd.vv v3: ");
    for (int i = 0; i < 8; i++) { puthex2(buf_out[i]); putc_u(' '); }
    puts_u(fails == 0 ? "PASS\n" : "FAIL\n");

    /* Cross-byte lane isolation A/B/C/D */
    for (int i = 0; i < 16; i++) { buf_a[i] = 0; buf_b[i] = 0; exp[i] = 0; }
    buf_a[0] = 0xff; buf_b[0] = 0x01;
    run_vadd16(buf_a, buf_b, buf_out);
    fails += verify16(buf_out, exp);

    buf_a[0] = 0x11; buf_a[1] = 0xff; buf_a[2] = 0x22;
    buf_b[0] = 0x11; buf_b[1] = 0x01; buf_b[2] = 0x22;
    exp[0] = 0x22; exp[1] = 0x00; exp[2] = 0x44;
    run_vadd16(buf_a, buf_b, buf_out);
    fails += verify16(buf_out, exp);
    uint8_t b0 = buf_out[0], b1 = buf_out[1], b2 = buf_out[2];

    for (int i = 0; i < 16; i++) { buf_a[i] = 0xff; buf_b[i] = 0x01; exp[i] = 0x00; }
    run_vadd16(buf_a, buf_b, buf_out);
    fails += verify16(buf_out, exp);

    for (int i = 0; i < 16; i++) { buf_a[i] = 0x01; buf_b[i] = 0x01; exp[i] = 0x02; }
    run_vadd16(buf_a, buf_b, buf_out);
    fails += verify16(buf_out, exp);

    puts_u("LANE_B="); puthex2(b0); puthex2(b1); puthex2(b2);
    puts_u(" FAILS="); putdec((uint64_t)fails); puts_u("\n");
}
