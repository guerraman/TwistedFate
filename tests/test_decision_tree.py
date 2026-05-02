from backend.engine.cards import Card, Rank, Suit
from backend.engine.decision_tree import apply_decision_tree

def test_four_to_royal_over_flush():
    """4 a Royal Flush debe superar al Flush completo."""
    hand = [
        Card(Rank.ACE, Suit.SPADES), Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES), Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TWO, Suit.SPADES),   # Flush completo pero sin la 10
    ]
    d = apply_decision_tree(hand)
    assert d.strategy_level == 1
    assert "Royal" in d.rule_name
    assert 0 not in d.held_indices or len(d.held_indices) == 4

def test_jacks_over_low_pair():
    """Pareja de Jotas supera a pareja baja."""
    hand = [
        Card(Rank.JACK, Suit.HEARTS), Card(Rank.JACK, Suit.SPADES),
        Card(Rank.THREE, Suit.CLUBS), Card(Rank.THREE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.HEARTS),
    ]
    d = apply_decision_tree(hand)
    # Two Pair debe detectarse (nivel 2) antes que Jacks or Better
    assert d.strategy_level == 2
    assert "Two Pair" in d.rule_name
