#!/usr/bin/env python3
"""
전략적 의사결정 엔진 - 실전 포커 전략 기반
PDF 데이터에서 추출한 핵심 전략들을 기반으로 구현
"""

from typing import Dict, List, Optional, Tuple
from enum import Enum
from poker_engine import HandEvaluator, Card, Position, Street, HandRank

class ActionType(Enum):
    """액션 타입"""
    FOLD = "fold"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    CHECK = "check"

class BetType(Enum):
    """베팅 타입"""
    VALUE_BET = "value_bet"
    BLUFF = "bluff"
    PROTECTION = "protection"
    SEMI_BLUFF = "semi_bluff"

class BoardTexture(Enum):
    """보드 텍스처"""
    DRY = "dry"              # A72 rainbow
    WET = "wet"              # 9♠8♠7♣
    COORDINATED = "coordinated"  # T♠9♠8♣

class StrategyEngine:
    """전략적 의사결정 엔진"""
    
    # 베팅 사이징 매핑 (PDF 기반)
    BET_SIZING = {
        "small_bet": 0.33,      # 1/3 pot
        "medium_bet": 0.5,      # 1/2 pot  
        "large_bet": 0.67,      # 2/3 pot
        "three_quarter": 0.75,  # 3/4 pot
        "overbet": 1.0,         # full pot
        "small_overbet": 1.25,  # 1.25x pot
    }
    
    # 3베팅 사이징 (PDF 기반)
    THREBET_SIZING = {
        "in_position": 3.0,     # 3x
        "out_of_position": 3.5  # 3.5x
    }
    
    # 포지션별 어드밴티지 점수 (PDF 기반)
    POSITION_ADVANTAGE = {
        Position.UTG: 1,
        Position.MP: 2, 
        Position.CO: 4,
        Position.BTN: 5,
        Position.SB: 2,
        Position.BB: 3
    }
    
    # 포지션별 오픈 레인지 비율 (PDF 기반)
    OPENING_FREQUENCIES = {
        Position.UTG: 9.80,     # 가장 타이트
        Position.MP: 15.50,
        Position.CO: 22.17,     # 어그레시브
        Position.BTN: 35.44,    # 가장 와이드
        Position.SB: 28.00,
        Position.BB: 0.00       # BB는 오픈하지 않음
    }
    
    # 프리플롭 핸드 그룹 (PDF 기반)
    HAND_GROUPS = {
        "premium": ["AA", "KK", "QQ", "AKs", "AKo"],
        "strong": ["JJ", "TT", "AQs", "AQo", "AJs", "KQs"],
        "medium": ["99", "88", "AJo", "KQo", "ATs", "KJs", "QJs"],
        "speculative": ["77", "66", "55", "44", "33", "22", "A9s", "A8s", "A7s", "A6s", "A5s"],
        "weak": ["A9o", "A8o", "A7o", "K9s", "Q9s", "J9s", "T9s"]
    }
    
    def __init__(self):
        """전략 엔진 초기화"""
        self.hand_evaluator = HandEvaluator()
    
    def analyze_three_advantages(self, game_state: Dict) -> Dict:
        """
        3가지 어드밴티지 종합 분석 (PDF: "The Three Advantages")
        Card, Position, Skill 어드밴티지 분석
        """
        advantages = {
            "card_advantage": self._analyze_card_advantage(game_state),
            "position_advantage": self._analyze_position_advantage(game_state),
            "skill_advantage": self._analyze_skill_advantage(game_state)
        }
        
        # PDF: "Good players can use skill + positional advantage to overcome card advantage"
        combined_score = self._combine_advantages(advantages)
        
        return {
            "advantages": advantages,
            "combined_score": combined_score,
            "recommendation": self._get_advantage_recommendation(combined_score),
            "key_insight": "포지션과 스킬 어드밴티지로 카드 열세 극복 가능"
        }
    
    def calculate_pot_odds_decision(self, pot_size: float, bet_to_call: float, 
                                  estimated_equity: float) -> Dict:
        """
        팟 오즈 기반 의사결정
        팟 오즈와 승률 비교로 콜/폴드 결정
        """
        if bet_to_call <= 0:
            return {
                "pot_odds": "무료",
                "required_equity": 0,
                "decision": "콜",
                "explanation": "베팅이 없으므로 무조건 콜"
            }
        
        # 팟 오즈 계산
        pot_odds_ratio = pot_size / bet_to_call
        required_equity = bet_to_call / (pot_size + bet_to_call)
        
        # 의사결정
        if estimated_equity > required_equity:
            decision = "콜"
            edge = (estimated_equity - required_equity) * 100
            explanation = f"승률({estimated_equity:.1%})이 필요승률({required_equity:.1%})보다 {edge:.1f}%p 높음"
        else:
            decision = "폴드"
            deficit = (required_equity - estimated_equity) * 100
            explanation = f"승률({estimated_equity:.1%})이 필요승률({required_equity:.1%})보다 {deficit:.1f}%p 낮음"
        
        return {
            "pot_odds": f"{pot_odds_ratio:.1f}:1",
            "pot_odds_percentage": f"{required_equity:.1%}",
            "required_equity": required_equity,
            "estimated_equity": estimated_equity,
            "decision": decision,
            "explanation": explanation,
            "profitable": estimated_equity > required_equity
        }
    
    def get_optimal_bet_size(self, pot_size: float, action_type: str, 
                           hand_strength: str, board_texture: str = "dry") -> Dict:
        """
        최적 베팅 사이즈 추천 (PDF: 팟 사이즈 기준)
        1/3, 1/2, 2/3, 3/4, 1pot 사이즈 중 최적 선택
        """
        bet_size = 0
        sizing_name = ""
        reasoning = ""
        
        if action_type == "value_bet":
            if hand_strength == "premium":
                if board_texture == "dry":
                    bet_size = pot_size * self.BET_SIZING["large_bet"]  # 2/3 pot
                    sizing_name = "2/3 pot"
                    reasoning = "강한 핸드로 밸류 추출, 드라이 보드에서 안정적"
                else:  # wet/coordinated
                    bet_size = pot_size * self.BET_SIZING["three_quarter"]  # 3/4 pot
                    sizing_name = "3/4 pot"
                    reasoning = "강한 핸드 보호 및 밸류 추출"
            elif hand_strength == "strong":
                bet_size = pot_size * self.BET_SIZING["medium_bet"]  # 1/2 pot
                sizing_name = "1/2 pot"
                reasoning = "중간 강도 핸드로 적절한 밸류 추출"
            else:  # medium
                bet_size = pot_size * self.BET_SIZING["small_bet"]  # 1/3 pot
                sizing_name = "1/3 pot"
                reasoning = "약한 핸드로 작은 밸류 베팅"
                
        elif action_type == "bluff":
            if board_texture == "wet":
                bet_size = pot_size * self.BET_SIZING["large_bet"]  # 2/3 pot
                sizing_name = "2/3 pot"
                reasoning = "웨트 보드에서 강한 블러프로 폴드 에퀴티 확보"
            else:
                bet_size = pot_size * self.BET_SIZING["medium_bet"]  # 1/2 pot
                sizing_name = "1/2 pot"
                reasoning = "적당한 블러프 사이즈로 효율적인 폴드 유도"
                
        elif action_type == "protection":
            bet_size = pot_size * self.BET_SIZING["three_quarter"]  # 3/4 pot
            sizing_name = "3/4 pot"
            reasoning = "드로우 보호를 위한 큰 베팅"
            
        elif action_type == "semi_bluff":
            bet_size = pot_size * self.BET_SIZING["medium_bet"]  # 1/2 pot
            sizing_name = "1/2 pot"
            reasoning = "세미블러프로 폴드 에퀴티와 개선 가능성 활용"
        
        return {
            "bet_size": bet_size,
            "sizing_name": sizing_name,
            "sizing_ratio": bet_size / pot_size if pot_size > 0 else 0,
            "reasoning": reasoning,
            "pot_size": pot_size,
            "action_type": action_type
        }
    
    def analyze_3bet_situation(self, opponent_3bet_frequency: float,
                             my_hand: str, position: str, 
                             original_raise_size: float = 3.0) -> Dict:
        """
        3베팅 상황 분석 (PDF: Polarized vs Depolarized)
        상대방 3베팅 비율로 타입 판단하고 대응 전략 수립
        """
        # 상대방 3베팅 타입 분석
        if opponent_3bet_frequency <= 5.0:
            opponent_type = "Depolarized"
            description = "밸류 베팅만 하는 타이트한 3베터"
        elif opponent_3bet_frequency >= 8.0:
            opponent_type = "Polarized" 
            description = "밸류 베팅 + 블러프 조합하는 어그레시브한 3베터"
        else:
            opponent_type = "Balanced"
            description = "밸런스 잡힌 3베팅 전략"
        
        # 내 핸드 강도 분석
        hand_group = self._get_hand_group(my_hand)
        
        # 대응 전략 결정
        if hand_group == "premium":
            if opponent_type == "Depolarized":
                action = "4베팅 밸류"
                reasoning = "타이트한 상대지만 프리미엄 핸드로 밸류 4베팅"
            else:
                action = "4베팅 밸류"
                reasoning = "프리미엄 핸드로 확실한 밸류 4베팅"
        
        elif hand_group == "strong":
            if opponent_type == "Depolarized":
                action = "콜"
                reasoning = "타이트한 상대에게 강한 핸드로 콜링"
            else:
                action = "콜 또는 4베팅"
                reasoning = "상대 블러프 범위에 대응하여 콜 또는 4베팅 믹스"
        
        else:  # medium, speculative, weak
            if opponent_type == "Polarized":
                action = "블러프 4베팅 고려"
                reasoning = "상대 블러프 범위가 있으므로 블러프 4베팅 가능"
            else:
                action = "폴드"
                reasoning = "타이트한 상대에게 약한 핸드로 폴드"
        
        # 4베팅 사이징
        if "4베팅" in action:
            fourbet_size = original_raise_size * 2.5  # 표준 4베팅 사이징
        else:
            fourbet_size = 0
        
        return {
            "opponent_type": opponent_type,
            "opponent_description": description,
            "opponent_3bet_frequency": opponent_3bet_frequency,
            "my_hand_group": hand_group,
            "recommended_action": action,
            "reasoning": reasoning,
            "fourbet_size": fourbet_size,
            "key_concept": f"{opponent_type} 상대에 대한 적절한 대응"
        }
    
    def get_positional_strategy(self, position: str, hand: str, 
                              action_sequence: List[str]) -> Dict:
        """
        포지션별 전략 조정 (PDF: 포지션별 특성)
        포지션에 따른 플레이 스타일 조정
        """
        try:
            pos_enum = Position(position)
        except ValueError:
            return {"error": f"잘못된 포지션: {position}"}
        
        position_advantage = self.POSITION_ADVANTAGE[pos_enum]
        opening_frequency = self.OPENING_FREQUENCIES[pos_enum]
        hand_group = self._get_hand_group(hand)
        
        # 액션 시퀀스 분석
        action_before_me = len([a for a in action_sequence if a in ["raise", "call"]])
        
        # 포지션별 전략
        if pos_enum == Position.UTG:
            style = "tight_aggressive"
            if hand_group in ["premium", "strong"]:
                action = "오픈 레이즈"
                reasoning = "UTG에서 프리미엄/강한 핸드로 레이즈"
            else:
                action = "폴드"
                reasoning = "UTG에서 타이트하게 플레이"
                
        elif pos_enum == Position.BTN:
            style = "loose_aggressive"
            if action_before_me == 0:  # 모두 폴드
                if hand_group in ["premium", "strong", "medium", "speculative"]:
                    action = "오픈 레이즈"
                    reasoning = "버튼에서 포지션 어드밴티지 활용하여 와이드 오픈"
                else:
                    action = "오픈 레이즈"  # 버튼은 매우 와이드
                    reasoning = "버튼 스틸 시도"
            else:
                if hand_group in ["premium", "strong"]:
                    action = "레이즈"
                    reasoning = "포지션 어드밴티지와 강한 핸드로 어그레시브"
                else:
                    action = "콜"
                    reasoning = "포지션 어드밴티지로 스펙큘레이티브 콜"
                    
        elif pos_enum == Position.CO:
            style = "aggressive"
            if action_before_me == 0:
                if hand_group in ["premium", "strong", "medium"]:
                    action = "오픈 레이즈"
                    reasoning = "CO에서 좋은 포지션 활용"
                else:
                    action = "폴드"
                    reasoning = "약한 핸드로 폴드"
            else:
                if hand_group in ["premium", "strong"]:
                    action = "레이즈"
                    reasoning = "좋은 포지션에서 어그레시브 플레이"
                else:
                    action = "콜 또는 폴드"
                    reasoning = "핸드에 따라 선택적 플레이"
        
        else:  # MP, SB, BB
            style = "tight"
            if hand_group in ["premium", "strong"]:
                action = "레이즈"
                reasoning = f"{position}에서 강한 핸드로 밸류 레이즈"
            elif hand_group == "medium":
                action = "콜"
                reasoning = f"{position}에서 중간 핸드로 콜링"
            else:
                action = "폴드"
                reasoning = f"{position}에서 약한 핸드로 폴드"
        
        return {
            "position": position,
            "position_advantage_score": position_advantage,
            "opening_frequency": opening_frequency,
            "play_style": style,
            "hand_group": hand_group,
            "recommended_action": action,
            "reasoning": reasoning,
            "key_concept": f"{position} 포지션의 특성을 활용한 전략"
        }
    
    def analyze_situation(self, game_state: Dict) -> Dict:
        """
        포커 상황 종합 분석 및 액션 추천
        모든 요소를 종합하여 최적의 플레이 결정
        """
        # 기본 정보 추출
        hole_cards_str = game_state.get("hole_cards", "")
        board_cards_str = game_state.get("board_cards", "")
        pot_size = game_state.get("pot_size", 0)
        bet_to_call = game_state.get("bet_to_call", 0)
        position = game_state.get("position", "")
        num_opponents = game_state.get("num_opponents", 1)
        opponent_action = game_state.get("opponent_action", "")
        
        try:
            # 핸드 평가
            if board_cards_str:
                # 포스트플롭
                hole_cards = [Card.from_string(card) for card in hole_cards_str.split()]
                board_cards = [Card.from_string(card) for card in board_cards_str.split()]
                
                if len(board_cards) == 3:
                    hand_eval = self.hand_evaluator.evaluate_flop(hole_cards, board_cards)
                    street = "FLOP"
                elif len(board_cards) == 4:
                    hand_eval = self.hand_evaluator.evaluate_turn(hole_cards, board_cards)
                    street = "TURN"
                elif len(board_cards) == 5:
                    hand_eval = self.hand_evaluator.evaluate_river(hole_cards, board_cards)
                    street = "RIVER"
                else:
                    return {"error": "잘못된 보드카드 수"}
                
                hand_strength = self._convert_hand_rank_to_strength(hand_eval["hand_rank_value"])
                
            else:
                # 프리플롭
                hole_cards = [Card.from_string(card) for card in hole_cards_str.split()]
                hand_eval = self.hand_evaluator.evaluate_preflop(hole_cards)
                street = "PREFLOP"
                hand_strength = hand_eval["category"]
            
            # 승률 추정
            equity = self._estimate_equity(hand_strength, street, num_opponents)
            
            # 팟 오즈 계산
            pot_odds_analysis = self.calculate_pot_odds_decision(pot_size, bet_to_call, equity)
            
            # 3가지 어드밴티지 분석
            advantages = self.analyze_three_advantages(game_state)
            
            # 포지션별 전략
            positional_strategy = self.get_positional_strategy(position, 
                                                             hand_eval.get("hand_notation", hole_cards_str),
                                                             [opponent_action])
            
            # 최종 추천
            final_recommendation = self._synthesize_recommendation(
                pot_odds_analysis, advantages, positional_strategy, game_state
            )
            
            return {
                "street": street,
                "hand_evaluation": hand_eval,
                "hand_strength": hand_strength,
                "estimated_equity": equity,
                "pot_odds_analysis": pot_odds_analysis,
                "advantages_analysis": advantages,
                "positional_strategy": positional_strategy,
                "final_recommendation": final_recommendation,
                "game_state": game_state
            }
            
        except Exception as e:
            return {"error": f"분석 중 오류 발생: {str(e)}"}
    
    # 헬퍼 메서드들
    def _analyze_card_advantage(self, game_state: Dict) -> Dict:
        """카드 어드밴티지 분석"""
        hole_cards_str = game_state.get("hole_cards", "")
        try:
            hole_cards = [Card.from_string(card) for card in hole_cards_str.split()]
            if len(hole_cards) == 2:
                result = self.hand_evaluator.evaluate_preflop(hole_cards)
                return {
                    "strength": result.get("strength", 30),
                    "category": result.get("category", "weak"),
                    "score": min(result.get("strength", 30) / 20, 5)  # 0-5 스케일
                }
        except:
            pass
        
        return {"strength": 30, "category": "unknown", "score": 1.5}
    
    def _analyze_position_advantage(self, game_state: Dict) -> Dict:
        """포지션 어드밴티지 분석"""
        position = game_state.get("position", "")
        try:
            pos_enum = Position(position)
            score = self.POSITION_ADVANTAGE[pos_enum]
            return {
                "position": position,
                "score": score,
                "description": f"{position} 포지션의 어드밴티지"
            }
        except:
            return {"position": "unknown", "score": 2.5, "description": "포지션 불명"}
    
    def _analyze_skill_advantage(self, game_state: Dict) -> Dict:
        """스킬 어드밴티지 분석 (기본값)"""
        # 실제로는 상대방 정보, HUD 스탯 등으로 분석
        return {
            "score": 3.0,  # 기본 중간값
            "description": "상대방 대비 스킬 어드밴티지 (실제로는 상대방 스탯 분석 필요)"
        }
    
    def _combine_advantages(self, advantages: Dict) -> float:
        """어드밴티지들을 종합하여 점수 계산"""
        card_score = advantages["card_advantage"]["score"]
        position_score = advantages["position_advantage"]["score"]
        skill_score = advantages["skill_advantage"]["score"]
        
        # PDF: "skill + positional advantage can overcome card advantage"
        # 포지션과 스킬이 카드 열세를 보완할 수 있음
        combined = (card_score * 0.4) + (position_score * 0.3) + (skill_score * 0.3)
        return min(combined, 5.0)
    
    def _get_advantage_recommendation(self, combined_score: float) -> str:
        """어드밴티지 점수에 따른 추천"""
        if combined_score >= 4.0:
            return "강한 어드밴티지 - 어그레시브 플레이 권장"
        elif combined_score >= 3.0:
            return "중간 어드밴티지 - 밸런스 플레이"
        else:
            return "약한 어드밴티지 - 보수적 플레이 권장"
    
    def _get_hand_group(self, hand_str: str) -> str:
        """핸드를 그룹으로 분류"""
        hand_upper = hand_str.upper()
        for group, hands in self.HAND_GROUPS.items():
            if hand_upper in hands:
                return group
        return "weak"
    
    def _convert_hand_rank_to_strength(self, hand_rank_value: int) -> str:
        """핸드 랭크 값을 강도 카테고리로 변환"""
        if hand_rank_value >= 8:  # 포카드 이상
            return "premium"
        elif hand_rank_value >= 6:  # 플러시 이상
            return "strong"
        elif hand_rank_value >= 3:  # 투페어 이상
            return "medium"
        else:
            return "weak"
    
    def _estimate_equity(self, hand_strength: str, street: str, num_opponents: int) -> float:
        """핸드 승률 추정 (간단한 모델)"""
        base_equity = {
            "premium": 0.85,
            "strong": 0.70,
            "medium": 0.55,
            "weak": 0.35
        }.get(hand_strength, 0.35)
        
        # 상대방 수에 따른 조정
        opponent_factor = max(0.3, 1.0 - (num_opponents - 1) * 0.15)
        
        # 스트리트에 따른 조정
        street_factor = {
            "PREFLOP": 1.0,
            "FLOP": 0.9,
            "TURN": 0.95,
            "RIVER": 1.0
        }.get(street, 1.0)
        
        return min(base_equity * opponent_factor * street_factor, 0.95)
    
    def _synthesize_recommendation(self, pot_odds: Dict, advantages: Dict, 
                                 positional: Dict, game_state: Dict) -> Dict:
        """모든 분석을 종합하여 최종 추천"""
        # 팟 오즈 기반 기본 결정
        pot_odds_decision = pot_odds["decision"]
        
        # 어드밴티지 점수
        advantage_score = advantages["combined_score"]
        
        # 포지션 추천
        position_action = positional["recommended_action"]
        
        # 종합 판단
        if pot_odds["profitable"] and advantage_score >= 3.0:
            final_action = "어그레시브 플레이"
            confidence = "높음"
            reasoning = "팟 오즈 유리 + 전체적 어드밴티지 보유"
        elif pot_odds["profitable"]:
            final_action = pot_odds_decision
            confidence = "중간"
            reasoning = "팟 오즈는 유리하나 다른 요소 고려 필요"
        elif advantage_score >= 4.0:
            final_action = "어그레시브 플레이 고려"
            confidence = "중간"
            reasoning = "팟 오즈 불리하나 강한 어드밴티지로 극복 가능"
        else:
            final_action = "보수적 플레이"
            confidence = "높음"
            reasoning = "팟 오즈 불리 + 어드밴티지 부족"
        
        return {
            "final_action": final_action,
            "confidence": confidence,
            "reasoning": reasoning,
            "pot_odds_decision": pot_odds_decision,
            "advantage_score": advantage_score,
            "position_recommendation": position_action,
            "key_factors": [
                f"팟 오즈: {pot_odds['pot_odds']}",
                f"어드밴티지: {advantage_score:.1f}/5.0",
                f"포지션: {positional['position']}"
            ]
        }


if __name__ == "__main__":
    # 간단한 테스트
    engine = StrategyEngine()
    
    print("=== 전략 엔진 테스트 ===")
    
    # 팟 오즈 테스트
    print("\n--- 팟 오즈 테스트 ---")
    pot_odds_result = engine.calculate_pot_odds_decision(100, 50, 0.4)
    print(f"100 팟에 50 콜, 40% 승률: {pot_odds_result['decision']}")
    print(f"설명: {pot_odds_result['explanation']}")
    
    # 베팅 사이징 테스트
    print("\n--- 베팅 사이징 테스트 ---")
    bet_size_result = engine.get_optimal_bet_size(100, "value_bet", "premium", "dry")
    print(f"프리미엄 핸드 밸류벳: {bet_size_result['sizing_name']} ({bet_size_result['bet_size']})")
    print(f"이유: {bet_size_result['reasoning']}")
    
    # 3베팅 분석 테스트
    print("\n--- 3베팅 분석 테스트 ---")
    threbet_result = engine.analyze_3bet_situation(8.5, "AA", "BTN")
    print(f"8.5% 3베터 vs AA: {threbet_result['recommended_action']}")
    print(f"상대 타입: {threbet_result['opponent_type']}")
    
    # 종합 상황 분석 테스트
    print("\n--- 종합 상황 분석 테스트 ---")
    game_state = {
        "hole_cards": "As Ks",
        "board_cards": "Ah 7c 2d",
        "pot_size": 100,
        "bet_to_call": 50,
        "position": "BTN",
        "num_opponents": 2,
        "opponent_action": "bet"
    }
    
    analysis = engine.analyze_situation(game_state)
    if "error" not in analysis:
        print(f"최종 추천: {analysis['final_recommendation']['final_action']}")
        print(f"신뢰도: {analysis['final_recommendation']['confidence']}")
        print(f"이유: {analysis['final_recommendation']['reasoning']}")
    else:
        print(f"오류: {analysis['error']}")
    
    print("\n=== 테스트 완료 ===")
