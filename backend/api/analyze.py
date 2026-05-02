from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from engine.cards import Card as CardModel, Rank, Suit
from engine.advisor import analyze, AdviceResponse

router = APIRouter()

class CardInput(BaseModel):
    rank: int   # 2-14
    suit: int   # 0-3

class AnalyzeRequest(BaseModel):
    hand: List[CardInput]  # exactamente 5 cartas

class HoldOptionOut(BaseModel):
    held_indices: List[int]
    held_labels:  List[str]
    ev:           float
    is_optimal:   bool

class PenaltyOut(BaseModel):
    card_index:   int
    penalty_type: str
    severity:     float
    description:  str

class AnalyzeResponse(BaseModel):
    optimal_held:   List[int]
    optimal_labels: List[str]
    discard_labels: List[str]
    optimal_ev:     float
    current_hand:   str
    is_winning_now: bool
    strategy_rule:  str
    strategy_level: int
    target_hand:    str
    confidence:     str
    headline:       str
    explanation:    str
    penalties:      List[PenaltyOut]
    all_options:    List[HoldOptionOut]

@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_hand(req: AnalyzeRequest):
    if len(req.hand) != 5:
        raise HTTPException(400, "La mano debe tener exactamente 5 cartas")

    # Verificar que no hay duplicados
    cards_set = {(c.rank, c.suit) for c in req.hand}
    if len(cards_set) != 5:
        raise HTTPException(400, "La mano contiene cartas duplicadas")

    hand = [CardModel(rank=Rank(c.rank), suit=Suit(c.suit)) for c in req.hand]
    result = analyze(hand)

    return AnalyzeResponse(
        optimal_held   = result.optimal_held,
        optimal_labels = result.optimal_labels,
        discard_labels = result.discard_labels,
        optimal_ev     = result.optimal_ev,
        current_hand   = result.current_hand,
        is_winning_now = result.is_winning_now,
        strategy_rule  = result.strategy_rule,
        strategy_level = result.strategy_level,
        target_hand    = result.target_hand,
        confidence     = result.confidence,
        headline       = result.headline,
        explanation    = result.explanation,
        penalties      = [PenaltyOut(**p._asdict()) for p in result.penalties],
        all_options    = [HoldOptionOut(
            held_indices=o.held_indices,
            held_labels=o.held_labels,
            ev=o.ev,
            is_optimal=o.is_optimal
        ) for o in result.all_options],
    )
