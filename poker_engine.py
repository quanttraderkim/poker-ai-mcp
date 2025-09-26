"""
포커 게임 엔진 - 기본 클래스 및 파싱 시스템
Card, Position, HandRank, Street, GameState 클래스 구현
대소문자 무관 핸드 입력 처리 및 Suited/Offsuited 정확한 구분
"""

from enum import Enum
from typing import List, Dict, Set, Optional, Union, Tuple
import re
from itertools import combinations


class Suit(Enum):
    """카드 수트"""
    SPADES = "♠"
    HEARTS = "♥"
    DIAMONDS = "♦"
    CLUBS = "♣"


class Position(Enum):
    """6-max 테이블 포지션"""
    UTG = "UTG"      # Under The Gun
    MP = "MP"        # Middle Position
    CO = "CO"        # Cut Off
    BTN = "BTN"      # Button
    SB = "SB"        # Small Blind
    BB = "BB"        # Big Blind


class HandRank(Enum):
    """포커 핸드 랭킹"""
    HIGH_CARD = 1
    ONE_PAIR = 2
    TWO_PAIR = 3
    THREE_OF_A_KIND = 4
    STRAIGHT = 5
    FLUSH = 6
    FULL_HOUSE = 7
    FOUR_OF_A_KIND = 8
    STRAIGHT_FLUSH = 9
    ROYAL_FLUSH = 10


class Street(Enum):
    """게임 스트리트"""
    PREFLOP = "PREFLOP"
    FLOP = "FLOP"
    TURN = "TURN"
    RIVER = "RIVER"


class Card:
    """포커 카드 클래스"""
    
    RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
    RANK_VALUES = {rank: i for i, rank in enumerate(RANKS)}
    
    # 수트 매핑 (대소문자 무관)
    SUIT_MAP = {
        's': Suit.SPADES, 'spades': Suit.SPADES, '♠': Suit.SPADES,
        'h': Suit.HEARTS, 'hearts': Suit.HEARTS, '♥': Suit.HEARTS,
        'd': Suit.DIAMONDS, 'diamonds': Suit.DIAMONDS, '♦': Suit.DIAMONDS,
        'c': Suit.CLUBS, 'clubs': Suit.CLUBS, '♣': Suit.CLUBS
    }
    
    def __init__(self, rank: str, suit: Union[str, Suit]):
        """
        카드 초기화
        Args:
            rank: 카드 랭크 ('2'-'9', 'T', 'J', 'Q', 'K', 'A')
            suit: 카드 수트 (문자열 또는 Suit enum)
        """
        # 랭크 정규화 (대소문자 무관)
        self.rank = rank.upper()
        if self.rank not in self.RANKS:
            raise ValueError(f"Invalid rank: {rank}")
        
        # 수트 정규화
        if isinstance(suit, Suit):
            self.suit = suit
        else:
            suit_key = suit.lower()
            if suit_key in self.SUIT_MAP:
                self.suit = self.SUIT_MAP[suit_key]
            else:
                raise ValueError(f"Invalid suit: {suit}")
    
    def __str__(self):
        return f"{self.rank}{self.suit.value}"
    
    def __repr__(self):
        return f"Card('{self.rank}', {self.suit})"
    
    def __eq__(self, other):
        if not isinstance(other, Card):
            return False
        return self.rank == other.rank and self.suit == other.suit
    
    def __hash__(self):
        return hash((self.rank, self.suit))
    
    @classmethod
    def from_string(cls, card_str: str) -> 'Card':
        """
        문자열로부터 카드 생성 (예: 'As', 'KH', '2c')
        대소문자 무관 처리
        """
        card_str = card_str.strip()
        if len(card_str) < 2:
            raise ValueError(f"Invalid card string: {card_str}")
        
        rank = card_str[0].upper()
        suit = card_str[1:].lower()
        
        return cls(rank, suit)


class GameState:
    """게임 상황 정보 클래스"""
    
    def __init__(self, 
                 street: Street = Street.PREFLOP,
                 position: Optional[Position] = None,
                 hole_cards: Optional[List[Card]] = None,
                 board_cards: Optional[List[Card]] = None,
                 pot_size: float = 0,
                 stack_size: float = 0,
                 effective_stack: float = 0,
                 num_players: int = 6):
        """
        게임 상태 초기화
        Args:
            street: 현재 스트리트
            position: 현재 포지션
            hole_cards: 홀카드 (2장)
            board_cards: 보드 카드 (0-5장)
            pot_size: 팟 크기
            stack_size: 스택 크기
            effective_stack: 유효 스택
            num_players: 플레이어 수
        """
        self.street = street
        self.position = position
        self.hole_cards = hole_cards or []
        self.board_cards = board_cards or []
        self.pot_size = pot_size
        self.stack_size = stack_size
        self.effective_stack = effective_stack
        self.num_players = num_players
    
    def is_valid(self) -> bool:
        """게임 상태 유효성 검사"""
        # 홀카드는 정확히 2장
        if len(self.hole_cards) != 0 and len(self.hole_cards) != 2:
            return False
        
        # 보드 카드 수 검사
        if self.street == Street.PREFLOP and len(self.board_cards) != 0:
            return False
        elif self.street == Street.FLOP and len(self.board_cards) != 3:
            return False
        elif self.street == Street.TURN and len(self.board_cards) != 4:
            return False
        elif self.street == Street.RIVER and len(self.board_cards) != 5:
            return False
        
        return True


class HandRange:
    """포커 핸드 레인지 클래스"""
    
    def __init__(self, range_string: str = ""):
        """
        핸드 레인지 초기화
        Args:
            range_string: 레인지 문자열 (예: "AA, KK, AKs, AKo")
        """
        self.combos: Set[Tuple[Card, Card]] = set()
        if range_string:
            self.parse_range(range_string)
    
    def parse_range(self, range_string: str):
        """레인지 문자열 파싱"""
        # 구현 예정
        pass
    
    def add_combo(self, card1: Card, card2: Card):
        """콤보 추가"""
        if card1 == card2:
            raise ValueError("Same card cannot appear twice")
        # 정렬하여 일관성 유지
        combo = tuple(sorted([card1, card2], key=lambda x: (x.rank, x.suit.value)))
        self.combos.add(combo)
    
    def get_combo_count(self) -> int:
        """총 콤보 수 반환"""
        return len(self.combos)


class PokerEngine:
    """포커 엔진 메인 클래스"""
    
    def __init__(self):
        """포커 엔진 초기화"""
        self.suits = list(Suit)
        self.ranks = Card.RANKS
    
    def parse_hand(self, hand_input: str) -> Dict:
        """
        핸드 입력 파싱 메인 함수
        대소문자 무관, Suited/Offsuited 구분 처리
        
        Args:
            hand_input: 핸드 입력 문자열
            
        Returns:
            파싱 결과 딕셔너리
        """
        hand_input = hand_input.strip()
        
        # 개별 카드들 (공백으로 구분) vs 핸드 범위 구분
        if ' ' in hand_input:
            return self._parse_specific_cards(hand_input)
        else:
            return self._parse_hand_range(hand_input)
    
    def _parse_specific_cards(self, cards_input: str) -> Dict:
        """
        구체적인 카드들 파싱 (예: "As Kh")
        """
        try:
            card_strings = cards_input.split()
            cards = [Card.from_string(card_str) for card_str in card_strings]
            
            # 중복 카드 검사
            if len(cards) != len(set(cards)):
                return {
                    "success": False,
                    "error": "중복된 카드가 있습니다",
                    "input": cards_input
                }
            
            return {
                "success": True,
                "type": "specific_cards",
                "cards": [str(card) for card in cards],
                "count": len(cards),
                "input": cards_input
            }
            
        except ValueError as e:
            return {
                "success": False,
                "error": str(e),
                "input": cards_input
            }
    
    def _parse_hand_range(self, hand_input: str) -> Dict:
        """
        핸드 범위 파싱 (예: "AKs", "AKo", "AA")
        """
        hand_input = hand_input.upper().strip()
        
        # 페어 패턴 검사 (예: AA, KK, 77)
        if len(hand_input) == 2 and hand_input[0] == hand_input[1]:
            return self._parse_pair(hand_input)
        
        # Suited/Offsuited 패턴 검사 (예: AKs, AKo)
        if len(hand_input) == 3:
            if hand_input.endswith('S'):
                return self._parse_suited(hand_input[:-1])
            elif hand_input.endswith('O'):
                return self._parse_offsuited(hand_input[:-1])
        
        # 길이가 2인 경우 (s/o 없음) - offsuited로 간주
        if len(hand_input) == 2:
            return self._parse_offsuited(hand_input)
        
        return {
            "success": False,
            "error": f"인식할 수 없는 핸드 형식: {hand_input}",
            "input": hand_input
        }
    
    def _parse_pair(self, pair_str: str) -> Dict:
        """
        페어 파싱 (예: AA -> 6가지 조합)
        """
        rank = pair_str[0]
        if rank not in self.ranks:
            return {
                "success": False,
                "error": f"잘못된 랭크: {rank}",
                "input": pair_str
            }
        
        # 4개 수트에서 2개 선택: C(4,2) = 6가지
        combos = []
        for suit1, suit2 in combinations(self.suits, 2):
            card1 = Card(rank, suit1)
            card2 = Card(rank, suit2)
            combos.append((str(card1), str(card2)))
        
        return {
            "success": True,
            "type": "pair",
            "rank": rank,
            "combos": combos,
            "combo_count": len(combos),
            "input": pair_str,
            "description": f"{rank}{rank} 페어의 모든 가능한 조합"
        }
    
    def _parse_suited(self, cards_str: str) -> Dict:
        """
        Suited 조합 파싱 (예: AK -> AKs, 4가지 조합)
        """
        if len(cards_str) != 2:
            return {
                "success": False,
                "error": f"잘못된 카드 조합: {cards_str}",
                "input": cards_str + "s"
            }
        
        rank1, rank2 = cards_str[0], cards_str[1]
        if rank1 not in self.ranks or rank2 not in self.ranks:
            return {
                "success": False,
                "error": f"잘못된 랭크: {rank1} 또는 {rank2}",
                "input": cards_str + "s"
            }
        
        if rank1 == rank2:
            return {
                "success": False,
                "error": "페어는 suited가 될 수 없습니다",
                "input": cards_str + "s"
            }
        
        # 각 수트별로 1가지씩, 총 4가지
        combos = []
        for suit in self.suits:
            card1 = Card(rank1, suit)
            card2 = Card(rank2, suit)
            combos.append((str(card1), str(card2)))
        
        return {
            "success": True,
            "type": "suited",
            "ranks": (rank1, rank2),
            "combos": combos,
            "combo_count": len(combos),
            "input": cards_str + "s",
            "description": f"{rank1}{rank2}s (같은 수트의 {rank1}와 {rank2})"
        }
    
    def _parse_offsuited(self, cards_str: str) -> Dict:
        """
        Offsuited 조합 파싱 (예: AK -> AKo, 12가지 조합)
        """
        if len(cards_str) != 2:
            return {
                "success": False,
                "error": f"잘못된 카드 조합: {cards_str}",
                "input": cards_str
            }
        
        rank1, rank2 = cards_str[0], cards_str[1]
        if rank1 not in self.ranks or rank2 not in self.ranks:
            return {
                "success": False,
                "error": f"잘못된 랭크: {rank1} 또는 {rank2}",
                "input": cards_str
            }
        
        if rank1 == rank2:
            # 페어인 경우 페어로 파싱
            return self._parse_pair(cards_str)
        
        # 서로 다른 수트: 4×3 = 12가지
        combos = []
        for suit1 in self.suits:
            for suit2 in self.suits:
                if suit1 != suit2:
                    card1 = Card(rank1, suit1)
                    card2 = Card(rank2, suit2)
                    combos.append((str(card1), str(card2)))
        
        return {
            "success": True,
            "type": "offsuited",
            "ranks": (rank1, rank2),
            "combos": combos,
            "combo_count": len(combos),
            "input": cards_str + ("o" if not cards_str.endswith('o') else ""),
            "description": f"{rank1}{rank2}o (다른 수트의 {rank1}와 {rank2})"
        }
    
    def analyze_hand_strength(self, hand_input: str, position: str) -> Dict:
        """
        핸드 강도 분석
        """
        parse_result = self.parse_hand(hand_input)
        if not parse_result.get("success"):
            return parse_result
        
        # 기본 분석 결과
        analysis = {
            "hand_info": parse_result,
            "position": position,
            "strength_category": "Unknown",
            "play_recommendation": "Analyze further",
            "notes": []
        }
        
        # 간단한 강도 분석 (추후 확장)
        if parse_result.get("type") == "pair":
            rank = parse_result.get("rank")
            if rank in ['A', 'K', 'Q']:
                analysis["strength_category"] = "Premium"
                analysis["play_recommendation"] = "Strong open/raise"
            elif rank in ['J', 'T', '9']:
                analysis["strength_category"] = "Medium"
                analysis["play_recommendation"] = "Position dependent"
            else:
                analysis["strength_category"] = "Weak"
                analysis["play_recommendation"] = "Fold in early position"
        
        return analysis


class HandEvaluator:
    """스트리트별 핸드 평가 엔진"""
    
    # 프리플롭 핸드 스트렝스 매핑
    PREFLOP_STRENGTH = {
        # Premium hands (90%+ 승률)
        'AA': {'strength': 95, 'category': 'premium'},
        'KK': {'strength': 90, 'category': 'premium'},
        'QQ': {'strength': 88, 'category': 'premium'},
        'AKs': {'strength': 87, 'category': 'premium'},
        
        # Strong hands (70-85% 승률)
        'JJ': {'strength': 85, 'category': 'strong'},
        'AKo': {'strength': 82, 'category': 'strong'},
        'TT': {'strength': 80, 'category': 'strong'},
        'AQs': {'strength': 78, 'category': 'strong'},
        'AQo': {'strength': 75, 'category': 'strong'},
        'AJs': {'strength': 74, 'category': 'strong'},
        'KQs': {'strength': 72, 'category': 'strong'},
        'AJo': {'strength': 70, 'category': 'strong'},
        
        # Medium hands (55-70% 승률)
        '99': {'strength': 68, 'category': 'medium'},
        'KQo': {'strength': 66, 'category': 'medium'},
        '88': {'strength': 65, 'category': 'medium'},
        'ATs': {'strength': 64, 'category': 'medium'},
        'KJs': {'strength': 62, 'category': 'medium'},
        'QJs': {'strength': 60, 'category': 'medium'},
        'ATo': {'strength': 58, 'category': 'medium'},
        'KJo': {'strength': 57, 'category': 'medium'},
        'A9s': {'strength': 55, 'category': 'medium'},
    }
    
    def __init__(self):
        """핸드 평가기 초기화"""
        pass
    
    def evaluate_preflop(self, hole_cards: List[Card]) -> Dict:
        """
        프리플롭: 2장 홀카드 스트렝스 평가
        
        Args:
            hole_cards: 홀카드 2장
            
        Returns:
            핸드 스트렝스 정보
        """
        if len(hole_cards) != 2:
            raise ValueError("프리플롭에는 정확히 2장의 홀카드가 필요합니다")
        
        card1, card2 = hole_cards
        hand_notation = self._get_hand_notation(card1, card2)
        
        # 미리 정의된 스트렝스에서 조회
        if hand_notation in self.PREFLOP_STRENGTH:
            strength_data = self.PREFLOP_STRENGTH[hand_notation]
            return {
                "hand_notation": hand_notation,
                "strength": strength_data['strength'],
                "category": strength_data['category'],
                "cards": [str(card1), str(card2)]
            }
        
        # 정의되지 않은 핸드는 약한 핸드로 분류
        return {
            "hand_notation": hand_notation,
            "strength": 30,  # 기본 약한 강도
            "category": "weak",
            "cards": [str(card1), str(card2)]
        }
    
    def evaluate_flop(self, hole_cards: List[Card], board: List[Card]) -> Dict:
        """
        플롭: 5장 정확한 핸드 랭킹
        
        Args:
            hole_cards: 홀카드 2장
            board: 보드카드 3장
            
        Returns:
            핸드 랭크 정보
        """
        if len(hole_cards) != 2:
            raise ValueError("홀카드는 정확히 2장이어야 합니다")
        if len(board) != 3:
            raise ValueError("플롭에는 정확히 3장의 보드카드가 필요합니다")
        
        all_cards = hole_cards + board
        hand_rank, kickers = self._evaluate_five_cards(all_cards)
        
        return {
            "hand_rank": hand_rank.name,
            "hand_rank_value": hand_rank.value,
            "kickers": kickers,
            "cards": [str(card) for card in all_cards],
            "best_hand": self._describe_hand(hand_rank, kickers)
        }
    
    def evaluate_turn(self, hole_cards: List[Card], board: List[Card]) -> Dict:
        """
        턴: 6장 중 최고 5장 조합
        
        Args:
            hole_cards: 홀카드 2장
            board: 보드카드 4장
            
        Returns:
            최고 핸드 조합 정보
        """
        if len(hole_cards) != 2:
            raise ValueError("홀카드는 정확히 2장이어야 합니다")
        if len(board) != 4:
            raise ValueError("턴에는 정확히 4장의 보드카드가 필요합니다")
        
        all_cards = hole_cards + board
        best_hand, best_rank, best_kickers = self._find_best_hand(all_cards)
        
        return {
            "hand_rank": best_rank.name,
            "hand_rank_value": best_rank.value,
            "kickers": best_kickers,
            "best_five_cards": [str(card) for card in best_hand],
            "all_cards": [str(card) for card in all_cards],
            "best_hand": self._describe_hand(best_rank, best_kickers)
        }
    
    def evaluate_river(self, hole_cards: List[Card], board: List[Card]) -> Dict:
        """
        리버: 7장 중 최고 5장 조합
        
        Args:
            hole_cards: 홀카드 2장
            board: 보드카드 5장
            
        Returns:
            최고 핸드 조합 정보
        """
        if len(hole_cards) != 2:
            raise ValueError("홀카드는 정확히 2장이어야 합니다")
        if len(board) != 5:
            raise ValueError("리버에는 정확히 5장의 보드카드가 필요합니다")
        
        all_cards = hole_cards + board
        best_hand, best_rank, best_kickers = self._find_best_hand(all_cards)
        
        return {
            "hand_rank": best_rank.name,
            "hand_rank_value": best_rank.value,
            "kickers": best_kickers,
            "best_five_cards": [str(card) for card in best_hand],
            "all_cards": [str(card) for card in all_cards],
            "best_hand": self._describe_hand(best_rank, best_kickers)
        }
    
    def _get_hand_notation(self, card1: Card, card2: Card) -> str:
        """홀카드 2장을 핸드 표기법으로 변환"""
        rank1 = card1.rank
        rank2 = card2.rank
        
        # 페어인 경우
        if rank1 == rank2:
            return rank1 + rank2
        
        # 높은 랭크를 앞으로
        ranks = [rank1, rank2]
        rank_values = [Card.RANK_VALUES[rank] for rank in ranks]
        
        if rank_values[0] < rank_values[1]:
            ranks = [ranks[1], ranks[0]]
        
        # 같은 수트인지 확인
        if card1.suit == card2.suit:
            return ranks[0] + ranks[1] + 's'
        else:
            return ranks[0] + ranks[1] + 'o'
    
    def _find_best_hand(self, cards: List[Card]) -> Tuple[List[Card], HandRank, List[int]]:
        """7장 또는 6장에서 최고의 5장 조합 찾기"""
        best_rank = HandRank.HIGH_CARD
        best_kickers = []
        best_cards = []
        
        # 모든 5장 조합 확인
        for five_cards in combinations(cards, 5):
            hand_rank, kickers = self._evaluate_five_cards(list(five_cards))
            
            # 더 좋은 핸드인지 비교
            if self._is_better_hand(hand_rank, kickers, best_rank, best_kickers):
                best_rank = hand_rank
                best_kickers = kickers
                best_cards = list(five_cards)
        
        return best_cards, best_rank, best_kickers
    
    def _evaluate_five_cards(self, cards: List[Card]) -> Tuple[HandRank, List[int]]:
        """5장 카드의 정확한 핸드 랭크 평가"""
        if len(cards) != 5:
            raise ValueError("정확히 5장의 카드가 필요합니다")
        
        ranks = [Card.RANK_VALUES[card.rank] for card in cards]
        suits = [card.suit for card in cards]
        
        # 랭크별 개수 세기
        rank_counts = self._get_rank_counts(ranks)
        sorted_ranks = sorted(ranks, reverse=True)
        
        # 플러시 체크
        is_flush = self._is_flush(suits)
        
        # 스트레이트 체크
        is_straight, straight_high = self._is_straight(ranks)
        
        # 핸드 랭크 결정
        if is_straight and is_flush:
            if straight_high == 12:  # A-high straight flush (로얄 플러시)
                return HandRank.ROYAL_FLUSH, [12]
            else:
                return HandRank.STRAIGHT_FLUSH, [straight_high]
        
        # 포카드
        if 4 in rank_counts.values():
            four_rank = [rank for rank, count in rank_counts.items() if count == 4][0]
            kicker = [rank for rank, count in rank_counts.items() if count == 1][0]
            return HandRank.FOUR_OF_A_KIND, [four_rank, kicker]
        
        # 풀하우스
        if 3 in rank_counts.values() and 2 in rank_counts.values():
            three_rank = [rank for rank, count in rank_counts.items() if count == 3][0]
            pair_rank = [rank for rank, count in rank_counts.items() if count == 2][0]
            return HandRank.FULL_HOUSE, [three_rank, pair_rank]
        
        # 플러시
        if is_flush:
            return HandRank.FLUSH, sorted_ranks
        
        # 스트레이트
        if is_straight:
            return HandRank.STRAIGHT, [straight_high]
        
        # 트리플
        if 3 in rank_counts.values():
            three_rank = [rank for rank, count in rank_counts.items() if count == 3][0]
            kickers = sorted([rank for rank, count in rank_counts.items() if count == 1], reverse=True)
            return HandRank.THREE_OF_A_KIND, [three_rank] + kickers
        
        # 투페어
        pairs = [rank for rank, count in rank_counts.items() if count == 2]
        if len(pairs) == 2:
            pairs.sort(reverse=True)
            kicker = [rank for rank, count in rank_counts.items() if count == 1][0]
            return HandRank.TWO_PAIR, pairs + [kicker]
        
        # 원페어
        if len(pairs) == 1:
            pair_rank = pairs[0]
            kickers = sorted([rank for rank, count in rank_counts.items() if count == 1], reverse=True)
            return HandRank.ONE_PAIR, [pair_rank] + kickers
        
        # 하이카드
        return HandRank.HIGH_CARD, sorted_ranks
    
    def _is_straight(self, ranks: List[int]) -> Tuple[bool, int]:
        """스트레이트 판정 (A-5 스트레이트 포함)"""
        sorted_ranks = sorted(set(ranks))
        
        # 일반 스트레이트 체크
        if len(sorted_ranks) == 5:
            if sorted_ranks[-1] - sorted_ranks[0] == 4:
                return True, sorted_ranks[-1]
        
        # A-5 스트레이트 체크 (wheel)
        if sorted_ranks == [0, 1, 2, 3, 12]:  # 2, 3, 4, 5, A
            return True, 3  # 5가 하이카드
        
        return False, 0
    
    def _is_flush(self, suits: List[Suit]) -> bool:
        """플러시 판정"""
        return len(set(suits)) == 1
    
    def _get_rank_counts(self, ranks: List[int]) -> Dict[int, int]:
        """랭크별 개수 세기"""
        rank_counts = {}
        for rank in ranks:
            rank_counts[rank] = rank_counts.get(rank, 0) + 1
        return rank_counts
    
    def _is_better_hand(self, rank1: HandRank, kickers1: List[int], 
                       rank2: HandRank, kickers2: List[int]) -> bool:
        """핸드1이 핸드2보다 좋은지 비교"""
        if rank1.value != rank2.value:
            return rank1.value > rank2.value
        
        # 같은 랭크면 키커 비교
        for k1, k2 in zip(kickers1, kickers2):
            if k1 != k2:
                return k1 > k2
        
        return False  # 완전히 같음
    
    def _describe_hand(self, hand_rank: HandRank, kickers: List[int]) -> str:
        """핸드 설명 생성"""
        rank_names = {v: k for k, v in Card.RANK_VALUES.items()}
        
        if hand_rank == HandRank.ROYAL_FLUSH:
            return "로얄 플러시"
        elif hand_rank == HandRank.STRAIGHT_FLUSH:
            high_card = rank_names[kickers[0]]
            return f"{high_card} 하이 스트레이트 플러시"
        elif hand_rank == HandRank.FOUR_OF_A_KIND:
            four_rank = rank_names[kickers[0]]
            return f"{four_rank} 포카드"
        elif hand_rank == HandRank.FULL_HOUSE:
            three_rank = rank_names[kickers[0]]
            pair_rank = rank_names[kickers[1]]
            return f"{three_rank} 풀하우스 ({pair_rank}s)"
        elif hand_rank == HandRank.FLUSH:
            high_card = rank_names[kickers[0]]
            return f"{high_card} 하이 플러시"
        elif hand_rank == HandRank.STRAIGHT:
            high_card = rank_names[kickers[0]]
            return f"{high_card} 하이 스트레이트"
        elif hand_rank == HandRank.THREE_OF_A_KIND:
            three_rank = rank_names[kickers[0]]
            return f"{three_rank} 트리플"
        elif hand_rank == HandRank.TWO_PAIR:
            high_pair = rank_names[kickers[0]]
            low_pair = rank_names[kickers[1]]
            return f"{high_pair}s와 {low_pair}s 투페어"
        elif hand_rank == HandRank.ONE_PAIR:
            pair_rank = rank_names[kickers[0]]
            return f"{pair_rank} 원페어"
        else:
            high_card = rank_names[kickers[0]]
            return f"{high_card} 하이카드"


if __name__ == "__main__":
    # 간단한 테스트
    engine = PokerEngine()
    
    # 테스트 케이스들
    test_cases = [
        "aks",    # AKs
        "AKo",    # AKo  
        "aa",     # AA
        "77",     # 77
        "as kh",  # 구체적인 카드들
        "AKS",    # 대문자
        "ako",    # 소문자
    ]
    
    print("=== 포커 엔진 파싱 테스트 ===")
    for test in test_cases:
        result = engine.parse_hand(test)
        print(f"\n입력: '{test}'")
        print(f"결과: {result.get('success')}")
        if result.get('success'):
            print(f"타입: {result.get('type')}")
            print(f"조합 수: {result.get('combo_count', len(result.get('cards', [])))}")
            if result.get('description'):
                print(f"설명: {result.get('description')}")
    
    # HandEvaluator 테스트
    print("\n\n=== 핸드 평가기 테스트 ===")
    evaluator = HandEvaluator()
    
    # 프리플롭 테스트
    print("--- 프리플롭 테스트 ---")
    preflop_tests = [
        ([Card('A', 's'), Card('A', 'h')], "AA"),  # Premium
        ([Card('7', 'c'), Card('2', 'd')], "72o"), # Weak
        ([Card('A', 's'), Card('K', 'h')], "AKo"), # Strong
        ([Card('A', 's'), Card('K', 's')], "AKs"), # Premium
    ]
    
    for hole_cards, expected in preflop_tests:
        result = evaluator.evaluate_preflop(hole_cards)
        print(f"{expected}: {result['category']} (강도: {result['strength']})")
    
    # 플롭 테스트
    print("\n--- 플롭 테스트 ---")
    hole_cards = [Card('A', 's'), Card('K', 'h')]
    flop_tests = [
        ([Card('A', 'c'), Card('7', 's'), Card('2', 'd')], "원페어"),
        ([Card('Q', 'd'), Card('J', 'c'), Card('T', 's')], "스트레이트"),
        ([Card('A', 's'), Card('A', 'c'), Card('A', 'd')], "트리플"),
    ]
    
    for board, expected in flop_tests:
        result = evaluator.evaluate_flop(hole_cards, board)
        print(f"{expected} 예상: {result['best_hand']}")
    
    # 턴 테스트 (조합 최적화)
    print("\n--- 턴 테스트 (조합 최적화) ---")
    hole_cards = [Card('A', 's'), Card('K', 'h')]
    board = [Card('A', 'c'), Card('A', 'h'), Card('A', 'd'), Card('K', 's')]
    turn_result = evaluator.evaluate_turn(hole_cards, board)
    print(f"포카드 기대: {turn_result['best_hand']}")
    print(f"사용된 카드: {turn_result['best_five_cards']}")
    
    # 리버 테스트 (7장 중 최고 조합)
    print("\n--- 리버 테스트 (7장 중 최고 조합) ---")
    board = [Card('A', 'c'), Card('A', 'h'), Card('A', 'd'), Card('K', 's'), Card('2', 'c')]
    river_result = evaluator.evaluate_river(hole_cards, board)
    print(f"포카드 기대: {river_result['best_hand']}")
    print(f"사용된 카드: {river_result['best_five_cards']}")
    
    # 스트레이트 테스트 (A-5 wheel 포함)
    print("\n--- 스트레이트 테스트 ---")
    hole_cards_wheel = [Card('A', 's'), Card('2', 'h')]
    board_wheel = [Card('3', 'c'), Card('4', 's'), Card('5', 'd')]
    wheel_result = evaluator.evaluate_flop(hole_cards_wheel, board_wheel)
    print(f"A-5 스트레이트: {wheel_result['best_hand']}")
    
    # 플러시 vs 스트레이트 테스트
    print("\n--- 플러시 vs 스트레이트 ---")
    hole_cards_flush = [Card('A', 's'), Card('K', 's')]
    board_flush = [Card('Q', 's'), Card('J', 's'), Card('T', 's')]
    flush_result = evaluator.evaluate_flop(hole_cards_flush, board_flush)
    print(f"로얄 플러시: {flush_result['best_hand']}")
    print(f"핸드 랭크 값: {flush_result['hand_rank_value']}")
