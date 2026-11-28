> 📈 **free trading signals — daily picks** — [subscribe here](https://194-242-56-10.sslip.io/m/gh)

# Quantum Networking Integration with 5G/6G

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Qiskit](https://img.shields.io/badge/qiskit-2.5.0-6929c4)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-demo%2Fteaching-orange)

A reference project built on Qiskit that simulates two real proposals for bringing quantum technology into 5G/6G networks:

1. **Quantum Key Distribution (BB84)** — uses quantum physics to establish a shared secret key between a base station and a device, and to detect eavesdroppers at the physical level.
2. **Entanglement swapping** — connects two distant base stations through a quantum repeater so that they become entangled, even with no single unbroken quantum channel between them.

Both demos run entirely on Qiskit's local `AerSimulator` — no quantum hardware or IBM Quantum account is needed — and each finishes in a few seconds. Every simulation maps back to a concrete 5G/6G scenario: a gNodeB authenticating a UE, or two base stations sharing entanglement across a repeater backbone.

> 📄 A full 36-page technical guide is included in [`docs/Quantum_Networking_Guide.pdf`](docs/Quantum_Networking_Guide.pdf). It covers the physics from first principles, a line-by-line code walkthrough, a 5G/6G architecture primer, a security threat model, and protocol comparisons.

---

## What this project demonstrates

| Building Block | What it gives you | Demo |
|---|---|---|
| **QKD (BB84 protocol)** | A shared secret key that's physically impossible to copy or intercept undetected | Demo 1 |
| **Entanglement swapping** | A way to extend quantum links across distances too long for one direct connection | Demo 2 |

**Demo 1 — QKD-secured control link.** A gNodeB ("Alice") and a UE ("Bob") run BB84 over a simulated quantum channel to agree on a shared key, then use it to XOR-encrypt (one-time-pad style) a realistic 5G control-plane message. The demo is then repeated with an eavesdropper on the channel, showing the Quantum Bit Error Rate (QBER) spike to ~25% and the key get correctly rejected — the mechanism that would protect a real quantum-secured fronthaul/backhaul link.

**Demo 2 — Entanglement swapping backbone.** Two base stations too far apart for a direct quantum link each share entanglement with a repeater node in between. A Bell-basis measurement at the repeater "swaps" that entanglement so the two base stations end up entangled with each other — the core primitive behind long-haul 6G quantum networks (QKD relay, distributed sensing, clock sync).

---

## Project structure

```
quantum_5g6g_network/
├── bb84_qkd.py                  # BB84 protocol implementation + QBER check
├── network_layer.py             # 5G/6G node model, QKD-encrypted messaging
├── entanglement_swapping.py     # Entanglement-swap circuit (quantum repeater)
├── main.py                      # Orchestrates both demos, narrated console output
├── requirements.txt             # Python dependencies
├── LICENSE
├── .gitignore
└── docs/
    └── Quantum_Networking_Guide.pdf   # Full technical reference guide
```

Suggested reading order: `bb84_qkd.py` → `network_layer.py` → `entanglement_swapping.py` → `main.py`.

---

## Getting started

### Prerequisites
- Python 3.10+ (the code uses `int | None` union-type syntax)
- pip

### Installation

```bash
git clone https://github.com/<your-username>/quantum_5g6g_network.git
cd quantum_5g6g_network

python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### Run

```bash
python main.py
```

Total runtime is a few seconds (Demo 1 simulates 512 individual single-qubit circuits; Demo 2 simulates one 4-qubit circuit). Tested against `qiskit==2.5.0` and `qiskit-aer==0.17.2`.

---

## Sample output

```
[Scenario A] Clean quantum channel (no eavesdropper)

  Raw qubits sent:      512
  Sifted key length:    265
  Measured QBER:        0.000%
  Key accepted?         True
  Final key length:     186 bits

  gNodeB encrypts and sends a real control-plane message:
  Message integrity check: PASSED

[Scenario B] Eavesdropper ('Eve') tapping the quantum channel

  Measured QBER:        ~25-30%   (BB84's telltale signature)
  Key accepted?         False
  --> Network correctly REJECTS this key
```

---

## How this maps to real 5G/6G architecture

| In this demo | In a real deployment |
|---|---|
| gNodeB / UE objects | Actual base station and user equipment, or two core-network elements |
| Simulated "quantum channel" | A dedicated fiber/free-space link carrying single photons, alongside the RF/fiber network |
| Basis reconciliation over a plain function call | The existing authenticated 5G signalling channel (NAS/RRC), reused for QKD metadata |
| BB84 final key | Feeds a standard symmetric cipher (e.g. AES-256) — QKD replaces key *exchange*, not the cipher itself |
| QBER threshold (11%) | An operator-configured policy threshold, analogous to an SLA alarm |
| Repeater node | A dedicated quantum repeater sited between distant gNodeBs/edge sites |
| XOR one-time-pad cipher | Production systems would seed AES from the QKD key rather than extend it by repetition |

See `docs/Quantum_Networking_Guide.pdf` (Sections 7, 13, 14) for the full architecture primer and threat model.

---

## Security notes

This is a **teaching/demo project**, not a production security implementation. In particular:

- The classical channel used for BB84 basis reconciliation is assumed to already be authenticated. BB84 secures key *agreement*, not classical-channel authentication — a real deployment needs a separate authentication mechanism (pre-shared key or post-quantum signature).
- Side-channel attacks on physical photon sources/detectors are out of scope for a software simulation.
- The demo's QBER sampling is illustrative; production BB84 implementations use rigorous finite-key security proofs.

Full threat-model breakdown: `docs/Quantum_Networking_Guide.pdf`, Section 14.

---

## Extending the project

- Generalize `entanglement_swapping.py` to N-hop repeater chains.
- Vary the eavesdropper's interception rate and plot QBER vs. interception fraction.
- Swap `AerSimulator()` for a noisy simulator or a real IBM Quantum backend via `qiskit-ibm-runtime`.
- Visualize qubit states with `plot_bloch_multivector` / `plot_state_qsphere`.

More ideas in `docs/Quantum_Networking_Guide.pdf`, Section 16.

---

## References

- C. H. Bennett & G. Brassard, *Quantum Cryptography: Public Key Distribution and Coin Tossing*, IEEE Int'l Conf. on Computers, Systems and Signal Processing, 1984.
- H.-J. Briegel, W. Dür, J. I. Cirac, P. Zoller, *Quantum Repeaters: The Role of Imperfect Local Operations in Quantum Communication*, Phys. Rev. Lett., 1998.
- [Qiskit documentation](https://docs.quantum.ibm.com)

## License

MIT — see [LICENSE](LICENSE).


---

### 📡 Daily signals

- free trading signals — daily picks → https://194-242-56-10.sslip.io/m/gh
- [Get the picks →](https://194-242-56-10.sslip.io/m/gh)
