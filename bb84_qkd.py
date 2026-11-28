# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""
bb84_qkd.py
-----------
A Qiskit implementation of the BB84 Quantum Key Distribution protocol.

Why this matters for 5G/6G:
The 5G/6G control plane (e.g. the N2/Xn interfaces between a gNodeB and
core network, or the link between a gNodeB and a User Equipment) currently
relies on classical public-key cryptography to bootstrap symmetric session
keys. That cryptography is vulnerable to future quantum computers (harvest
now, decrypt later attacks). BB84 lets two network nodes agree on a shared
secret key whose security is guaranteed by the laws of quantum mechanics
(no-cloning theorem) rather than computational hardness -- and any
eavesdropper on the quantum channel introduces a detectable error rate
(QBER). This module simulates that key-agreement step between a gNodeB
("Alice") and a UE / peer base station ("Bob").
"""

import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

SIM = AerSimulator()


def _random_bits(n, rng):
    return rng.integers(0, 2, size=n)


def bb84_generate_raw_key(n_bits: int, eavesdropper: bool = False, seed: int | None = None):
    """
    Run one round of BB84 between Alice (sender) and Bob (receiver).

    Parameters
    ----------
    n_bits : number of qubits (raw bits) to send down the quantum channel
    eavesdropper : if True, an "Eve" intercepts and measures every qubit
                   in a randomly chosen basis before forwarding it on --
                   this models a man-in-the-middle attack on the quantum
                   channel (e.g. someone tapping a fiber link between a
                   gNodeB and a remote radio unit).
    seed : RNG seed for reproducibility

    Returns
    -------
    dict with Alice's bits/bases, Bob's bits/bases, and the sifted key
    (the subset of bits kept after Alice & Bob publicly compare bases).
    """
    rng = np.random.default_rng(seed)

    alice_bits = _random_bits(n_bits, rng)
    alice_bases = _random_bits(n_bits, rng)   # 0 = Z basis (computational), 1 = X basis (Hadamard)
    bob_bases = _random_bits(n_bits, rng)

    bob_bits = np.zeros(n_bits, dtype=int)
    eve_bases = _random_bits(n_bits, rng) if eavesdropper else None
    eve_bits = np.zeros(n_bits, dtype=int) if eavesdropper else None

    for i in range(n_bits):
        qc = QuantumCircuit(1, 1)

        # --- Alice encodes her bit in her chosen basis ---
        if alice_bits[i] == 1:
            qc.x(0)
        if alice_bases[i] == 1:
            qc.h(0)

        # --- Optional eavesdropper: intercept, measure, resend ---
        if eavesdropper:
            qc.barrier()
            if eve_bases[i] == 1:
                qc.h(0)
            qc.measure(0, 0)
            result = SIM.run(qc, shots=1, memory=True).result()
            measured = int(result.get_memory()[0])
            eve_bits[i] = measured

            # Eve re-prepares a fresh qubit in her measured state/basis
            # and forwards it to Bob (this is what introduces errors).
            qc = QuantumCircuit(1, 1)
            if measured == 1:
                qc.x(0)
            if eve_bases[i] == 1:
                qc.h(0)

        # --- Bob measures in his own randomly chosen basis ---
        if bob_bases[i] == 1:
            qc.h(0)
        qc.measure(0, 0)

        result = SIM.run(qc, shots=1, memory=True).result()
        bob_bits[i] = int(result.get_memory()[0])

    # --- Public basis reconciliation (classical channel, e.g. over the
    #     5G control plane's authenticated signalling link) ---
    matching = alice_bases == bob_bases
    sifted_alice = alice_bits[matching]
    sifted_bob = bob_bits[matching]

    return {
        "alice_bits": alice_bits,
        "alice_bases": alice_bases,
        "bob_bits": bob_bits,
        "bob_bases": bob_bases,
        "matching_mask": matching,
        "sifted_alice_key": sifted_alice,
        "sifted_bob_key": sifted_bob,
    }


def estimate_qber(sifted_alice, sifted_bob, sample_fraction: float = 0.3, seed: int | None = None):
    """
    Alice and Bob publicly reveal a random sample of their sifted key to
    estimate the Quantum Bit Error Rate (QBER). In a real deployment this
    sample is then discarded (never used as key material). A QBER above
    ~11% (the BB84 security threshold) means the channel is compromised
    and the key must be rejected -- this is how eavesdropping gets caught.
    """
    rng = np.random.default_rng(seed)
    n = len(sifted_alice)
    if n == 0:
        return 0.0, np.array([], dtype=int)

    sample_size = max(1, int(n * sample_fraction))
    sample_idx = rng.choice(n, size=sample_size, replace=False)

    mismatches = np.sum(sifted_alice[sample_idx] != sifted_bob[sample_idx])
    qber = mismatches / sample_size

    keep_idx = np.setdiff1d(np.arange(n), sample_idx)
    return qber, keep_idx


def derive_final_key(n_bits: int, eavesdropper: bool = False, seed: int | None = None,
                      qber_threshold: float = 0.11):
    """
    Full end-to-end BB84 run: generate raw key -> sift -> estimate QBER ->
    accept/reject -> return final shared secret key (as a bitstring).
    """
    raw = bb84_generate_raw_key(n_bits, eavesdropper=eavesdropper, seed=seed)
    sifted_alice = raw["sifted_alice_key"]
    sifted_bob = raw["sifted_bob_key"]

    qber, keep_idx = estimate_qber(sifted_alice, sifted_bob, seed=seed)

    final_alice_key = sifted_alice[keep_idx]
    final_bob_key = sifted_bob[keep_idx]

    accepted = qber <= qber_threshold and len(final_alice_key) > 0

    return {
        "raw_length": n_bits,
        "sifted_length": len(sifted_alice),
        "qber": qber,
        "accepted": accepted,
        "final_key_alice": final_alice_key,
        "final_key_bob": final_bob_key,
    }
