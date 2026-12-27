#include "baremetal.h"
#include "vdot_intrinsics.h"

static volatile uint64_t trap_cnt = 0;
static volatile uint64_t last_mcause = 0;

__attribute__((interrupt, aligned(4)))
void trap_handler(void) {
    uint64_t epc, cause;
    asm volatile("csrr %0, mepc; csrr %1, mcause" : "=r"(epc), "=r"(cause));
    trap_cnt++;
    last_mcause = cause;
    asm volatile("csrw mepc, %0" :: "r"(epc + 4));
}

static int fails = 0, total = 0;
static void expect_trap(const char *name, uint64_t before) {
    total++;
    if (trap_cnt != before + 1 || last_mcause != 2) {
        fails++;
        puts_u("FAIL "); puts_u(name); puts_u(" cause="); putdec(last_mcause); puts_u("\n");
    }
}

void kmain(void) {
    puts_u("=== VDOT Illegal-Config Trap Self-Test (finals_v8, 16 cases) ===\n");
    asm volatile("csrw mtvec, %0" :: "r"(trap_handler));

    /* vm=0 for vdot.vv (0xF820A1D7) and vdot16.acc (0x5820A1D7) */
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma");
    uint64_t b = trap_cnt; asm volatile(".word 0xF820A1D7"); expect_trap("vdot vm=0", b);
    b = trap_cnt;          asm volatile(".word 0x5820A1D7"); expect_trap("vdot16.acc vm=0", b);

    /* vdot/vdot.acc/vdot2 require e8; vdot16* allow e8/e16 (e32/e64 illegal) */
    asm volatile("vsetivli zero, 8, e16, m1, ta, ma");
    b = trap_cnt; VDOT_VV(3,2,1);       expect_trap("vdot e16", b);
    b = trap_cnt; VDOT_ACC_VV(3,2,1);   expect_trap("vdot.acc e16", b);
    /* Scheme A: vdot16/vdot16.acc accept e16 and trap on e32/e64 */
    b = trap_cnt; VDOT2_VV(3,2,1);      expect_trap("vdot2 e16", b);

    asm volatile("vsetivli zero, 4, e32, m1, ta, ma");
    b = trap_cnt; VDOT_VV(3,2,1);       expect_trap("vdot e32", b);
    b = trap_cnt; VDOT16_VV(3,2,1);     expect_trap("vdot16 e32", b);
    b = trap_cnt; VDOT16_ACC_VV(3,2,1); expect_trap("vdot16.acc e32", b);
    asm volatile("vsetivli zero, 2, e64, m1, ta, ma");
    b = trap_cnt; VDOT16_ACC_VV(3,2,1); expect_trap("vdot16.acc e64", b);

    /* vlmul != m1 (m2, m4, mf2) */
    asm volatile("vsetivli zero, 16, e8, m2, ta, ma");
    b = trap_cnt; VDOT_VV(4,2,0);       expect_trap("vdot m2", b);
    b = trap_cnt; VDOT16_ACC_VV(4,2,0); expect_trap("vdot16.acc m2", b);
    asm volatile("vsetivli zero, 16, e8, m4, ta, ma");
    b = trap_cnt; VDOT_VV(4,0,0);       expect_trap("vdot m4", b);
    asm volatile("vsetivli zero, 8, e8, mf2, ta, ma");
    b = trap_cnt; VDOT_VV(3,2,1);       expect_trap("vdot mf2", b);

    /* vstart != 0 */
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma");
    b = trap_cnt; asm volatile("csrw vstart, 1"); VDOT_VV(3,2,1);       expect_trap("vdot vstart=1", b);
    b = trap_cnt; asm volatile("csrw vstart, 4"); VDOT16_ACC_VV(3,2,1); expect_trap("vdot16.acc vstart=4", b);
    b = trap_cnt; asm volatile("csrw vstart, 16"); VDOT2_VV(3,2,1);     expect_trap("vdot2 vstart=16", b);
    asm volatile("csrw vstart, 0");

    puts_u("TRAP_CHECKS="); putdec((uint64_t)total);
    puts_u(" FAILS="); putdec((uint64_t)fails);
    puts_u(fails == 0 ? "\nRESULT: PASS\n" : "\nRESULT: FAIL\n");
}
