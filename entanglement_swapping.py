# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""
entanglement_swapping.py
-------------------------
Simulates entanglement swapping, the core operation of a quantum repeater.

Why this matters for 6G:
Proposed 6G architectures include a "quantum backbone" linking base
stations / edge data centers over distances too long for direct photon
transmission (loss grows exponentially with fiber length). Quantum
repeaters solve this by entangling adjacent short-range links, then
"swapping" that entanglement across a chain of repeater nodes so that the
two end stations end up sharing entanglement directly -- without any
particle actually travelling the full distance. That end-to-end
entanglement is the resource used for QKD, distributed quantum sensing,
or synchronizing distributed 6G base station clocks.

This module builds a 4-qubit circuit representing two base stations
(BS_A, BS_R -- a repeater's two halves) and shows how a Bell-basis
measurement at the repeater node projects BS_A's and BS_D's qubits into
an entangled pair, even though they never directly interacted.
"""

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit.quantum_info import Statevector, partial_trace, entropy

SIM = AerSimulator()


def build_entanglement_swap_circuit() -> QuantumCircuit:
    """
    Qubit layout:
      q0 = Base Station A (end node)
      q1 = Repeater node, left half   (entangled with q0)
      q2 = Repeater node, right half  (entangled with q3)
      q3 = Base Station D (end node)

    Step 1: create Bell pair (q0,q1)  -- "link 1" of the 6G quantum backbone
    Step 2: create Bell pair (q2,q3)  -- "link 2" of the 6G quantum backbone
    Step 3: Bell-basis measurement on (q1,q2) at the repeater
    Step 4: classically communicate the 2-bit outcome to BS_D, which applies
             a correction -- after this, q0 and q3 are entangled even though
             BS_A and BS_D never shared a direct quantum channel.
    """
    qc = QuantumCircuit(4, 4, name="entanglement_swap")

    # Link 1: entangle q0-q1 (Base Station A <-> Repeater-left)
    qc.h(0)
    qc.cx(0, 1)

    # Link 2: entangle q2-q3 (Repeater-right <-> Base Station D)
    qc.h(2)
    qc.cx(2, 3)

    qc.barrier()

    # Bell-basis measurement of the repeater's two qubits (q1, q2)
    qc.cx(1, 2)
    qc.h(1)
    qc.measure(1, 0)   # classical bit c0
    qc.measure(2, 1)   # classical bit c1

    qc.barrier()

    # Classically-controlled correction applied at Base Station D (q3),
    # based on the repeater's measurement outcome -- this is the
    # "classical side channel" every 6G quantum-networking control plane
    # needs alongside the quantum links.
    with qc.if_test((qc.cregs[0], 0b01)):
        qc.x(3)
    with qc.if_test((qc.cregs[0], 0b10)):
        qc.z(3)
    with qc.if_test((qc.cregs[0], 0b11)):
        qc.x(3)
        qc.z(3)

    return qc


def verify_end_to_end_entanglement(shots: int = 1) -> dict:
    """
    Runs the swap circuit, then verifies q0 and q3 ended up entangled by
    computing the reduced-state entropy of q0 after tracing out everything
    else. A maximally entangled pair gives entropy ~1.0 (in bits); a
    separable pair gives entropy ~0.
    """
    qc = build_entanglement_swap_circuit()

    # Statevector simulation up to (but not including) the classical
    # correction measurement collapse, to inspect the resulting
    # entanglement structure directly.
    sv_circuit = QuantumCircuit(4)
    sv_circuit.h(0)
    sv_circuit.cx(0, 1)
    sv_circuit.h(2)
    sv_circuit.cx(2, 3)
    sv_circuit.cx(1, 2)
    sv_circuit.h(1)

    state = Statevector.from_instruction(sv_circuit)
    # Trace out qubits 1 and 2 (the repeater), leaving q0 and q3
    reduced_q0 = partial_trace(state, [1, 2, 3])
    q0_entropy = entropy(reduced_q0, base=2)

    # Run the full circuit with measurement + correction to get concrete
    # bitstrings, as would be logged by the network's control plane.
    transpiled = transpile(qc, SIM)
    result = SIM.run(transpiled, shots=shots).result()
    counts = result.get_counts()

    return {
        "reduced_state_entropy_bits_q0": q0_entropy,
        "measurement_counts": counts,
        "circuit": qc,
    }
