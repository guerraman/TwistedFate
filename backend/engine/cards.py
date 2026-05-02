from dataclasses import dataclass
from enum import IntEnum
from typing import List, Tuple
from itertools import combinations as _combinations

class Suit(IntEnum):
    CLUBS    = 0  # ♣
    DIAMONDS = 1  # ♦
    HEARTS   = 2  # ♥
    SPADES   = 3  # ♠

class Rank(IntEnum):
    TWO=2; THREE=3; FOUR=4; FIVE=5; SIX=6; SEVEN=7
    EIGHT=8; NINE=9; TEN=10; JACK=11; QUEEN=12; KING=13; ACE=14

RANK_LABELS = {
    2:'2',3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',
    10:'10',11:'J',12:'Q',13:'K',14:'A'
}
SUIT_SYMBOLS = {0:'♣', 1:'♦', 2:'♥', 3:'♠'}
RED_SUITS    = {Suit.DIAMONDS, Suit.HEARTS}

@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

    def label(self) -> str:
        return f"{RANK_LABELS[self.rank]}{SUIT_SYMBOLS[self.suit]}"

    def to_dict(self) -> dict:
        return {"rank": int(self.rank), "suit": int(self.suit),
                "label": self.label()}

    @staticmethod
    def from_dict(d: dict) -> "Card":
        return Card(rank=Rank(d["rank"]), suit=Suit(d["suit"]))

def full_deck() -> List[Card]:
    return [Card(Rank(r), Suit(s))
            for s in range(4)
            for r in range(2, 15)]

def remaining_deck(hand: List[Card]) -> List[Card]:
    hand_set = set(hand)
    return [c for c in full_deck() if c not in hand_set]
