#!/usr/bin/env python3
"""
고급 포커 전략 분석 엔진
프로 포커 플레이어들이 사용하는 고급 개념들을 구현
- 레인지 기반 사고
- 블러프 캐치 분석
- 보드 텍스처 분석
- 베팅 패턴 분석
- 멀티웨이 팟 전략
"""

from typing import Dict, List, Optional, Tuple, Set
from enum import Enum
from poker_engine import Card, Position, Street, HandRank
from strategy_engine import StrategyEngine
import itertools
from collections import Counter

class PlayerType(Enum):
    """플레이어 타입"""
    TAG = "tight_aggressive"      # 타이트 어그레시브
    LAG = "loose_aggressive"      # 루즈 어그레시브
    NIT = "nit"                   # 극도로 타이트
    FISH = "fish"                 # 루즈 패시브
    UNKNOWN = "unknown"           # 불명

class DrawType(Enum):
    """드로우 타입"""
    FLUSH_DRAW = "flush_draw"           # 플러시 드로우
    STRAIGHT_DRAW = "straight_draw"     # 스트레이트 드로우
    GUTSHOT = "gutshot"                 # 거트샷
    COMBO_DRAW = "combo_draw"           # 콤보 드로우
    NONE = "none"                       # 드로우 없음

class AdvancedStrategy:
    """고급 포커 전략 분석 엔진"""
    
    # 플레이어 타입별 특성 (PDF 기반)
    PLAYER_TYPE_STATS = {
        PlayerType.TAG: {
            "vpip": 18,              # 프리플롭 참여율
            "pfr": 15,               # 프리플롭 레이즈율
            "3bet": 3.5,             # 3베팅율
            "cbet": 70,              # C-베팅율
            "fold_to_3bet": 80,      # 3베팅에 폴드율
            "bluff_frequency": 20,   # 블러프 빈도
            "aggression": 2.5,       # 어그레션 팩터
            "description": "밸류 헤비, 블러프 적음, 타이트한 레인지"
        },
        PlayerType.LAG: {
            "vpip": 28,
            "pfr": 22,
            "3bet": 8.5,
            "cbet": 80,
            "fold_to_3bet": 60,
            "bluff_frequency": 40,
            "aggression": 3.5,
            "description": "와이드 레인지, 블러프 많음, 어그레시브"
        },
        PlayerType.NIT: {
            "vpip": 12,
            "pfr": 10,
            "3bet": 2.0,
            "cbet": 50,
            "fold_to_3bet": 90,
            "bluff_frequency": 10,
            "aggression": 1.5,
            "description": "극도로 타이트, 프리미엄만 플레이"
        },
        PlayerType.FISH: {
            "vpip": 35,
            "pfr": 8,
            "3bet": 2.5,
            "cbet": 40,
            "fold_to_3bet": 40,
            "bluff_frequency": 15,
            "aggression": 0.8,
            "description": "루즈-패시브, 콜링 스테이션"
        }
    }
    
    # 포지션별 오픈 레인지 (간단화된 버전)
    OPENING_RANGES = {
        Position.UTG: ["AA", "KK", "QQ", "JJ", "TT", "99", "AKs", "AKo", "AQs", "AJs", "KQs"],
        Position.MP: ["AA", "KK", "QQ", "JJ", "TT", "99", "88", "AKs", "AKo", "AQs", "AQo", "AJs", "AJo", "KQs", "KQo", "KJs"],
        Position.CO: ["AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66", "AKs", "AKo", "AQs", "AQo", "AJs", "AJo", "ATs", "KQs", "KQo", "KJs", "KJo", "QJs"],
        Position.BTN: ["AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66", "55", "44", "33", "22", "AKs", "AKo", "AQs", "AQo", "AJs", "AJo", "ATs", "ATo", "A9s", "A8s", "A7s", "A6s", "A5s", "KQs", "KQo", "KJs", "KJo", "KTs", "QJs", "QJo", "QTs", "JTs"]
    }
    
    def __init__(self):
        """고급 전략 엔진 초기화"""
        self.strategy_engine = StrategyEngine()
    
    def estimate_opponent_range(self, position: str, action_sequence: List[str], 
                              board: List[Card], betting_pattern: Dict) -> Dict:
        """
        상대방 레인지 추정
        포지션 + 액션 시퀀스 + 베팅 패턴으로 레인지 좁히기
        """
        try:
            pos_enum = Position(position)
        except ValueError:
            return {"error": f"잘못된 포지션: {position}"}
        
        # 초기 레인지 (포지션 기반)
        initial_range = self.OPENING_RANGES.get(pos_enum, [])
        
        # 액션 시퀀스 분석
        range_after_actions = self._narrow_range_by_actions(initial_range, action_sequence)
        
        # 베팅 패턴으로 추가 필터링
        final_range = self._narrow_range_by_betting(range_after_actions, betting_pattern)
        
        # 보드와의 상호작용 고려
        board_interaction = self._analyze_range_board_interaction(final_range, board)
        
        # 레인지 강도 분석
        range_strength = self._calculate_range_strength(final_range)
        
        return {
            "estimated_range": final_range,
            "range_size": len(final_range),
            "range_strength": range_strength,
            "board_interaction": board_interaction,
            "confidence": self._calculate_range_confidence(action_sequence, betting_pattern),
            "key_insights": [
                f"{position}에서 {len(final_range)}개 핸드 조합",
                f"레인지 강도: {range_strength['category']}",
                f"보드 히트율: {board_interaction['hit_percentage']:.1%}"
            ]
        }
    
    def analyze_bluff_catch_spot(self, my_hand_strength: str, board: List[Card],
                               opponent_range: Dict, pot_size: float, bet_size: float,
                               opponent_type: str = "UNKNOWN") -> Dict:
        """
        블러프 캐치 상황 분석
        MDF 계산 및 블러프 캐처 적합성 판단
        """
        # MDF (Minimum Defense Frequency) 계산
        mdf = self._calculate_mdf(pot_size, bet_size)
        
        # 상대방 블러프 빈도 추정
        try:
            player_type = PlayerType(opponent_type.lower())
            bluff_frequency = self.PLAYER_TYPE_STATS[player_type]["bluff_frequency"] / 100
        except (ValueError, KeyError):
            bluff_frequency = 0.25  # 기본값 25%
        
        # 내 핸드가 블러프 캐처로 적합한지 판단
        is_good_bluff_catcher = self._is_good_bluff_catcher(my_hand_strength, board)
        
        # 팟 오즈 계산
        pot_odds = bet_size / (pot_size + bet_size)
        
        # 블러프 캐치 권장 여부
        should_bluff_catch = (
            bluff_frequency > pot_odds and
            is_good_bluff_catcher["suitable"] and
            mdf["defense_needed"]
        )
        
        # 상대방 밸류 레인지 vs 블러프 레인지 추정
        value_vs_bluff = self._estimate_value_vs_bluff_ratio(opponent_range, board, opponent_type)
        
        return {
            "mdf_analysis": mdf,
            "opponent_bluff_frequency": f"{bluff_frequency:.1%}",
            "pot_odds_requirement": f"{pot_odds:.1%}",
            "is_good_bluff_catcher": is_good_bluff_catcher,
            "should_bluff_catch": should_bluff_catch,
            "value_vs_bluff_ratio": value_vs_bluff,
            "recommendation": self._get_bluff_catch_recommendation(should_bluff_catch, mdf, is_good_bluff_catcher),
            "key_concept": "상대 블러프 빈도 > 팟 오즈 → 블러프 캐치 수익적"
        }
    
    def analyze_board_texture(self, board: List[Card], analyze_draws: bool = True) -> Dict:
        """
        보드 텍스처 상세 분석
        드로우 가능성, 보드 연결성, 텍스처 타입 분석
        """
        if len(board) < 3:
            return {"error": "최소 3장의 보드카드가 필요합니다"}
        
        suits = [card.suit for card in board]
        ranks = [card.rank for card in board]
        rank_values = [Card.RANK_VALUES[rank] for rank in ranks]
        
        # 기본 보드 정보
        board_info = {
            "board_size": len(board),
            "suits": [suit.value for suit in suits],
            "ranks": ranks,
            "rank_values": rank_values
        }
        
        # 플러시 드로우 분석
        flush_analysis = self._analyze_flush_draws(suits)
        
        # 스트레이트 드로우 분석
        straight_analysis = self._analyze_straight_draws(rank_values) if analyze_draws else {}
        
        # 보드 연결성 점수 계산
        connectivity = self._calculate_board_connectivity(rank_values)
        
        # 보드 텍스처 타입 결정
        texture_analysis = self._determine_board_texture(flush_analysis, straight_analysis, connectivity)
        
        # 베팅 사이징 추천
        sizing_recommendation = self._get_texture_based_sizing(texture_analysis["type"])
        
        # 핸드 타입별 에퀴티 영향
        equity_impact = self._analyze_equity_impact(texture_analysis["type"])
        
        return {
            "board_info": board_info,
            "texture_type": texture_analysis["type"],
            "danger_level": texture_analysis["danger_level"],
            "connectivity_score": connectivity,
            "flush_analysis": flush_analysis,
            "straight_analysis": straight_analysis,
            "sizing_recommendation": sizing_recommendation,
            "equity_impact": equity_impact,
            "key_insights": [
                f"보드 타입: {texture_analysis['type']}",
                f"위험도: {texture_analysis['danger_level']}",
                f"연결성: {connectivity:.1f}/10",
                f"추천 사이징: {sizing_recommendation['description']}"
            ]
        }
    
    def analyze_betting_pattern(self, betting_history: List[Dict]) -> Dict:
        """
        베팅 패턴 분석 및 텔(tell) 감지
        C-bet 빈도, 베팅 사이즈 패턴, 어그레션 팩터 계산
        """
        if not betting_history:
            return {"error": "베팅 히스토리가 없습니다"}
        
        # 기본 통계 계산
        total_actions = len(betting_history)
        bet_actions = [action for action in betting_history if action.get("type") in ["bet", "raise"]]
        call_actions = [action for action in betting_history if action.get("type") == "call"]
        fold_actions = [action for action in betting_history if action.get("type") == "fold"]
        
        # 어그레션 팩터 계산: (베팅+레이즈) / 콜
        aggression_factor = len(bet_actions) / max(len(call_actions), 1)
        
        # C-bet 분석
        cbet_analysis = self._analyze_cbet_pattern(betting_history)
        
        # 베팅 사이즈 패턴 분석
        sizing_patterns = self._analyze_sizing_patterns(bet_actions)
        
        # 텔(tell) 감지
        tells = self._detect_betting_tells(betting_history, sizing_patterns)
        
        # 플레이어 타입 추정
        estimated_type = self._estimate_player_type_from_pattern(aggression_factor, cbet_analysis, sizing_patterns)
        
        return {
            "total_actions": total_actions,
            "aggression_factor": round(aggression_factor, 2),
            "cbet_analysis": cbet_analysis,
            "sizing_patterns": sizing_patterns,
            "detected_tells": tells,
            "estimated_player_type": estimated_type,
            "vpip_estimate": self._estimate_vpip(betting_history),
            "key_insights": [
                f"어그레션 팩터: {aggression_factor:.1f}",
                f"추정 플레이어 타입: {estimated_type}",
                f"C-bet 빈도: {cbet_analysis.get('frequency', 0):.1%}",
                f"평균 베팅 사이즈: {sizing_patterns.get('average_size', 0):.1f}x pot"
            ]
        }
    
    def get_multiway_strategy(self, num_players: int, position: str, 
                            hand: str, board: List[Card]) -> Dict:
        """
        멀티웨이 팟 전략 분석
        플레이어 수에 따른 전략 조정
        """
        if num_players < 2:
            return {"error": "최소 2명의 플레이어가 필요합니다"}
        
        # 기본 핸드 분석
        try:
            pos_enum = Position(position)
        except ValueError:
            return {"error": f"잘못된 포지션: {position}"}
        
        # 멀티웨이 조정 팩터들
        multiway_adjustments = self._calculate_multiway_adjustments(num_players)
        
        # 핸드 타입 분석
        hand_category = self._categorize_hand_for_multiway(hand)
        
        # 보드 텍스처 (제공된 경우)
        if board:
            board_analysis = self.analyze_board_texture(board)
            texture_impact = self._get_multiway_texture_impact(board_analysis["texture_type"], num_players)
        else:
            board_analysis = None
            texture_impact = {"impact": "neutral", "description": "프리플롭 상황"}
        
        # 포지션별 멀티웨이 전략
        positional_strategy = self._get_multiway_positional_strategy(pos_enum, num_players)
        
        # 최종 권장사항
        recommendation = self._synthesize_multiway_recommendation(
            hand_category, multiway_adjustments, positional_strategy, texture_impact
        )
        
        return {
            "num_players": num_players,
            "position": position,
            "hand_category": hand_category,
            "multiway_adjustments": multiway_adjustments,
            "positional_strategy": positional_strategy,
            "texture_impact": texture_impact,
            "recommendation": recommendation,
            "key_concepts": [
                "멀티웨이에서는 더 강한 핸드 필요",
                "블러프 빈도 감소, 밸류 베팅 증가",
                "드로우 가치 상승 (implied odds)",
                f"{num_players}명 팟에서 승률 요구사항 상승"
            ]
        }
    
    def calculate_outs_and_odds(self, my_cards: List[Card], board: List[Card], 
                              draw_type: str) -> Dict:
        """
        아웃츠와 확률 계산
        드로우별 정확한 아웃츠 및 확률 계산
        """
        all_cards = my_cards + board
        remaining_cards = 52 - len(all_cards)
        
        try:
            draw_enum = DrawType(draw_type.lower())
        except ValueError:
            return {"error": f"지원하지 않는 드로우 타입: {draw_type}"}
        
        # 드로우별 아웃츠 계산
        outs_info = self._calculate_specific_outs(my_cards, board, draw_enum)
        
        if outs_info["outs"] == 0:
            return {
                "draw_type": draw_type,
                "outs": 0,
                "odds": "드로우 없음",
                "recommendation": "현재 핸드 강도에 따라 플레이"
            }
        
        # 확률 계산
        outs = outs_info["outs"]
        
        # 현재 스트리트에 따른 확률
        streets_remaining = 5 - len(board)  # 5 = 리버까지의 총 카드 수
        
        if streets_remaining == 2:  # 플롭에서 리버까지
            # Rule of 4: 아웃츠 * 4 (대략값)
            percentage = min(outs * 4, 100)
            next_card_odds = outs / remaining_cards
        elif streets_remaining == 1:  # 턴에서 리버까지
            # Rule of 2: 아웃츠 * 2
            percentage = min(outs * 2, 100)
            next_card_odds = outs / remaining_cards
        else:  # 리버
            percentage = 0
            next_card_odds = 0
        
        # 팟 오즈와 비교를 위한 필요 오즈
        if next_card_odds > 0:
            required_pot_odds = (1 / next_card_odds) - 1
        else:
            required_pot_odds = float('inf')
        
        return {
            "draw_type": draw_type,
            "outs": outs,
            "outs_detail": outs_info.get("detail", ""),
            "percentage_to_complete": f"{percentage:.1f}%",
            "next_card_odds": f"{next_card_odds:.1%}" if next_card_odds > 0 else "0%",
            "required_pot_odds": f"{required_pot_odds:.1f}:1" if required_pot_odds != float('inf') else "무한대",
            "streets_remaining": streets_remaining,
            "recommendation": self._get_draw_recommendation(outs, percentage, required_pot_odds)
        }
    
    # 헬퍼 메서드들
    def _narrow_range_by_actions(self, initial_range: List[str], actions: List[str]) -> List[str]:
        """액션 시퀀스로 레인지 좁히기"""
        current_range = initial_range.copy()
        
        for action in actions:
            if action.lower() == "raise":
                # 레이즈는 레인지를 타이트하게 만듦
                current_range = [hand for hand in current_range 
                               if self._is_raising_hand(hand)]
            elif action.lower() == "call":
                # 콜은 스펙큘레이티브 핸드 추가 가능
                pass  # 레인지 유지
            elif action.lower() == "fold":
                # 폴드는 약한 핸드 제거
                current_range = [hand for hand in current_range 
                               if not self._is_weak_hand(hand)]
        
        return current_range
    
    def _narrow_range_by_betting(self, range_list: List[str], betting_pattern: Dict) -> List[str]:
        """베팅 패턴으로 레인지 필터링"""
        if not betting_pattern:
            return range_list
        
        # 베팅 사이즈에 따른 필터링
        bet_size = betting_pattern.get("size", 0)
        if bet_size > 0.75:  # 큰 베팅
            # 밸류 헤비한 레인지
            return [hand for hand in range_list if self._is_value_hand(hand)]
        elif bet_size < 0.33:  # 작은 베팅
            # 와이드한 레인지 (블러프 포함)
            return range_list
        else:
            # 밸런스된 레인지
            return range_list
    
    def _analyze_range_board_interaction(self, hand_range: List[str], board: List[Card]) -> Dict:
        """레인지와 보드의 상호작용 분석"""
        if not board:
            return {"hit_percentage": 0, "analysis": "프리플롭 상황"}
        
        # 간단한 히트율 계산 (실제로는 더 복잡함)
        hit_count = 0
        for hand in hand_range:
            if self._hand_hits_board(hand, board):
                hit_count += 1
        
        hit_percentage = hit_count / len(hand_range) if hand_range else 0
        
        return {
            "hit_percentage": hit_percentage,
            "hits": hit_count,
            "total_combos": len(hand_range),
            "analysis": f"레인지의 {hit_percentage:.1%}가 보드와 연결됨"
        }
    
    def _calculate_range_strength(self, hand_range: List[str]) -> Dict:
        """레인지 강도 계산"""
        if not hand_range:
            return {"category": "empty", "score": 0}
        
        # 핸드 그룹별 카운트
        premium_count = sum(1 for hand in hand_range if hand in ["AA", "KK", "QQ", "AKs", "AKo"])
        strong_count = sum(1 for hand in hand_range if hand in ["JJ", "TT", "AQs", "AQo", "AJs", "KQs"])
        
        premium_ratio = premium_count / len(hand_range)
        strong_ratio = (premium_count + strong_count) / len(hand_range)
        
        if premium_ratio > 0.3:
            category = "premium_heavy"
        elif strong_ratio > 0.5:
            category = "strong"
        else:
            category = "balanced"
        
        return {
            "category": category,
            "premium_ratio": premium_ratio,
            "strong_ratio": strong_ratio,
            "total_combos": len(hand_range)
        }
    
    def _calculate_range_confidence(self, actions: List[str], betting: Dict) -> str:
        """레인지 추정 신뢰도 계산"""
        confidence_score = 0
        
        # 액션 수가 많을수록 신뢰도 증가
        confidence_score += min(len(actions) * 20, 60)
        
        # 베팅 정보가 있으면 신뢰도 증가
        if betting:
            confidence_score += 20
        
        if confidence_score >= 70:
            return "높음"
        elif confidence_score >= 40:
            return "중간"
        else:
            return "낮음"
    
    def _calculate_mdf(self, pot_size: float, bet_size: float) -> Dict:
        """최소 방어 빈도 계산"""
        total_pot = pot_size + bet_size
        mdf = pot_size / total_pot
        fold_frequency = 1 - mdf
        
        return {
            "mdf_percentage": f"{mdf:.1%}",
            "fold_frequency": f"{fold_frequency:.1%}",
            "defense_needed": mdf > 0.5,  # 50% 이상 방어 필요시 True
            "explanation": f"최소 {mdf:.1%} 방어해야 상대 블러프가 무익함"
        }
    
    def _is_good_bluff_catcher(self, hand_strength: str, board: List[Card]) -> Dict:
        """블러프 캐처로서의 적합성 판단"""
        # 블러프 캐처의 조건:
        # 1. 중간 정도의 핸드 (너무 강하지도 약하지도 않음)
        # 2. 상대방이 블러프할 수 있는 상황
        # 3. 개선 가능성이 낮음 (리버에서)
        
        suitable = hand_strength in ["medium", "weak"] and len(board) == 5
        
        reasons = []
        if hand_strength == "premium":
            reasons.append("너무 강한 핸드 - 밸류 베팅 대상")
            suitable = False
        elif hand_strength == "weak" and len(board) < 5:
            reasons.append("개선 가능성 있음 - 아직 블러프 캐치 시점 아님")
            suitable = False
        elif len(board) == 5:
            reasons.append("리버에서 최종 결정")
        
        return {
            "suitable": suitable,
            "reasons": reasons,
            "hand_strength": hand_strength,
            "board_complete": len(board) == 5
        }
    
    def _estimate_value_vs_bluff_ratio(self, opponent_range: Dict, board: List[Card], opponent_type: str) -> Dict:
        """상대방 밸류 vs 블러프 비율 추정"""
        try:
            player_type = PlayerType(opponent_type.lower())
            bluff_freq = self.PLAYER_TYPE_STATS[player_type]["bluff_frequency"]
        except (ValueError, KeyError):
            bluff_freq = 25  # 기본값
        
        value_ratio = 100 - bluff_freq
        
        return {
            "value_percentage": f"{value_ratio}%",
            "bluff_percentage": f"{bluff_freq}%",
            "ratio": f"{value_ratio}:{bluff_freq}",
            "player_type": opponent_type
        }
    
    def _get_bluff_catch_recommendation(self, should_catch: bool, mdf: Dict, catcher_info: Dict) -> Dict:
        """블러프 캐치 권장사항"""
        if should_catch and catcher_info["suitable"]:
            action = "콜 (블러프 캐치)"
            reasoning = "팟 오즈 유리 + 좋은 블러프 캐처 + MDF 요구사항 충족"
        elif not catcher_info["suitable"]:
            action = "상황에 따라"
            reasoning = "블러프 캐처로 부적합한 핸드"
        else:
            action = "폴드"
            reasoning = "팟 오즈 불리 또는 상대 블러프 빈도 낮음"
        
        return {
            "action": action,
            "reasoning": reasoning,
            "mdf_requirement": mdf["mdf_percentage"]
        }
    
    def _analyze_flush_draws(self, suits: List) -> Dict:
        """플러시 드로우 분석"""
        suit_counts = Counter(suits)
        max_suit_count = max(suit_counts.values()) if suit_counts else 0
        
        if max_suit_count >= 3:
            flush_draw_possible = True
            if max_suit_count == 3:
                remaining_for_flush = 2
            elif max_suit_count == 4:
                remaining_for_flush = 1
            else:
                remaining_for_flush = 0
        else:
            flush_draw_possible = False
            remaining_for_flush = 3 - max_suit_count
        
        return {
            "possible": flush_draw_possible,
            "max_suit_count": max_suit_count,
            "remaining_for_flush": remaining_for_flush,
            "danger_level": "high" if max_suit_count >= 3 else "low"
        }
    
    def _analyze_straight_draws(self, rank_values: List[int]) -> Dict:
        """스트레이트 드로우 분석"""
        unique_ranks = sorted(set(rank_values))
        
        # 연속된 카드 찾기
        max_consecutive = 1
        current_consecutive = 1
        
        for i in range(1, len(unique_ranks)):
            if unique_ranks[i] == unique_ranks[i-1] + 1:
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 1
        
        # A-2-3-4-5 스트레이트도 체크
        if set([0, 1, 2, 3]).issubset(set(rank_values)) or set([0, 1, 2, 12]).issubset(set(rank_values)):
            max_consecutive = max(max_consecutive, 4)
        
        straight_draw_possible = max_consecutive >= 3
        
        return {
            "possible": straight_draw_possible,
            "max_consecutive": max_consecutive,
            "danger_level": "high" if max_consecutive >= 4 else "medium" if max_consecutive == 3 else "low"
        }
    
    def _calculate_board_connectivity(self, rank_values: List[int]) -> float:
        """보드 연결성 점수 계산 (0-10)"""
        if len(rank_values) < 3:
            return 0.0
        
        unique_ranks = sorted(set(rank_values))
        connectivity_score = 0
        
        # 연속된 랭크들 점수
        for i in range(len(unique_ranks) - 1):
            gap = unique_ranks[i+1] - unique_ranks[i]
            if gap == 1:
                connectivity_score += 3  # 연속
            elif gap == 2:
                connectivity_score += 2  # 1칸 간격
            elif gap == 3:
                connectivity_score += 1  # 2칸 간격
        
        # 페어/트립 보정
        rank_counts = Counter(rank_values)
        for count in rank_counts.values():
            if count >= 2:
                connectivity_score += count  # 페어/트립은 연결성 높임
        
        return min(connectivity_score, 10) / 10 * 10  # 0-10 스케일
    
    def _determine_board_texture(self, flush_analysis: Dict, straight_analysis: Dict, connectivity: float) -> Dict:
        """보드 텍스처 타입 결정"""
        if (flush_analysis.get("danger_level") == "high" or 
            straight_analysis.get("danger_level") == "high" or 
            connectivity >= 7):
            texture_type = "wet"
            danger_level = "high"
        elif (flush_analysis.get("possible") or 
              straight_analysis.get("possible") or 
              connectivity >= 4):
            texture_type = "coordinated"
            danger_level = "medium"
        else:
            texture_type = "dry"
            danger_level = "low"
        
        return {
            "type": texture_type,
            "danger_level": danger_level
        }
    
    def _get_texture_based_sizing(self, texture_type: str) -> Dict:
        """텍스처 기반 베팅 사이징 추천"""
        sizing_map = {
            "dry": {"size": 0.5, "description": "1/2 pot - 드라이 보드에서 안정적 사이징"},
            "coordinated": {"size": 0.67, "description": "2/3 pot - 보호 베팅 필요"},
            "wet": {"size": 0.75, "description": "3/4 pot - 강한 보호 베팅"}
        }
        
        return sizing_map.get(texture_type, {"size": 0.5, "description": "기본 사이징"})
    
    def _analyze_equity_impact(self, texture_type: str) -> Dict:
        """텍스처별 에퀴티 영향 분석"""
        impact_map = {
            "dry": {
                "made_hands": "안정적 에퀴티",
                "draws": "제한적 가치",
                "bluffs": "어려움"
            },
            "coordinated": {
                "made_hands": "변동성 있는 에퀴티",
                "draws": "중간 가치",
                "bluffs": "가능"
            },
            "wet": {
                "made_hands": "불안정한 에퀴티",
                "draws": "높은 가치",
                "bluffs": "좋은 기회"
            }
        }
        
        return impact_map.get(texture_type, {})
    
    def _analyze_cbet_pattern(self, betting_history: List[Dict]) -> Dict:
        """C-bet 패턴 분석"""
        cbet_spots = 0
        actual_cbets = 0
        
        for i, action in enumerate(betting_history):
            if (action.get("street") == "FLOP" and 
                action.get("position") == "aggressor" and
                i > 0):  # 프리플롭 레이저가 플롭에서
                cbet_spots += 1
                if action.get("type") == "bet":
                    actual_cbets += 1
        
        cbet_frequency = actual_cbets / cbet_spots if cbet_spots > 0 else 0
        
        return {
            "frequency": cbet_frequency,
            "spots": cbet_spots,
            "actual_cbets": actual_cbets,
            "description": f"{cbet_frequency:.1%} C-bet 빈도"
        }
    
    def _analyze_sizing_patterns(self, bet_actions: List[Dict]) -> Dict:
        """베팅 사이징 패턴 분석"""
        if not bet_actions:
            return {"average_size": 0, "pattern": "no_bets"}
        
        sizes = [action.get("size", 0) for action in bet_actions if action.get("size", 0) > 0]
        
        if sizes:
            avg_size = sum(sizes) / len(sizes)
            size_variance = sum((x - avg_size) ** 2 for x in sizes) / len(sizes)
            
            if size_variance < 0.1:
                pattern = "consistent"
            else:
                pattern = "varied"
        else:
            avg_size = 0
            pattern = "no_sizing_data"
        
        return {
            "average_size": avg_size,
            "pattern": pattern,
            "size_count": len(sizes)
        }
    
    def _detect_betting_tells(self, betting_history: List[Dict], sizing_patterns: Dict) -> List[str]:
        """베팅 텔(tell) 감지"""
        tells = []
        
        # 사이징 텔
        avg_size = sizing_patterns.get("average_size", 0)
        if avg_size > 1.0:
            tells.append("큰 베팅 선호 - 강한 핸드 또는 과도한 블러프")
        elif avg_size < 0.3:
            tells.append("작은 베팅 선호 - 조심스러운 플레이")
        
        # 패턴 텔
        if sizing_patterns.get("pattern") == "consistent":
            tells.append("일관된 사이징 - 예측 가능한 플레이어")
        
        return tells
    
    def _estimate_player_type_from_pattern(self, aggression: float, cbet: Dict, sizing: Dict) -> str:
        """베팅 패턴으로 플레이어 타입 추정"""
        cbet_freq = cbet.get("frequency", 0)
        avg_size = sizing.get("average_size", 0)
        
        if aggression > 3 and cbet_freq > 0.7:
            return "LAG"
        elif aggression < 1.5 and cbet_freq < 0.5:
            return "NIT"
        elif 1.5 <= aggression <= 3 and 0.5 <= cbet_freq <= 0.7:
            return "TAG"
        else:
            return "FISH"
    
    def _estimate_vpip(self, betting_history: List[Dict]) -> float:
        """VPIP 추정 (간단한 버전)"""
        preflop_actions = [action for action in betting_history if action.get("street") == "PREFLOP"]
        voluntary_actions = [action for action in preflop_actions 
                           if action.get("type") in ["call", "raise", "bet"]]
        
        return len(voluntary_actions) / max(len(preflop_actions), 1)
    
    def _calculate_multiway_adjustments(self, num_players: int) -> Dict:
        """멀티웨이 조정 팩터들"""
        # 플레이어 수에 따른 조정
        tightness_factor = 1 + (num_players - 2) * 0.2  # 플레이어 많을수록 타이트하게
        bluff_reduction = (num_players - 2) * 0.1  # 블러프 빈도 감소
        value_threshold = 1 + (num_players - 2) * 0.15  # 밸류 베팅 임계값 상승
        
        return {
            "tightness_factor": tightness_factor,
            "bluff_reduction": bluff_reduction,
            "value_threshold": value_threshold,
            "recommended_vpip_reduction": f"{(num_players - 2) * 5}% 감소"
        }
    
    def _categorize_hand_for_multiway(self, hand: str) -> Dict:
        """멀티웨이용 핸드 카테고리 분석"""
        hand_upper = hand.upper()
        
        # 멀티웨이에서의 핸드 가치
        if hand_upper in ["AA", "KK", "QQ"]:
            category = "premium"
            multiway_value = "excellent"
        elif hand_upper in ["JJ", "TT", "99", "AKs", "AKo"]:
            category = "strong"
            multiway_value = "good"
        elif "s" in hand_upper and any(rank in hand_upper for rank in ["A", "K", "Q", "J", "T"]):
            category = "suited_connector"
            multiway_value = "speculative"
        elif hand_upper in ["88", "77", "66", "55", "44", "33", "22"]:
            category = "small_pair"
            multiway_value = "set_mining"
        else:
            category = "marginal"
            multiway_value = "poor"
        
        return {
            "category": category,
            "multiway_value": multiway_value,
            "hand": hand_upper
        }
    
    def _get_multiway_texture_impact(self, texture_type: str, num_players: int) -> Dict:
        """멀티웨이에서 텍스처 영향"""
        if texture_type == "wet":
            return {
                "impact": "high",
                "description": f"{num_players}명 팟에서 웨트 보드는 매우 위험"
            }
        elif texture_type == "coordinated":
            return {
                "impact": "medium",
                "description": f"연결된 보드에서 {num_players}명이 다양한 드로우 보유 가능"
            }
        else:
            return {
                "impact": "low",
                "description": "드라이 보드는 멀티웨이에서 상대적으로 안전"
            }
    
    def _get_multiway_positional_strategy(self, position: Position, num_players: int) -> Dict:
        """멀티웨이 포지션별 전략"""
        if position == Position.UTG:
            return {
                "strategy": "very_tight",
                "description": f"{num_players}명 팟에서 UTG는 극도로 타이트하게"
            }
        elif position == Position.BTN:
            return {
                "strategy": "selective_aggressive",
                "description": f"버튼에서도 {num_players}명 상대로는 선별적 어그레시브"
            }
        else:
            return {
                "strategy": "tight",
                "description": f"중간 포지션에서 {num_players}명 상대로 타이트하게"
            }
    
    def _synthesize_multiway_recommendation(self, hand_cat: Dict, adjustments: Dict, 
                                          position: Dict, texture: Dict) -> Dict:
        """멀티웨이 종합 권장사항"""
        hand_value = hand_cat["multiway_value"]
        
        if hand_value == "excellent":
            action = "어그레시브 플레이"
            reasoning = "프리미엄 핸드는 멀티웨이에서도 강함"
        elif hand_value == "good":
            action = "밸류 베팅"
            reasoning = "강한 핸드로 밸류 추출"
        elif hand_value == "speculative":
            action = "implied odds 고려 콜"
            reasoning = "멀티웨이에서 스펙큘레이티브 핸드의 가치 상승"
        elif hand_value == "set_mining":
            action = "셋 마이닝"
            reasoning = "작은 페어로 셋 노리기"
        else:
            action = "폴드"
            reasoning = "멀티웨이에서 마진널 핸드는 수익성 낮음"
        
        return {
            "action": action,
            "reasoning": reasoning,
            "confidence": "medium",
            "key_factor": f"{hand_cat['category']} 핸드의 멀티웨이 특성"
        }
    
    def _calculate_specific_outs(self, my_cards: List[Card], board: List[Card], draw_type: DrawType) -> Dict:
        """특정 드로우 타입의 아웃츠 계산"""
        all_cards = my_cards + board
        all_ranks = [Card.RANK_VALUES[card.rank] for card in all_cards]
        all_suits = [card.suit for card in all_cards]
        
        if draw_type == DrawType.FLUSH_DRAW:
            return self._calculate_flush_outs(all_suits)
        elif draw_type == DrawType.STRAIGHT_DRAW:
            return self._calculate_straight_outs(all_ranks)
        elif draw_type == DrawType.GUTSHOT:
            return self._calculate_gutshot_outs(all_ranks)
        elif draw_type == DrawType.COMBO_DRAW:
            flush_outs = self._calculate_flush_outs(all_suits)
            straight_outs = self._calculate_straight_outs(all_ranks)
            # 중복 제거 (대략적)
            total_outs = flush_outs["outs"] + straight_outs["outs"] - 2  # 중복 카드 제거
            return {"outs": total_outs, "detail": "플러시 + 스트레이트 콤보 드로우"}
        else:
            return {"outs": 0, "detail": "드로우 없음"}
    
    def _calculate_flush_outs(self, suits: List) -> Dict:
        """플러시 아웃츠 계산"""
        suit_counts = Counter(suits)
        max_suit = max(suit_counts, key=suit_counts.get) if suit_counts else None
        max_count = suit_counts[max_suit] if max_suit else 0
        
        if max_count == 4:
            return {"outs": 9, "detail": f"{max_suit.value} 플러시 드로우 (9 아웃츠)"}
        else:
            return {"outs": 0, "detail": "플러시 드로우 없음"}
    
    def _calculate_straight_outs(self, ranks: List[int]) -> Dict:
        """스트레이트 아웃츠 계산"""
        unique_ranks = sorted(set(ranks))
        
        # 간단한 구현: 4장 연속이면 8 아웃츠
        max_consecutive = self._find_max_consecutive(unique_ranks)
        
        if max_consecutive == 4:
            return {"outs": 8, "detail": "오픈엔드 스트레이트 드로우 (8 아웃츠)"}
        else:
            return {"outs": 0, "detail": "스트레이트 드로우 없음"}
    
    def _calculate_gutshot_outs(self, ranks: List[int]) -> Dict:
        """거트샷 아웃츠 계산"""
        # 간단한 구현
        return {"outs": 4, "detail": "거트샷 스트레이트 드로우 (4 아웃츠)"}
    
    def _find_max_consecutive(self, sorted_ranks: List[int]) -> int:
        """최대 연속 카드 수 찾기"""
        if not sorted_ranks:
            return 0
        
        max_consecutive = 1
        current_consecutive = 1
        
        for i in range(1, len(sorted_ranks)):
            if sorted_ranks[i] == sorted_ranks[i-1] + 1:
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 1
        
        return max_consecutive
    
    def _get_draw_recommendation(self, outs: int, percentage: float, required_odds: float) -> str:
        """드로우 상황 권장사항"""
        if outs >= 12:
            return "강한 드로우 - 어그레시브 플레이"
        elif outs >= 8:
            return "좋은 드로우 - 팟 오즈에 따라 콜/베팅"
        elif outs >= 4:
            return "약한 드로우 - 좋은 팟 오즈 필요"
        else:
            return "드로우 없음 - 현재 핸드 강도로 판단"
    
    # 추가 헬퍼 메서드들
    def _is_raising_hand(self, hand: str) -> bool:
        """레이즈할 만한 핸드인지 판단"""
        return hand in ["AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo", "AQs", "AQo"]
    
    def _is_weak_hand(self, hand: str) -> bool:
        """약한 핸드인지 판단"""
        return hand not in ["AA", "KK", "QQ", "JJ", "TT", "99", "88", "AKs", "AKo", "AQs", "AQo", "AJs", "KQs"]
    
    def _is_value_hand(self, hand: str) -> bool:
        """밸류 핸드인지 판단"""
        return hand in ["AA", "KK", "QQ", "JJ", "TT", "99", "AKs", "AKo", "AQs", "AJs", "KQs"]
    
    def _hand_hits_board(self, hand: str, board: List[Card]) -> bool:
        """핸드가 보드와 연결되는지 간단히 판단"""
        # 매우 간단한 구현 - 실제로는 더 복잡함
        hand_ranks = [hand[0], hand[1] if len(hand) > 1 else hand[0]]
        board_ranks = [card.rank for card in board]
        
        return any(rank in board_ranks for rank in hand_ranks)


if __name__ == "__main__":
    # 간단한 테스트
    advanced = AdvancedStrategy()
    
    print("=== 고급 전략 엔진 테스트 ===")
    
    # 보드 텍스처 분석 테스트
    print("\n--- 보드 텍스처 분석 ---")
    wet_board = [Card("9", "s"), Card("8", "s"), Card("7", "c")]
    texture_result = advanced.analyze_board_texture(wet_board)
    print(f"9♠8♠7♣ 보드: {texture_result['texture_type']} ({texture_result['danger_level']} 위험도)")
    
    # 블러프 캐치 분석 테스트
    print("\n--- 블러프 캐치 분석 ---")
    bluff_catch_result = advanced.analyze_bluff_catch_spot(
        "medium", wet_board, {}, 100, 75, "LAG"
    )
    print(f"블러프 캐치 권장: {bluff_catch_result['should_bluff_catch']}")
    print(f"MDF: {bluff_catch_result['mdf_analysis']['mdf_percentage']}")
    
    # 멀티웨이 전략 테스트
    print("\n--- 멀티웨이 전략 ---")
    multiway_result = advanced.get_multiway_strategy(4, "CO", "88", wet_board)
    print(f"4명 팟에서 88: {multiway_result['recommendation']['action']}")
    
    # 아웃츠 계산 테스트
    print("\n--- 아웃츠 계산 ---")
    hole_cards = [Card("A", "s"), Card("K", "s")]
    board_cards = [Card("Q", "s"), Card("J", "d"), Card("T", "c")]
    outs_result = advanced.calculate_outs_and_odds(hole_cards, board_cards, "straight_draw")
    print(f"AK vs QJT 보드 스트레이트 드로우: {outs_result['outs']} 아웃츠")
    if 'percentage_to_complete' in outs_result:
        print(f"확률: {outs_result['percentage_to_complete']}")
    else:
        print(f"상황: {outs_result.get('recommendation', '분석 불가')}")
    
    print("\n=== 테스트 완료 ===")
