/*
 * mldsa-native configuration for examples/mldsa_verify.c, passed to the
 * library and the example with -DMLD_CONFIG_FILE='"mldsa_config.h"'. It
 * replaces mldsa/mldsa_native_config.h, so every option left out here keeps
 * that file's default: portable C, no native or assembly backends, buffers
 * on the stack.
 *
 * The Makefile builds one library per parameter set and sets on the command
 * line what differs between those builds:
 *   -DMLD_CONFIG_PARAMETER_SET=44, 65 or 87
 *   -DMLD_CONFIG_REDUCE_RAM for the low RAM variant
 */
#ifndef QXBENCH_MLDSA_CONFIG_H
#define QXBENCH_MLDSA_CONFIG_H

#if !defined(MLD_CONFIG_PARAMETER_SET)
#error "build with -DMLD_CONFIG_PARAMETER_SET=44, 65 or 87"
#endif

/* Verification only: leave out key generation and signing. */
#define MLD_CONFIG_NO_KEYPAIR_API
#define MLD_CONFIG_NO_SIGN_API

/* The default namespace, as mldsa/mldsa_native_config.h sets it. */
#if MLD_CONFIG_PARAMETER_SET == 44
#define MLD_CONFIG_NAMESPACE_PREFIX PQCP_MLDSA_NATIVE_MLDSA44
#elif MLD_CONFIG_PARAMETER_SET == 65
#define MLD_CONFIG_NAMESPACE_PREFIX PQCP_MLDSA_NATIVE_MLDSA65
#elif MLD_CONFIG_PARAMETER_SET == 87
#define MLD_CONFIG_NAMESPACE_PREFIX PQCP_MLDSA_NATIVE_MLDSA87
#else
#error "MLD_CONFIG_PARAMETER_SET must be 44, 65 or 87"
#endif

#endif
