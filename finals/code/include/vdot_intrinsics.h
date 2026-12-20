#ifndef VDOT_INTRINSICS_H
#define VDOT_INTRINSICS_H

#include <stdint.h>

/* 2026 CIE RISC-V Custom vdot Instruction Family (OP-V=0x57, funct3=010 OPMVV, vm=1) */
#define VDOT_ENC(f6, vd, vs2, vs1) \
    (((uint32_t)(f6) << 26) | (1u << 25) | ((uint32_t)(vs2) << 20) | \
     ((uint32_t)(vs1) << 15) | (2u << 12) | ((uint32_t)(vd) << 7) | 0x57u)

#define VDOT_VV(vd, vs2, vs1)       asm volatile(".word %0" :: "i"(VDOT_ENC(0x3E, vd, vs2, vs1)) : "memory")
#define VDOT_ACC_VV(vd, vs2, vs1)   asm volatile(".word %0" :: "i"(VDOT_ENC(0x39, vd, vs2, vs1)) : "memory")
#define VDOT16_VV(vd, vs2, vs1)     asm volatile(".word %0" :: "i"(VDOT_ENC(0x2E, vd, vs2, vs1)) : "memory")
#define VDOT16_ACC_VV(vd, vs2, vs1) asm volatile(".word %0" :: "i"(VDOT_ENC(0x16, vd, vs2, vs1)) : "memory")
#define VDOT2_VV(vd, vs2, vs1)      asm volatile(".word %0" :: "i"(VDOT_ENC(0x15, vd, vs2, vs1)) : "memory")

static inline uint64_t rd_mcycle(void) {
    uint64_t v;
    asm volatile("csrr %0, mcycle" : "=r"(v));
    return v;
}

static inline uint64_t rd_minstret(void) {
    uint64_t v;
    asm volatile("csrr %0, minstret" : "=r"(v));
    return v;
}

static inline void fence_all(void) {
    asm volatile("fence rw, rw" ::: "memory");
}

#endif
