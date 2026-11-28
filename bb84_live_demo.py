# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""
bb84_live_demo.py
------------------
An animated, real-Qiskit-circuits visualization of BB84 quantum key
distribution securing a gNodeB <-> UE link -- built to *watch*, not just
read console output.

Every photon in the animation is a genuine single-qubit Qiskit circuit run
on AerSimulator (via bb84_qkd.bb84_generate_raw_key), exactly like the rest
of this project -- this script's only job is to replay that run frame by
frame so you can see, in real time:

  * each qubit fly from Alice -> (optionally Eve) -> Bob
  * the sifted key build up bit by bit (green = kept, red = basis mismatch,
    discarded)
  * the measured QBER climb live, against BB84's 11% security threshold
  * the key get ACCEPTED or REJECTED the moment enough evidence is in

Toggle an eavesdropper on the channel with --eve and watch the QBER cross
the threshold in real time -- the exact mechanism that would let a 5G/6G
network detect a wiretapped fronthaul/backhaul link.

Usage
-----
    python bb84_live_demo.py                      # clean channel, 40 qubits
    python bb84_live_demo.py --eve                 # with an eavesdropper
    python bb84_live_demo.py --bits 80 --seed 7
    python bb84_live_demo.py --eve --save out.gif  # export an animated GIF
    python bb84_live_demo.py --no-show --save out.gif   # headless / CI use

Requires: qiskit, qiskit-aer, matplotlib, pillow (for --save).
"""

from __future__ import annotations

import argparse
import sys

import matplotlib
import numpy as np

from bb84_qkd import bb84_generate_raw_key

# QBER above this fraction means the channel is compromised -- same
# threshold used throughout the rest of this project (see bb84_qkd.py).
QBER_THRESHOLD = 0.11

# Minimum number of sifted bits collected before we're willing to call a
# verdict (accept/reject) -- avoids a jumpy verdict on the first 1-2 bits.
MIN_SIFTED_FOR_VERDICT = 8

ALICE_X, EVE_X, BOB_X = 1.0, 5.0, 9.0

# Sub-frames rendered per qubit, so the photon visibly flies across the
# channel (Alice -> Eve -> Bob) instead of teleporting straight to its
# destination on every animation frame.
STEPS_PER_QUBIT = 6


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Animated BB84 QKD demo: real Qiskit circuits, live QBER, "
                    "eavesdropper detection."
    )
    p.add_argument("--eve", action="store_true",
                    help="Put an eavesdropper on the quantum channel.")
    p.add_argument("--bits", type=int, default=40,
                    help="Number of raw qubits to send (default: 40).")
    p.add_argument("--seed", type=int, default=None,
                    help="RNG seed for reproducibility.")
    p.add_argument("--interval", type=int, default=220,
                    help="Milliseconds per animation frame (default: 220).")
    p.add_argument("--save", type=str, default=None,
                    help="Path to save an animated GIF (e.g. bb84_demo.gif).")
    p.add_argument("--no-show", action="store_true",
                    help="Don't open an interactive window (useful headless / in CI).")
    return p.parse_args()


def build_frame_data(n_bits: int, eavesdropper: bool, seed: int | None):
    """
    Run real BB84 circuits (via bb84_qkd.py) and pre-compute everything the
    animation needs per frame: whether each qubit's basis matched, its
    running position in the sifted key, and the cumulative QBER after each
    sifted bit.

    Note: for a live-updating demo we track QBER over *all* sifted bits
    seen so far, rather than a one-time public random sample as the
    protocol formally does (see bb84_qkd.estimate_qber) -- this trades a
    little protocol-purity for a QBER curve you can actually watch climb
    in real time. main.py's derive_final_key() is the reference
    implementation of the real sampling procedure.
    """
    raw = bb84_generate_raw_key(n_bits, eavesdropper=eavesdropper, seed=seed)
    matching = raw["matching_mask"]
    alice_bits = raw["alice_bits"]
    bob_bits = raw["bob_bits"]

    sifted_alice, sifted_bob = [], []
    running_qber = []
    for i in range(n_bits):
        if matching[i]:
            sifted_alice.append(int(alice_bits[i]))
            sifted_bob.append(int(bob_bits[i]))
        mismatches = sum(a != b for a, b in zip(sifted_alice, sifted_bob))
        qber = mismatches / len(sifted_alice) if sifted_alice else 0.0
        running_qber.append(qber)

    return {
        "matching": matching,
        "alice_bits": alice_bits,
        "bob_bits": bob_bits,
        "sifted_alice": sifted_alice,
        "sifted_bob": sifted_bob,
        "running_qber": running_qber,
    }


def make_animation(data: dict, n_bits: int, eavesdropper: bool, interval: int):
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation
    from matplotlib.patches import Circle

    fig = plt.figure(figsize=(9, 7), facecolor="#0d1117")
    gs = fig.add_gridspec(3, 1, height_ratios=[2.0, 1.6, 0.9], hspace=0.6)
    ax_channel = fig.add_subplot(gs[0])
    ax_qber = fig.add_subplot(gs[1])
    ax_bits = fig.add_subplot(gs[2])

    for ax in (ax_channel, ax_qber, ax_bits):
        ax.set_facecolor("#0d1117")
        for spine in ax.spines.values():
            spine.set_color("#30363d")
        ax.tick_params(colors="#8b949e")

    # --- Channel panel ---
    # y=0.7 hosts the node circles + the transmission line; the band above
    # (y=1.4 .. 2.3) is reserved for status text so nothing ever collides
    # with a node label.
    ax_channel.set_xlim(0, 10)
    ax_channel.set_ylim(0, 2.3)
    ax_channel.set_yticks([])
    ax_channel.set_xticks([])
    ax_channel.axhline(0.7, color="#30363d", linewidth=1, zorder=1)

    def node(x, label, sublabel, color):
        circ = Circle((x, 0.7), 0.5, facecolor=color, edgecolor="white",
                      linewidth=1.2, zorder=3)
        ax_channel.add_patch(circ)
        ax_channel.text(x, 0.78, label, ha="center", va="center",
                        color="white", fontsize=12, fontweight="bold", zorder=4)
        ax_channel.text(x, 0.52, sublabel, ha="center", va="center",
                        color="#dbe4ee", fontsize=8, zorder=4)

    node(ALICE_X, "Alice", "gNodeB", "#1f6feb")
    node(BOB_X, "Bob", "UE", "#238636")
    if eavesdropper:
        node(EVE_X, "Eve", "tapping", "#da3633")

    photon = Circle((ALICE_X, 0.7), 0.14, facecolor="#f0e442", edgecolor="none", zorder=5)
    ax_channel.add_patch(photon)
    basis_text = ax_channel.text(5.0, 1.55, "", ha="center", va="center",
                                  color="#f0e442", fontsize=10, fontweight="bold")
    verdict_text = ax_channel.text(5.0, 2.0, "", ha="center", va="center",
                                    color="white", fontsize=13, fontweight="bold")
    ax_channel.set_title(
        "BB84 quantum key distribution -- gNodeB <-> UE control link"
        + ("  (eavesdropper active)" if eavesdropper else "  (clean channel)"),
        color="white", fontsize=12, pad=12,
    )

    # --- QBER panel ---
    ax_qber.set_xlim(0, n_bits)
    ax_qber.set_ylim(0, 0.4)
    ax_qber.set_xlabel("Qubits sent", color="#8b949e", fontsize=9)
    ax_qber.set_ylabel("Measured QBER", color="#8b949e", fontsize=9)
    ax_qber.axhline(QBER_THRESHOLD, color="#f0883e", linestyle="--", linewidth=1.2,
                    label=f"Security threshold ({QBER_THRESHOLD:.0%})")
    ax_qber.legend(loc="upper left", fontsize=8, facecolor="#161b22",
                   edgecolor="#30363d", labelcolor="#c9d1d9")
    (qber_line,) = ax_qber.plot([], [], color="#58a6ff", linewidth=2)

    # --- Sifted key bit strip ---
    ax_bits.set_xlim(0, n_bits)
    ax_bits.set_ylim(0, 1)
    ax_bits.set_yticks([])
    ax_bits.set_xticks([])
    ax_bits.set_title("Sifted key (green = kept bit, red = QBER mismatch)",
                      color="#8b949e", fontsize=9, loc="left")
    bit_squares = []

    n_frames = n_bits * STEPS_PER_QUBIT

    def draw_bit_column(n_completed_qubits: int):
        """Redraw the bit strip for however many qubits have finished transit."""
        for sq in bit_squares:
            sq.remove()
        bit_squares.clear()
        sifted_a = data["sifted_alice"]
        sifted_b = data["sifted_bob"]
        n_sifted_so_far = int(np.sum(data["matching"][:n_completed_qubits]))
        for i in range(n_sifted_so_far):
            ok = sifted_a[i] == sifted_b[i]
            color = "#238636" if ok else "#da3633"
            rect = ax_bits.barh(0.5, 0.8, left=i, height=0.8, color=color,
                                edgecolor="none")[0]
            bit_squares.append(rect)

    # Stop the photon at each node's rim rather than its exact center, so
    # it never visually overlaps a node's label text on arrival.
    node_margin = 0.58

    def photon_x(qubit_idx: int, sub_progress: float) -> float:
        """X position of the photon mid-flight for a given qubit and 0..1 progress."""
        if not eavesdropper:
            start, end = ALICE_X + node_margin, BOB_X - node_margin
            return start + (end - start) * sub_progress
        if sub_progress <= 0.5:
            start, end = ALICE_X + node_margin, EVE_X - node_margin
            return start + (end - start) * (sub_progress / 0.5)
        start, end = EVE_X + node_margin, BOB_X - node_margin
        return start + (end - start) * ((sub_progress - 0.5) / 0.5)

    def update(frame_idx: int):
        qubit_idx = frame_idx // STEPS_PER_QUBIT
        step_in_qubit = frame_idx % STEPS_PER_QUBIT
        sub_progress = step_in_qubit / (STEPS_PER_QUBIT - 1)
        qubit_complete = step_in_qubit == STEPS_PER_QUBIT - 1
        n_completed_qubits = qubit_idx + (1 if qubit_complete else 0)

        photon.center = (photon_x(qubit_idx, sub_progress), 0.7)
        matched = bool(data["matching"][qubit_idx])
        photon.set_facecolor("#f0e442" if matched else "#6e7681")
        basis_text.set_text(
            f"qubit {qubit_idx + 1}/{n_bits}"
            + ("  -- basis matched, kept" if matched else "  -- basis mismatch, discarded")
        )

        qber_series = data["running_qber"][:n_completed_qubits]
        xs = np.arange(1, len(qber_series) + 1)
        qber_line.set_data(xs, qber_series)

        n_sifted = int(np.sum(data["matching"][:n_completed_qubits]))
        current_qber = qber_series[-1] if qber_series else 0.0
        if n_sifted < MIN_SIFTED_FOR_VERDICT:
            verdict_text.set_text("")
        elif current_qber <= QBER_THRESHOLD:
            verdict_text.set_text(f"KEY ACCEPTED  (QBER {current_qber:.1%}, {n_sifted} sifted bits)")
            verdict_text.set_color("#3fb950")
        else:
            verdict_text.set_text(f"KEY REJECTED  (QBER {current_qber:.1%}, eavesdropper detected)")
            verdict_text.set_color("#f85149")

        draw_bit_column(n_completed_qubits)
        return photon, qber_line, verdict_text, basis_text

    anim = FuncAnimation(fig, update, frames=n_frames, interval=interval // STEPS_PER_QUBIT,
                         blit=False, repeat=False)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.93, bottom=0.08)
    return fig, anim


def print_summary(data: dict, n_bits: int, eavesdropper: bool):
    n_sifted = len(data["sifted_alice"])
    final_qber = data["running_qber"][-1] if data["running_qber"] else 0.0
    accepted = n_sifted >= MIN_SIFTED_FOR_VERDICT and final_qber <= QBER_THRESHOLD
    print("\n" + "=" * 60)
    print(f"  BB84 run complete  --  {'eavesdropper present' if eavesdropper else 'clean channel'}")
    print("=" * 60)
    print(f"  Raw qubits sent:   {n_bits}")
    print(f"  Sifted key length: {n_sifted}")
    print(f"  Final QBER:        {final_qber:.1%}")
    print(f"  Key accepted?      {accepted}")
    print("=" * 60 + "\n")


def main():
    args = parse_args()

    if args.no_show or args.save:
        matplotlib.use("Agg")

    data = build_frame_data(args.bits, eavesdropper=args.eve, seed=args.seed)
    fig, anim = make_animation(data, args.bits, eavesdropper=args.eve, interval=args.interval)
    print_summary(data, args.bits, eavesdropper=args.eve)

    if args.save:
        print(f"Saving animation to {args.save} ...")
        anim.save(args.save, writer="pillow", fps=max(1, 1000 // args.interval))
        print("Done.")

    if not args.no_show:
        import matplotlib.pyplot as plt
        plt.show()


if __name__ == "__main__":
    sys.exit(main())
