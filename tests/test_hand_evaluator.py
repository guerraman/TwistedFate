import pytest
from backend.engine.cards import Card, Rank, Suit
from backend.engine.hand_evaluator import evaluate

CASES = [
    # (cartas, mano_esperada, pago_esperado)
    ([Card(Rank.ACE,Suit.SPADES),Card(Rank.KING,Suit.SPADES),
      Card(Rank.QUEEN,Suit.SPADES),Card(Rank.JACK,Suit.SPADES),
      Card(Rank.TEN,Suit.SPADES)],
     "Royal Flush", 800),

    ([Card(Rank.NINE,Suit.HEARTS),Card(Rank.EIGHT,Suit.HEARTS),
      Card(Rank.SEVEN,Suit.HEARTS),Card(Rank.SIX,Suit.HEARTS),
      Card(Rank.FIVE,Suit.HEARTS)],
     "Straight Flush", 50),

    ([Card(Rank.ACE,Suit.SPADES),Card(Rank.ACE,Suit.HEARTS),
      Card(Rank.ACE,Suit.DIAMONDS),Card(Rank.ACE,Suit.CLUBS),
      Card(Rank.KING,Suit.SPADES)],
     "Four of a Kind", 25),

    ([Card(Rank.ACE,Suit.SPADES),Card(Rank.FIVE,Suit.HEARTS),
      Card(Rank.FOUR,Suit.CLUBS),Card(Rank.THREE,Suit.DIAMONDS),
      Card(Rank.TWO,Suit.HEARTS)],
     "Straight", 4),  # Rueda A-2-3-4-5

    ([Card(Rank.JACK,Suit.HEARTS),Card(Rank.JACK,Suit.DIAMONDS),
      Card(Rank.TWO,Suit.CLUBS),Card(Rank.FIVE,Suit.SPADES),
      Card(Rank.NINE,Suit.HEARTS)],
     "Jacks or Better", 1),

    ([Card(Rank.TEN,Suit.HEARTS),Card(Rank.TEN,Suit.DIAMONDS),
      Card(Rank.TWO,Suit.CLUBS),Card(Rank.FIVE,Suit.SPADES),
      Card(Rank.NINE,Suit.HEARTS)],
     "No Win", 0),  # Pareja de 10s no gana
]

@pytest.mark.parametrize("cards,expected_name,expected_pay", CASES)
def test_evaluate(cards, expected_name, expected_pay):
    name, pay = evaluate(cards)
    assert name == expected_name, f"Esperaba {expected_name}, obtuve {name}"
    assert pay == expected_pay
