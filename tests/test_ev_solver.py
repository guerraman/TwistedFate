import pytest
from backend.engine.cards import Card, Rank, Suit
from backend.engine.ev_solver import solve, best_hold

def test_best_hold_royal_flush():
    """Test that a completed Royal Flush holds all 5 cards."""
    hand = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
    ]
    indices, ev = best_hold(hand)
    assert set(indices) == {0, 1, 2, 3, 4}
    assert ev == 800.0

def test_best_hold_four_to_royal():
    """Test that 4 to a Royal Flush holds the 4 cards and discards the off-suit."""
    hand = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TWO, Suit.HEARTS),
    ]
    indices, ev = best_hold(hand)
    assert set(indices) == {0, 1, 2, 3}
    assert ev > 18.0
