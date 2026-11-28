# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""
main.py
-------
Quantum Networking Integration with 5G/6G -- demonstration project.

Run this file directly (`python main.py`) or step through it cell-by-cell
in VS Code's Jupyter-style "# %%" mode.

DEMO 1 -- Quantum Key Distribution securing a 5G/6G control-plane link
  A gNodeB ("Alice") and a UE ("Bob") use BB84 to agree on a shared secret
  key over a simulated quantum channel, then use that key to encrypt a
  real control-plane message. We then repeat the run with an eavesdropper
  on the channel and show how the QBER spikes and the key gets rejected --
  exactly the mechanism that would protect a 5G/6G quantum-secured
  fronthaul/backhaul link.

DEMO 2 -- Entanglement swapping across a 6G quantum repeater backbone
  Two base stations that are too far apart for a direct quantum link
  instead each share entanglement with a repeater node in between. A
  Bell-basis measurement at the repeater "swaps" that entanglement so the
  two base stations end up entangled with each other -- the building
  block for long-haul 6G quantum networks (QKD relay, distributed
  sensing, clock sync).
"""

import numpy as np

from bb84_qkd import derive_final_key
from network_layer import NetworkNode
from entanglement_swapping import verify_end_to_end_entanglement


def separator(title: str):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def demo_1_qkd_secured_control_link():
    separator("DEMO 1: BB84 QKD securing a gNodeB <-> UE control-plane link")

    n_bits = 512  # raw qubits sent; sifting keeps ~50%, sampling for QBER uses ~30% of that

    # --- Honest channel, no eavesdropper ---
    print("\n[Scenario A] Clean quantum channel (no eavesdropper)\n")
    result_clean = derive_final_key(n_bits=n_bits, eavesdropper=False, seed=42)
    print(f"  Raw qubits sent:      {result_clean['raw_length']}")
    print(f"  Sifted key length:    {result_clean['sifted_length']}")
    print(f"  Measured QBER:        {result_clean['qber']:.3%}")
    print(f"  Key accepted?         {result_clean['accepted']}")
    print(f"  Final key length:     {len(result_clean['final_key_alice'])} bits")

    if result_clean["accepted"]:
        gnb = NetworkNode("gNodeB")
        ue = NetworkNode("UE")
        gnb.install_key(result_clean["final_key_alice"])
        ue.install_key(result_clean["final_key_bob"])

        message = "REGISTRATION_ACCEPT: UE-IMSI=001010000000001; SLICE=eMBB; TAI=001-01-0007"
        print(f"\n  gNodeB encrypts and sends a real control-plane message:")
        ciphertext = gnb.send_secure_message(message)
        recovered = ue.receive_secure_message(ciphertext)
        print(f"  Message integrity check: {'PASSED' if recovered == message else 'FAILED'}")

    # --- Compromised channel, with eavesdropper ---
    print("\n[Scenario B] Eavesdropper ('Eve') tapping the quantum channel\n")
    result_eve = derive_final_key(n_bits=n_bits, eavesdropper=True, seed=42)
    print(f"  Raw qubits sent:      {result_eve['raw_length']}")
    print(f"  Sifted key length:    {result_eve['sifted_length']}")
    print(f"  Measured QBER:        {result_eve['qber']:.3%}  (expect ~25% -- BB84's telltale signature)")
    print(f"  Key accepted?         {result_eve['accepted']}")
    if not result_eve["accepted"]:
        print("  --> Network correctly REJECTS this key and would fall back to")
        print("      re-running BB84 on a new set of qubits / alerting the O&M layer.")


def demo_2_entanglement_swapping_backbone():
    separator("DEMO 2: Entanglement swapping across a 6G quantum repeater backbone")

    outcome = verify_end_to_end_entanglement(shots=1)

    print(f"\n  Topology: BaseStationA -- Repeater -- BaseStationD")
    print(f"  (BaseStationA and BaseStationD share NO direct quantum channel)\n")
    print(f"  Reduced-state entropy of BaseStationA's qubit after swap: "
          f"{outcome['reduced_state_entropy_bits_q0']:.4f} bits")
    print("  (~1.0 bit  => BaseStationA and BaseStationD are maximally entangled")
    print("               despite never directly interacting -- entanglement was")
    print("               'swapped' through the repeater's Bell measurement)")
    print(f"\n  Repeater's classical correction bits sent to BaseStationD (control")
    print(f"  plane side-channel), sample measurement: {outcome['measurement_counts']}")
    print("\n  This end-to-end entangled pair is now usable for long-haul QKD,")
    print("  distributed quantum sensing, or sub-nanosecond 6G base-station")
    print("  clock synchronization -- without needing a single unbroken fiber")
    print("  run between the two base stations.")

    print("\n  Circuit diagram:\n")
    print(outcome["circuit"].draw(output="text"))


if __name__ == "__main__":
    demo_1_qkd_secured_control_link()
    demo_2_entanglement_swapping_backbone()

    separator("DONE")
    print("Both demos completed. See README.md for background and how to extend this.")
