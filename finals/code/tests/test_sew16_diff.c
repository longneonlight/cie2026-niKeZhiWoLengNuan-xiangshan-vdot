#include "baremetal.h"
#include "vdot_intrinsics.h"

static int16_t a16[8] __attribute__((aligned(16)));
static int16_t b16[8] __attribute__((aligned(16)));
static uint8_t init_vd[16] __attribute__((aligned(16)));
static uint8_t out[16] __attribute__((aligned(16)));

static int fails = 0, total = 0;

static uint32_t load_u32_le(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static void store_u32_le(uint8_t *p, uint32_t v) {
    p[0] = v & 0xff; p[1] = (v >> 8) & 0xff; p[2] = (v >> 16) & 0xff; p[3] = (v >> 24) & 0xff;
}
static int hi_zero(void) {
    for (int i = 4; i < 16; i++) if (out[i] != 0) return 0;
    return 1;
}
static void check_eq(const char *tag, uint32_t got, uint32_t want) {
    total++;
    if (got != want || !hi_zero()) {
        fails++;
        puts_u("FAIL "); puts_u(tag); puts_u(" got="); puthex8(got); puts_u(" want="); puthex8(want); puts_u("\n");
    }
}

static void run_e16_cfg(int acc_mode, int vl_calc, int tu_mu, uint32_t old_lo) {
    for (int i = 0; i < 16; i++) init_vd[i] = 0x55;
    store_u32_le(init_vd, old_lo);
    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vle8.v v3, (%2)\n"
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vle16.v v1, (%0)\n"
        "vle16.v v2, (%1)\n"
        :: "r"(a16), "r"(b16), "r"(init_vd) : "memory");
    if (tu_mu) asm volatile("vsetvli zero, %0, e16, m1, tu, mu\n" :: "r"(vl_calc) : "memory");
    else       asm volatile("vsetvli zero, %0, e16, m1, ta, ma\n" :: "r"(vl_calc) : "memory");
    if (!acc_mode) VDOT16_VV(3, 2, 1);
    else           VDOT16_ACC_VV(3, 2, 1);
    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vse8.v v3, (%0)\n"
        :: "r"(out) : "memory");
}

void kmain(void) {
    puts_u("=== Scheme A SEW=16 Polymorphic vdot16 / vdot16.acc Difftest (v5) ===\n");
    for (int i = 0; i < 8; i++) { a16[i] = (int16_t)(i + 1); b16[i] = (int16_t)(i + 1); }
    run_e16_cfg(0, 8, 0, 0xDEADBEEF); check_eq("e16 vl=8",      load_u32_le(out), 204u);
    run_e16_cfg(0, 4, 0, 0xDEADBEEF); check_eq("e16 vl=4",      load_u32_le(out), 204u);
    run_e16_cfg(0, 0, 0, 0xDEADBEEF); check_eq("e16 vl=0",      load_u32_le(out), 204u);
    run_e16_cfg(0, 8, 1, 0xDEADBEEF); check_eq("e16 tu/mu",     load_u32_le(out), 204u);
    run_e16_cfg(1, 8, 0, 1000u);      check_eq("e16.acc 1000",  load_u32_le(out), 1204u);
    run_e16_cfg(1, 0, 1, 0xFFFFFFFF); check_eq("e16.acc tu/vl0",load_u32_le(out), 203u);

    /* Extreme wrap-around: both (-32768 * -32768) and (-32768 * 32767) */
    for (int i = 0; i < 8; i++) { a16[i] = -32768; b16[i] = -32768; }
    uint32_t ext1 = 0;
    for (int i = 0; i < 8; i++) ext1 += (uint32_t)((int32_t)a16[i] * (int32_t)b16[i]);
    run_e16_cfg(0, 8, 0, 0); check_eq("e16 -32768*-32768", load_u32_le(out), ext1);

    for (int i = 0; i < 8; i++) { a16[i] = -32768; b16[i] = 32767; }
    uint32_t ext2 = 0;
    for (int i = 0; i < 8; i++) ext2 += (uint32_t)((int32_t)a16[i] * (int32_t)b16[i]);
    run_e16_cfg(0, 8, 0, 0); check_eq("e16 -32768*32767",  load_u32_le(out), ext2);

    /* Register aliasing (vd==vs1) + 8x back-to-back RAW chain */
    for (int i = 0; i < 8; i++) { a16[i] = (int16_t)(i + 1); b16[i] = 10; } /* sum = 360 */
    asm volatile("vsetivli zero, 8, e16, m1, ta, ma\n vle16.v v1, (%0)\n vle16.v v2, (%1)\n" :: "r"(a16), "r"(b16) : "memory");
    VDOT16_VV(1, 2, 1);
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vse8.v v1, (%0)\n" :: "r"(out) : "memory");
    check_eq("e16 alias vd==vs1", load_u32_le(out), 360u);

    asm volatile("vsetivli zero, 8, e16, m1, ta, ma\n vle16.v v1, (%0)\n vle16.v v2, (%1)\n vmv.v.i v5, 0\n" :: "r"(a16), "r"(b16) : "memory");
    for (int k = 0; k < 8; k++) VDOT16_ACC_VV(5, 2, 1);
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vse8.v v5, (%0)\n" :: "r"(out) : "memory");
    check_eq("e16 8x RAW acc", load_u32_le(out), 8u * 360u);

    /* 50 random int16 vectors x 2 ops = 100 checks */
    uint32_t rng = 0x2026E16u;
    uint32_t cksum = 0;
    for (int t = 0; t < 50; t++) {
        uint32_t s = 0;
        for (int i = 0; i < 8; i++) {
            uint32_t r = xorshift32(&rng);
            a16[i] = (int16_t)(r & 0xffff);
            b16[i] = (int16_t)((r >> 16) & 0xffff);
            s += (uint32_t)((int32_t)a16[i] * (int32_t)b16[i]);
        }
        uint32_t oldv = xorshift32(&rng);
        int vl = (int)(xorshift32(&rng) % 9);
        run_e16_cfg(0, vl, 0, oldv); check_eq("rnd e16 vdot16",     load_u32_le(out), s);
        run_e16_cfg(1, vl, 0, oldv); check_eq("rnd e16 vdot16.acc", load_u32_le(out), oldv + s);
        cksum ^= s ^ oldv;
    }

    puts_u("SEW16_CHECKS="); putdec((uint64_t)total);
    puts_u(" FAILS="); putdec((uint64_t)fails);
    puts_u(" CKSUM="); puthex8(cksum);
    puts_u(fails == 0 ? "\nRESULT: PASS\n" : "\nRESULT: FAIL\n");
}
