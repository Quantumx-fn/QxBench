/*
 * ML-DSA signature verification with mldsa-native, one parameter set per
 * build (MLD_CONFIG_PARAMETER_SET, see examples/mldsa_config.h). Measures two
 * cases with the harness and checks both results:
 *
 *   verify           a NIST ACVP sigVer vector that must verify
 *   verify-tampered  the same signature with one bit flipped, must be rejected
 *
 * The flipped bit is in c~, the commitment hash at the start of the
 * signature. A wrong c~ passes every early check and is only caught by the
 * final comparison, so the tampered case runs the whole verification too.
 *
 * A stack figure that saturates the harness's window also counts as a failure.
 * Ends with "mldsa_verify passed" or "mldsa_verify FAILED".
 */
#include <stdio.h>
#include <string.h>

#include "bench.h"
#include "mldsa_native.h"
#include "mldsa_vectors.h"

#ifndef BENCH_TARGET
#define BENCH_TARGET "unknown"
#endif

#if defined(MLD_CONFIG_REDUCE_RAM)
#define VARIANT " REDUCE_RAM"
#else
#define VARIANT ""
#endif

/* The deepest stack harness/bench.c can see: BENCH_WINDOW (see bench.h; the
 * Makefile sets it for this example) plus the harness's 256-byte GUARD. A
 * call that goes deeper is reported at this figure and flagged as saturated,
 * which this example treats as a failure. */
#define HARNESS_STACK_CAP (BENCH_WINDOW + 256u)
#define NEAR_CAP 1024u

/* mldsa_native.h drops its own naming macros at its end, so name the
 * function from the prefix examples/mldsa_config.h sets, such as
 * PQCP_MLDSA_NATIVE_MLDSA44_verify. */
#define NAME_(prefix, sym) prefix##_##sym
#define NAME(prefix, sym) NAME_(prefix, sym)
#define mldsa_verify NAME(MLD_CONFIG_NAMESPACE_PREFIX, verify)

_Static_assert(MLDSA_PK_LEN == MLDSA_PUBLICKEYBYTES(MLD_CONFIG_PARAMETER_SET), "public key length");
_Static_assert(MLDSA_SIG_LEN == MLDSA_BYTES(MLD_CONFIG_PARAMETER_SET), "signature length");

typedef struct {
    const uint8_t *sig;
    int ret;
} verify_arg;

static void run_verify(void *p) {
    verify_arg *a = p;
    a->ret = mldsa_verify(a->sig, mldsa_msg, MLDSA_MSG_LEN, mldsa_ctx, MLDSA_CTX_LEN, mldsa_pk);
}

/* Not on the stack, so the copy does not count towards the measurement. */
static uint8_t tampered[MLDSA_SIG_LEN];

static int check(const bench_result *r, int ret, int want, const char *what) {
    int ok = 1;
    bench_print(BENCH_TARGET, r);
    if (r->stack_bytes + NEAR_CAP >= HARNESS_STACK_CAP)
        printf("warning: %s stack %lu bytes is at or near the harness cap of %u bytes; the true peak may be higher\n",
               r->name, (unsigned long)r->stack_bytes, HARNESS_STACK_CAP);
    if (r->saturated) {
        printf("%s: stack saturated: the call used the whole painted window, so %lu bytes is only a lower bound; "
               "build with a larger BENCH_WINDOW (now %u bytes)\n",
               r->name, (unsigned long)r->stack_bytes, (unsigned)BENCH_WINDOW);
        ok = 0;
    }
    if (ret != want) {
        printf("%s: returned %d, expected %d (%s)\n", r->name, ret, want, what);
        ok = 0;
    }
    return ok;
}

int main(int argc, char **argv) {
    (void)argc;
    (void)argv;
    int ok = 1;
    bench_init();
    printf("ML-DSA-%d%s, %s tgId %d tcId %d\n", MLD_CONFIG_PARAMETER_SET, VARIANT, MLDSA_VECTOR_SOURCE,
           MLDSA_VECTOR_TGID, MLDSA_VECTOR_TCID);

    verify_arg good = {mldsa_sig, -1};
    bench_result r = bench_run("verify", run_verify, &good);
    ok &= check(&r, good.ret, 0, "a valid signature must verify");

    memcpy(tampered, mldsa_sig, sizeof tampered);
    tampered[0] ^= 0x01u;
    verify_arg bad = {tampered, 0};
    r = bench_run("verify-tampered", run_verify, &bad);
    ok &= check(&r, bad.ret, MLD_ERR_INVALID_SIGNATURE, "a tampered signature must be rejected");

    printf("%s\n", ok ? "mldsa_verify passed" : "mldsa_verify FAILED");
    return ok ? 0 : 1;
}
