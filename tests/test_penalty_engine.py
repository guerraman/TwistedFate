import pytest
from backend.engine.cards import Card, Rank, Suit
from backend.engine.penalty_engine import detect_penalties

def test_flush_penalty():
    """Test que detecta una carta de penalización de color (flush penalty)."""
    hand = [
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.TWO, Suit.SPADES),  # Penalty card
        Card(Rank.THREE, Suit.CLUBS),
    ]
    # Si mantenemos J y Q de picas, el 2 de picas es una penalty
    penalties = detect_penalties(hand, [0, 1])
    assert any(p.penalty_type == "flush" for p in penalties)

def test_straight_penalty():
    """Test que detecta una penalización de escalera por abajo."""
    hand = [
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.TEN, Suit.CLUBS),   # Penalty low (conecta con J-Q-K)
        Card(Rank.TWO, Suit.DIAMONDS),
    ]
    penalties = detect_penalties(hand, [0, 1, 2])
    assert any(p.penalty_type == "straight_low" for p in penalties)
