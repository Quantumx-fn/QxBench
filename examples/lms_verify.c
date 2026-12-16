/*
 * LMS signature verification with Cisco hash-sigs (RFC 8554), for
 * LMS_SHA256_M32_H10 with LMOTS_SHA256_N32_W8 or LMOTS_SHA256_N32_W4
 * (selected at build time with -DLMS_OTS_W=8 or 4). Measures two cases with
 * the harness and checks both results:
 *
 *   verify           a valid RFC 8554 LMS signature that must verify
 *   verify-tampered  the same signature with one bit flipped, must be rejected
 *
 * The flipped bit is in C, the LM-OTS per-signature randomizer starting at byte
 * 8 of the LMS signature. A wrong C passes every header and parameter check
 * and is only caught by the final root comparison, so the tampered case runs
 * the whole verification too.
 *
 * A stack figure that saturates the harness's window also counts as a failure.
 * Ends with "lms_verify passed" or "lms_verify FAILED".
 */
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#include "bench.h"
#include "lm_verify.h"
#include "lms_vectors.h"

#ifndef BENCH_TARGET
#define BENCH_TARGET "unknown"
#endif

#define HARNESS_STACK_CAP (BENCH_WINDOW + 256u)
#define NEAR_CAP 1024u

_Static_assert(LMS_PK_LEN == 56u, "LMS SHA-256 public key length");
#if LMS_OTS_W == 8
_Static_assert(LMS_SIG_LEN == 1452u, "LMS H10 W8 signature length");
#elif LMS_OTS_W == 4
_Static_assert(LMS_SIG_LEN == 2508u, "LMS H10 W4 signature length");
#endif

typedef struct {
    const uint8_t *sig;
    bool ok;
} verify_arg;

static void run_verify(void *p) {
    verify_arg *a = p;
    a->ok = lm_validate_signature(lms_pk, lms_msg, LMS_MSG_LEN, false, a->sig, LMS_SIG_LEN);
}

/* Not on the stack, so the copy does not count towards the measurement. */
static uint8_t tampered[LMS_SIG_LEN];

static int check(const bench_result *r, bool got, bool want, const char *what) {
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
    if (got != want) {
        printf("%s: returned %d, expected %d (%s)\n", r->name, (int)got, (int)want, what);
        ok = 0;
    }
    return ok;
}

int main(int argc, char **argv) {
    (void)argc;
    (void)argv;
    int ok = 1;
    bench_init();
    printf("%s\n", LMS_PARAM_NAME);

    verify_arg good = {lms_sig, false};
    bench_result r = bench_run("verify", run_verify, &good);
    ok &= check(&r, good.ok, true, "a valid signature must verify");

    memcpy(tampered, lms_sig, sizeof tampered);
    tampered[8] ^= 0x01u;
    verify_arg bad = {tampered, true};
    r = bench_run("verify-tampered", run_verify, &bad);
    ok &= check(&r, bad.ok, false, "a tampered signature must be rejected");

    printf("%s\n", ok ? "lms_verify passed" : "lms_verify FAILED");
    return ok ? 0 : 1;
}
