# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""
network_layer.py
-----------------
A lightweight simulation of a 5G/6G network node exchange that consumes
the quantum-derived key from bb84_qkd.py to encrypt a real control-plane
style message (e.g. a UE registration request / gNodeB handover command).

This is NOT a full 5G stack -- it's a compact, readable model of the part
that matters for this demo: how a quantum key becomes the symmetric key
protecting an actual over-the-air / backhaul message, using a one-time-pad
style XOR cipher (which is information-theoretically secure given a truly
random key of at least the message length, exactly what BB84 supplies).
"""

import numpy as np


def bits_to_bytes(bits: np.ndarray) -> bytes:
    n = (len(bits) // 8) * 8
    bits = bits[:n]
    return np.packbits(bits).tobytes()


def key_to_keystream(key_bits: np.ndarray, n_bytes: int) -> bytes:
    """Stretch/truncate the QKD key bits into exactly n_bytes of keystream."""
    needed_bits = n_bytes * 8
    if len(key_bits) >= needed_bits:
        stream_bits = key_bits[:needed_bits]
    else:
        # Not enough raw key bits -- in a real system you'd run more BB84
        # rounds or feed the key into a keyed PRF. Here we simply repeat it
        # (only used if the demo message is longer than the generated key).
        reps = int(np.ceil(needed_bits / len(key_bits)))
        stream_bits = np.tile(key_bits, reps)[:needed_bits]
    return np.packbits(stream_bits).tobytes()


def xor_encrypt(message: str, key_bits: np.ndarray) -> bytes:
    msg_bytes = message.encode("utf-8")
    keystream = key_to_keystream(key_bits, len(msg_bytes))
    return bytes(m ^ k for m, k in zip(msg_bytes, keystream))


def xor_decrypt(ciphertext: bytes, key_bits: np.ndarray) -> str:
    keystream = key_to_keystream(key_bits, len(ciphertext))
    plain_bytes = bytes(c ^ k for c, k in zip(ciphertext, keystream))
    return plain_bytes.decode("utf-8", errors="replace")


class NetworkNode:
    """A minimal stand-in for a gNodeB / UE / 6G RAN node."""

    def __init__(self, name: str):
        self.name = name
        self.shared_key = None

    def install_key(self, key_bits: np.ndarray):
        self.shared_key = np.array(key_bits, dtype=int)

    def send_secure_message(self, message: str) -> bytes:
        if self.shared_key is None or len(self.shared_key) == 0:
            raise RuntimeError(f"{self.name}: no quantum key installed -- cannot secure control plane traffic")
        ciphertext = xor_encrypt(message, self.shared_key)
        print(f"[{self.name}] TX over 5G/6G control channel (ciphertext, hex): {ciphertext.hex()}")
        return ciphertext

    def receive_secure_message(self, ciphertext: bytes) -> str:
        if self.shared_key is None or len(self.shared_key) == 0:
            raise RuntimeError(f"{self.name}: no quantum key installed -- cannot decode control plane traffic")
        plaintext = xor_decrypt(ciphertext, self.shared_key)
        print(f"[{self.name}] RX decrypted message: {plaintext!r}")
        return plaintext
