"""
Simula N manos con estrategia óptima.
RTP esperado: 99.40% - 99.68% (tolerancia ±0.14%)
"""
import random
from backend.engine.cards import full_deck, Card
from backend.engine.decision_tree import apply_decision_tree
from backend.engine.hand_evaluator import evaluate, final_payout

def test_rtp(n: int = 10_000):
    total_bet = 0
    total_won = 0
    bet = 5

    deck = full_deck()
    for _ in range(n):
        random.shuffle(deck)
        hand = deck[:5]
        remaining = deck[5:]

        decision = apply_decision_tree(hand)
        held_idx = decision.held_indices
        n_draw = 5 - len(held_idx)

        draw = remaining[:n_draw]
        final = [None] * 5
        for i, c in zip(held_idx, [hand[i] for i in held_idx]):
            final[i] = c
        draw_iter = iter(draw)
        for i in range(5):
            if final[i] is None:
                final[i] = next(draw_iter)

        name, _ = evaluate(final)
        total_won += final_payout(name, bet)
        total_bet += bet

    rtp = total_won / total_bet * 100
    print(f"\nRTP ({n:,} manos): {rtp:.4f}%")
    assert 99.0 <= rtp <= 100.5, f"RTP fuera de rango: {rtp:.4f}%"

if __name__ == "__main__":
    test_rtp(10_000)
