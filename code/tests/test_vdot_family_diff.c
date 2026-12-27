#include "baremetal.h"
#include "vdot_intrinsics.h"

static int8_t a[16] __attribute__((aligned(16)));
static int8_t b[16] __attribute__((aligned(16)));
static uint8_t init_vd[16] __attribute__((aligned(16)));
static uint8_t out[16] __attribute__((aligned(16)));
static int16_t a16[8] __attribute__((aligned(16)));
static int16_t b16[8] __attribute__((aligned(16)));
static int16_t c16[8] __attribute__((aligned(16)));
static int16_t out16[8] __attribute__((aligned(16)));

static int fails = 0;
static int total = 0;

static void check_eq(const char *tag, uint32_t got, uint32_t want, int hi_ok) {
    total++;
    if (got != want || !hi_ok) {
        fails++;
        puts_u("FAIL "); puts_u(tag);
        puts_u(" got="); puthex8(got);
        puts_u(" want="); puthex8(want);
        puts_u(hi_ok ? " hi=OK\n" : " hi=BAD\n");
    }
}

static int hi_zero(int from_byte) {
    for (int i = from_byte; i < 16; i++) if (out[i] != 0) return 0;
    return 1;
}

static uint32_t load_u32_le(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_u32_le(uint8_t *p, uint32_t v) {
    p[0] = v & 0xff; p[1] = (v >> 8) & 0xff; p[2] = (v >> 16) & 0xff; p[3] = (v >> 24) & 0xff;
}

static void run_op(int op, int vl_calc, int tu_mu, uint32_t old_lo) {
    for (int i = 0; i < 16; i++) init_vd[i] = 0xAA; /* dirty high bytes! */
    store_u32_le(init_vd, old_lo);
    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vle8.v v1, (%0)\n"
        "vle8.v v2, (%1)\n"
        "vle8.v v3, (%2)\n"
        :: "r"(a), "r"(b), "r"(init_vd) : "memory");
    if (tu_mu) {
        asm volatile("vsetvli zero, %0, e8, m1, tu, mu\n" :: "r"(vl_calc) : "memory");
    } else {
        asm volatile("vsetvli zero, %0, e8, m1, ta, ma\n" :: "r"(vl_calc) : "memory");
    }
    if (op == 0)      VDOT_VV(3, 2, 1);
    else if (op == 1) VDOT_ACC_VV(3, 2, 1);
    else if (op == 2) VDOT16_VV(3, 2, 1);
    else if (op == 3) VDOT16_ACC_VV(3, 2, 1);
    else              VDOT2_VV(3, 2, 1);
    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vse8.v v3, (%0)\n"
        :: "r"(out) : "memory");
}

void kmain(void) {
    puts_u("=== CIE2026 Finals vdot-family + VIMacU regression (difftest) ===\n");

    /* 1. Directed tests for all 5 ops + tu/mu + dirty old vd + vl=0/4/8/16 */
    for (int i = 0; i < 16; i++) { a[i] = (int8_t)(i + 1); b[i] = (int8_t)(i + 1); }
    int32_t sum8 = 204, sum16 = 1496, sum_hi8 = 1292;

    run_op(0, 16, 0, 0xDEADBEEF); check_eq("vdot.vv vl=16", load_u32_le(out), (uint32_t)sum8, hi_zero(4));
    run_op(0,  4, 0, 0xDEADBEEF); check_eq("vdot.vv vl=4",  load_u32_le(out), (uint32_t)sum8, hi_zero(4));
    run_op(0,  0, 0, 0xDEADBEEF); check_eq("vdot.vv vl=0",  load_u32_le(out), (uint32_t)sum8, hi_zero(4));
    run_op(0,  8, 1, 0xDEADBEEF); check_eq("vdot.vv tu/mu", load_u32_le(out), (uint32_t)sum8, hi_zero(4));

    run_op(1, 16, 0, 0x00000000); check_eq("vdot.acc 0",    load_u32_le(out), (uint32_t)sum8, hi_zero(4));
    run_op(1, 16, 0, 0x00000064); check_eq("vdot.acc 100",  load_u32_le(out), (uint32_t)(sum8 + 100), hi_zero(4));
    run_op(1, 16, 0, 0xFFFFFFFF); check_eq("vdot.acc -1",   load_u32_le(out), (uint32_t)(sum8 - 1), hi_zero(4));
    run_op(1, 16, 0, 0x7FFFFFFF); check_eq("vdot.acc wrap", load_u32_le(out), 0x7FFFFFFFu + (uint32_t)sum8, hi_zero(4));

    run_op(2, 16, 0, 0xDEADBEEF); check_eq("vdot16.vv",     load_u32_le(out), (uint32_t)sum16, hi_zero(4));
    run_op(2,  0, 1, 0xDEADBEEF); check_eq("vdot16 tu/mu",  load_u32_le(out), (uint32_t)sum16, hi_zero(4));

    run_op(3, 16, 0, 0x00000000); check_eq("vdot16.acc 0",  load_u32_le(out), (uint32_t)sum16, hi_zero(4));
    run_op(3, 16, 0, 0x7FFFFFFF); check_eq("vdot16.acc wr", load_u32_le(out), 0x7FFFFFFFu + (uint32_t)sum16, hi_zero(4));
    run_op(3, 16, 1, 0xFFFFFFFF); check_eq("vdot16.acc tu", load_u32_le(out), (uint32_t)(sum16 - 1), hi_zero(4));

    run_op(4, 16, 0, 0xDEADBEEF);
    check_eq("vdot2.vv lo", load_u32_le(out), (uint32_t)sum8, hi_zero(8));
    check_eq("vdot2.vv hi", load_u32_le(out + 4), (uint32_t)sum_hi8, hi_zero(8));

    /* 2. Extreme bounds (-128*-128, 127*-128, 127*127) */
    for (int i = 0; i < 16; i++) { a[i] = -128; b[i] = -128; }
    run_op(0, 16, 0, 0); check_eq("vdot -128*-128",   load_u32_le(out), 131072u, hi_zero(4));
    run_op(2, 16, 0, 0); check_eq("vdot16 -128*-128", load_u32_le(out), 262144u, hi_zero(4));
    for (int i = 0; i < 16; i++) { a[i] = 127; b[i] = -128; }
    run_op(0, 16, 0, 0); check_eq("vdot 127*-128",    load_u32_le(out), (uint32_t)(-130048), hi_zero(4));
    run_op(2, 16, 0, 0); check_eq("vdot16 127*-128",  load_u32_le(out), (uint32_t)(-260096), hi_zero(4));

    /* 2b. Adversarial CSA carry-save sign-ext corner case (high_prods = [-16256, 0, +16384*6] = +82048 = 0x00014080) */
    for (int i = 0; i < 8; i++) { a[i] = 0; b[i] = 0; }
    a[8] = -128; b[8] = 127; a[9] = 0; b[9] = 0;
    for (int i = 10; i < 16; i++) { a[i] = -128; b[i] = -128; }
    run_op(2, 16, 0, 0);          check_eq("vdot16 CSA corner",     load_u32_le(out), 0x00014080u, hi_zero(4));
    run_op(3, 16, 0, 0x00001000); check_eq("vdot16.acc CSA corner", load_u32_le(out), 0x00015080u, hi_zero(4));

    /* 2c. finals_v8 (introduced in v7) Baugh-Wooley 2^18 borrow boundary (0x0003FFFF vs 0x00040000) + vdot2 high-lane extremes */
    run_op(3, 16, 0, 0x0003FFFFu); check_eq("v7 bias borrow 3ffff", load_u32_le(out), 0x0003FFFFu + 0x00014080u, hi_zero(4));
    run_op(3, 16, 0, 0x00040000u); check_eq("v7 bias noborr 40000", load_u32_le(out), 0x00040000u + 0x00014080u, hi_zero(4));
    for (int i = 0; i < 16; i++) { a[i] = -128; b[i] = -128; }
    run_op(4, 16, 0, 0); check_eq("vdot2 hi max +131072", load_u32_le(out + 4), 131072u, hi_zero(8));
    for (int i = 0; i < 16; i++) { a[i] = 127; b[i] = -128; }
    run_op(4, 16, 0, 0); check_eq("vdot2 hi min -130048", load_u32_le(out + 4), (uint32_t)(-130048), hi_zero(8));

    /* 3. Register aliasing (vd==vs1, vd==vs1==vs2) + back-to-back RAW chain */
    for (int i = 0; i < 16; i++) { a[i] = (int8_t)(i + 1); b[i] = 2; }
    /* sum8 = 2*(1..8)=72, sum16 = 2*(1..16)=272 */
    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vle8.v v1, (%0)\n"
        "vle8.v v2, (%1)\n"
        :: "r"(a), "r"(b) : "memory");
    VDOT_VV(1, 2, 1); /* vd==vs1 */
    asm volatile("vse8.v v1, (%0)\n" :: "r"(out) : "memory");
    check_eq("alias vd==vs1", load_u32_le(out), 72u, hi_zero(4));

    /* 3-read-port aliasing: VDOT16_ACC_VV(1, 1, 1) -> oldVd=0x04030201 + sum(1^2..16^2)=1496 */
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vle8.v v1, (%0)\n" :: "r"(a) : "memory");
    VDOT16_ACC_VV(1, 1, 1);
    asm volatile("vse8.v v1, (%0)\n" :: "r"(out) : "memory");
    check_eq("alias vd==vs1==vs2", load_u32_le(out), 0x04030201u + 1496u, hi_zero(4));

    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vle8.v v1, (%0)\n"
        "vle8.v v2, (%1)\n"
        "vmv.v.i v5, 0\n"
        :: "r"(a), "r"(b) : "memory");
    /* 8 back-to-back RAW vdot16.acc into v5 */
    for (int k = 0; k < 8; k++) VDOT16_ACC_VV(5, 2, 1);
    asm volatile("vse8.v v5, (%0)\n" :: "r"(out) : "memory");
    check_eq("RAW 8x vdot16.acc", load_u32_le(out), 8u * 272u, hi_zero(4));

    /* 4. 50 random vectors x 5 instructions = 250 random executions */
    uint32_t rng = 0x20261220u;
    uint32_t cksum = 0;
    for (int t = 0; t < 50; t++) {
        int32_t ref8 = 0, refhi = 0;
        for (int i = 0; i < 16; i++) {
            uint32_t r = xorshift32(&rng);
            a[i] = (int8_t)(r & 0xff);
            b[i] = (int8_t)((r >> 8) & 0xff);
            if (i < 8) ref8 += (int32_t)a[i] * (int32_t)b[i];
            else       refhi += (int32_t)a[i] * (int32_t)b[i];
        }
        int32_t ref16 = ref8 + refhi;
        uint32_t oldv = xorshift32(&rng);
        int vl = (int)(xorshift32(&rng) % 17);

        run_op(0, vl, 0, oldv); check_eq("rnd vdot",      load_u32_le(out), (uint32_t)ref8, hi_zero(4));
        run_op(1, vl, 0, oldv); check_eq("rnd vdot.acc",  load_u32_le(out), oldv + (uint32_t)ref8, hi_zero(4));
        run_op(2, vl, 0, oldv); check_eq("rnd vdot16",    load_u32_le(out), (uint32_t)ref16, hi_zero(4));
        run_op(3, vl, 0, oldv); check_eq("rnd vdot16acc", load_u32_le(out), oldv + (uint32_t)ref16, hi_zero(4));
        run_op(4, vl, 0, oldv);
        check_eq("rnd vdot2 lo", load_u32_le(out), (uint32_t)ref8, hi_zero(8));
        check_eq("rnd vdot2 hi", load_u32_le(out + 4), (uint32_t)refhi, hi_zero(8));
        cksum ^= (uint32_t)ref16 ^ oldv;
    }

    /* 5. Existing VIMacU regression interleaved with vdot (vmul, vsmul, vmacc, vnmsac, vwmul, vwmacc) */
    for (int i = 0; i < 8; i++) {
        a16[i] = (int16_t)(1000 * (i - 3));
        b16[i] = (int16_t)(300 * (i + 1) - 1000);
        c16[i] = (int16_t)(50 * i - 100);
    }
    asm volatile(
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vle16.v v10, (%0)\n"
        "vle16.v v11, (%1)\n"
        "vle16.v v12, (%2)\n"
        "vmul.vv v13, v10, v11\n"
        "vse16.v v13, (%3)\n"
        :: "r"(a16), "r"(b16), "r"(c16), "r"(out16) : "memory");
    for (int i = 0; i < 8; i++) check_eq("reg vmul.vv", (uint16_t)out16[i], (uint16_t)(a16[i] * b16[i]), 1);

    /* Interleave vdot16.acc then vmacc.vv then vdot.vv then vnmsac.vv */
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n" ::: "memory");
    VDOT16_ACC_VV(5, 2, 1);
    asm volatile(
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vle16.v v12, (%2)\n"
        "vmacc.vv v12, v10, v11\n"
        "vse16.v v12, (%3)\n"
        :: "r"(a16), "r"(b16), "r"(c16), "r"(out16) : "memory");
    for (int i = 0; i < 8; i++) check_eq("reg vmacc.vv", (uint16_t)out16[i], (uint16_t)(c16[i] + a16[i] * b16[i]), 1);

    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n" ::: "memory");
    VDOT_VV(6, 2, 1);
    asm volatile(
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vle16.v v12, (%2)\n"
        "vnmsac.vv v12, v10, v11\n"
        "vse16.v v12, (%3)\n"
        :: "r"(a16), "r"(b16), "r"(c16), "r"(out16) : "memory");
    for (int i = 0; i < 8; i++) check_eq("reg vnmsac.vv", (uint16_t)out16[i], (uint16_t)(c16[i] - a16[i] * b16[i]), 1);

    /* vwmul.vv & vwmacc.vv at e8 */
    for (int i = 0; i < 8; i++) { a[i] = (int8_t)(i * 15 - 60); b[i] = (int8_t)(40 - i * 11); c16[i] = (int16_t)(i * 10); }
    asm volatile(
        "vsetivli zero, 8, e8, m1, ta, ma\n"
        "vle8.v v1, (%0)\n"
        "vle8.v v2, (%1)\n"
        "vwmul.vv v14, v1, v2\n"
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vse16.v v14, (%2)\n"
        :: "r"(a), "r"(b), "r"(out16) : "memory");
    for (int i = 0; i < 8; i++) check_eq("reg vwmul.vv", (uint16_t)out16[i], (uint16_t)((int16_t)a[i] * (int16_t)b[i]), 1);

    asm volatile(
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vle16.v v14, (%2)\n"
        "vsetivli zero, 8, e8, m1, ta, ma\n"
        "vwmacc.vv v14, v1, v2\n"
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vse16.v v14, (%3)\n"
        :: "r"(a), "r"(b), "r"(c16), "r"(out16) : "memory");
    for (int i = 0; i < 8; i++) check_eq("reg vwmacc.vv", (uint16_t)out16[i], (uint16_t)(c16[i] + (int16_t)a[i] * (int16_t)b[i]), 1);

    /* vsmul.vv saturating regression (verifies vxsat gating path is unpolluted by vdot) */
    for (int i = 0; i < 8; i++) { a16[i] = (int16_t)-32768; b16[i] = (int16_t)-32768; }
    uint32_t vxsat_vdot = 0, vxsat_vsmul = 0;
    asm volatile(
        "csrwi vxsat, 0\n"
        "vsetivli zero, 16, e8, m1, ta, ma\n" ::: "memory");
    VDOT16_ACC_VV(5, 2, 1);
    asm volatile(
        "csrr %0, vxsat\n"
        "vsetivli zero, 8, e16, m1, ta, ma\n"
        "vle16.v v10, (%2)\n"
        "vle16.v v11, (%3)\n"
        "vsmul.vv v12, v10, v11\n"
        "csrr %1, vxsat\n"
        "vse16.v v12, (%4)\n"
        : "=r"(vxsat_vdot), "=r"(vxsat_vsmul) : "r"(a16), "r"(b16), "r"(out16) : "memory");
    check_eq("vdot vxsat==0", vxsat_vdot, 0u, 1);
    check_eq("vsmul sat+vxsat", ((uint32_t)(uint16_t)out16[0] << 1) | (vxsat_vsmul & 1u), ((uint32_t)0x7FFFu << 1) | 1u, 1);

    puts_u("TOTAL_CHECKS="); putdec((uint64_t)total);
    puts_u(" FAILS="); putdec((uint64_t)fails);
    puts_u(" CKSUM="); puthex8(cksum);
    puts_u(fails == 0 ? "\nRESULT: PASS\n" : "\nRESULT: FAIL\n");
}
