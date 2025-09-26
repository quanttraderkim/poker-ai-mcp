#!/usr/bin/env python3
"""
포커 전략 분석 MCP 서버 (FastMCP 버전)
실전 포커 레인지 데이터를 기반으로 한 전략 분석 도구
"""

from fastmcp import FastMCP
from typing import Dict, Any, List
import json

from poker_engine import PokerEngine, Card, Position, HandRank, Street, GameState, HandEvaluator
from poker_ranges import PokerRanges
from strategy_engine import StrategyEngine
from advanced_strategy import AdvancedStrategy

# FastMCP 서버 생성
mcp = FastMCP("poker-strategy-analyzer")

# 포커 엔진 및 레인지 데이터 초기화
poker_engine = PokerEngine()
poker_ranges = PokerRanges()
hand_evaluator = HandEvaluator()
strategy_engine = StrategyEngine()
advanced_strategy = AdvancedStrategy()

@mcp.tool
def parse_hand(hand_input: str) -> dict:
    """포커 핸드를 파싱하고 분석합니다. 대소문자 무관, Suited/Offsuited 구분 처리
    
    Args:
        hand_input: 파싱할 핸드 입력 (예: 'aks', 'AKo', 'AA', 'as kh')
    
    Returns:
        dict: 파싱 결과 및 핸드 분석 정보
    """
    try:
        result = poker_engine.parse_hand(hand_input)
        return {"success": True, "result": result}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool
def get_opening_range(position: str) -> dict:
    """포지션별 오픈 레인지를 반환합니다
    
    Args:
        position: 포지션 (UTG, MP, CO, BTN, SB, BB)
    
    Returns:
        dict: 해당 포지션의 오픈 레인지 정보
    """
    try:
        result = poker_ranges.get_opening_range(position)
        return {"success": True, "result": result}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool
def analyze_hand_strength(hand_input: str, position: str) -> dict:
    """핸드의 강도를 분석하고 포지션별 적합성을 평가합니다
    
    Args:
        hand_input: 분석할 핸드 입력
        position: 현재 포지션 (UTG, MP, CO, BTN, SB, BB)
    
    Returns:
        dict: 핸드 강도 분석 결과
    """
    try:
        result = poker_engine.analyze_hand_strength(hand_input, position)
        return {"success": True, "result": result}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool
def get_calling_range(raiser_position: str, caller_position: str) -> dict:
    """특정 상황에서의 콜링 레인지를 반환합니다
    
    Args:
        raiser_position: 레이즈한 플레이어의 포지션 (UTG, MP, CO, BTN, SB, BB)
        caller_position: 콜하는 플레이어의 포지션 (UTG, MP, CO, BTN, SB, BB)
    
    Returns:
        dict: 콜링 레인지 정보
    """
    try:
        result = poker_ranges.get_calling_range(raiser_position, caller_position)
        return {"success": True, "result": result}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool
def evaluate_hand_strength(hole_cards: str, board_cards: str, street: str) -> dict:
    """현재 스트리트에서 핸드 강도 평가
    
    Args:
        hole_cards: 홀카드 (예: 'As Kh')
        board_cards: 보드카드 (예: 'Ac 7s 2d', 프리플롭시 빈 문자열)
        street: 현재 스트리트 (PREFLOP, FLOP, TURN, RIVER)
    
    Returns:
        dict: 핸드 강도 평가 결과
    """
    try:
        # 홀카드 파싱
        hole_card_strings = hole_cards.split()
        if len(hole_card_strings) != 2:
            raise ValueError("홀카드는 정확히 2장이어야 합니다")
        
        hole_cards_parsed = [Card.from_string(card) for card in hole_card_strings]
        
        # 보드카드 파싱 (빈 문자열일 수 있음)
        board_cards_parsed = []
        if board_cards.strip():
            board_card_strings = board_cards.split()
            board_cards_parsed = [Card.from_string(card) for card in board_card_strings]
        
        # 스트리트 검증
        street_enum = Street(street)
        
        # 스트리트별 평가
        if street_enum == Street.PREFLOP:
            result = hand_evaluator.evaluate_preflop(hole_cards_parsed)
        elif street_enum == Street.FLOP:
            result = hand_evaluator.evaluate_flop(hole_cards_parsed, board_cards_parsed)
        elif street_enum == Street.TURN:
            result = hand_evaluator.evaluate_turn(hole_cards_parsed, board_cards_parsed)
        elif street_enum == Street.RIVER:
            result = hand_evaluator.evaluate_river(hole_cards_parsed, board_cards_parsed)
        else:
            raise ValueError(f"지원하지 않는 스트리트: {street}")
        
        # 추가 정보
        result["street"] = street
        result["input"] = {
            "hole_cards": hole_cards,
            "board_cards": board_cards
        }
        
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "hole_cards": hole_cards,
            "board_cards": board_cards,
            "street": street
        }}

@mcp.tool
def analyze_poker_situation(hole_cards: str, board_cards: str, pot_size: float, 
                           bet_to_call: float, position: str, num_opponents: int = 1, 
                           opponent_action: str = "") -> dict:
    """포커 상황 종합 분석 및 최적 액션 추천
    
    Args:
        hole_cards: 홀카드 (예: 'As Kh')
        board_cards: 보드카드 (예: 'Ac 7s 2d', 프리플롭시 빈 문자열)
        pot_size: 팟 사이즈
        bet_to_call: 콜해야 할 베팅 금액
        position: 현재 포지션 (UTG, MP, CO, BTN, SB, BB)
        num_opponents: 상대방 수 (기본값: 1)
        opponent_action: 상대방 액션 (fold, call, raise, bet, check)
    
    Returns:
        dict: 종합 상황 분석 및 액션 추천
    """
    try:
        game_state = {
            "hole_cards": hole_cards,
            "board_cards": board_cards,
            "pot_size": pot_size,
            "bet_to_call": bet_to_call,
            "position": position,
            "num_opponents": num_opponents,
            "opponent_action": opponent_action
        }
        
        result = strategy_engine.analyze_situation(game_state)
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "hole_cards": hole_cards,
            "board_cards": board_cards,
            "pot_size": pot_size,
            "bet_to_call": bet_to_call,
            "position": position
        }}

@mcp.tool
def calculate_pot_odds(pot_size: float, bet_to_call: float, estimated_equity: float) -> dict:
    """팟 오즈 계산 및 승률 기반 의사결정
    
    Args:
        pot_size: 팟 사이즈
        bet_to_call: 콜해야 할 베팅 금액
        estimated_equity: 추정 승률 (0-1)
    
    Returns:
        dict: 팟 오즈 계산 결과 및 의사결정
    """
    try:
        result = strategy_engine.calculate_pot_odds_decision(pot_size, bet_to_call, estimated_equity)
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "pot_size": pot_size,
            "bet_to_call": bet_to_call,
            "estimated_equity": estimated_equity
        }}

@mcp.tool
def get_betting_recommendation(pot_size: float, hand_strength: str, action_type: str, 
                              board_texture: str = "dry") -> dict:
    """최적 베팅 사이즈 및 액션 추천
    
    Args:
        pot_size: 팟 사이즈
        hand_strength: 핸드 강도 (premium, strong, medium, weak)
        action_type: 액션 타입 (value_bet, bluff, protection, semi_bluff)
        board_texture: 보드 텍스처 (dry, wet, coordinated)
    
    Returns:
        dict: 베팅 추천 결과
    """
    try:
        result = strategy_engine.get_optimal_bet_size(pot_size, action_type, hand_strength, board_texture)
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "pot_size": pot_size,
            "hand_strength": hand_strength,
            "action_type": action_type,
            "board_texture": board_texture
        }}

@mcp.tool
def analyze_3bet_defense(opponent_3bet_frequency: float, my_hand: str, position: str, 
                        original_raise_size: float = 3.0) -> dict:
    """3베팅 상황 대응 전략 분석
    
    Args:
        opponent_3bet_frequency: 상대방 3베팅 비율 (%)
        my_hand: 내 핸드 (예: 'AA', 'AKs')
        position: 포지션 (UTG, MP, CO, BTN, SB, BB)
        original_raise_size: 원래 레이즈 사이즈 (기본값: 3.0)
    
    Returns:
        dict: 3베팅 대응 전략
    """
    try:
        result = strategy_engine.analyze_3bet_situation(
            opponent_3bet_frequency, my_hand, position, original_raise_size
        )
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "opponent_3bet_frequency": opponent_3bet_frequency,
            "my_hand": my_hand,
            "position": position
        }}

# Phase 4 고급 전략 도구들
@mcp.tool
def estimate_opponent_range(opponent_position: str, action_sequence: List[str], 
                           board_cards: str = "", betting_sizes: List[float] = None) -> dict:
    """상대방 레인지 추정 및 분석
    
    Args:
        opponent_position: 상대방 포지션 (UTG, MP, CO, BTN, SB, BB)
        action_sequence: 액션 시퀀스 (예: ['raise', 'call'])
        board_cards: 보드카드 (예: '9s 8s 7c')
        betting_sizes: 베팅 사이즈들 (옵션)
    
    Returns:
        dict: 상대방 레인지 추정 결과
    """
    try:
        # 보드카드 파싱
        board_cards_parsed = []
        if board_cards.strip():
            board_card_strings = board_cards.split()
            board_cards_parsed = [Card.from_string(card) for card in board_card_strings]
        
        # 베팅 패턴 구성
        betting_pattern = {"sizes": betting_sizes or []}
        
        result = advanced_strategy.estimate_opponent_range(
            opponent_position, action_sequence, board_cards_parsed, betting_pattern
        )
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "opponent_position": opponent_position,
            "action_sequence": action_sequence,
            "board_cards": board_cards
        }}

@mcp.tool
def analyze_bluff_catch(my_hand: str, board_cards: str, pot_size: float, bet_size: float, 
                       opponent_type: str = "UNKNOWN") -> dict:
    """블러프 캐치 상황 분석
    
    Args:
        my_hand: 내 핸드 (예: 'As Qd')
        board_cards: 보드카드 (예: 'Ad 7c 2h 5s Kh')
        pot_size: 팟 사이즈
        bet_size: 상대방 베팅 사이즈
        opponent_type: 상대방 플레이어 타입 (TAG, LAG, NIT, FISH, UNKNOWN)
    
    Returns:
        dict: 블러프 캐치 분석 결과
    """
    try:
        # 보드카드 파싱
        board_cards_parsed = []
        if board_cards.strip():
            board_card_strings = board_cards.split()
            board_cards_parsed = [Card.from_string(card) for card in board_card_strings]
        
        # 간단한 핸드 강도 추정 (실제로는 더 정교해야 함)
        if any(rank in my_hand.upper() for rank in ["A", "K"]):
            hand_strength = "medium"
        else:
            hand_strength = "weak"
        
        result = advanced_strategy.analyze_bluff_catch_spot(
            hand_strength, board_cards_parsed, {}, pot_size, bet_size, opponent_type
        )
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "my_hand": my_hand,
            "board_cards": board_cards,
            "pot_size": pot_size,
            "bet_size": bet_size
        }}

@mcp.tool
def analyze_board_texture(board_cards: str, analyze_draws: bool = True) -> dict:
    """보드 텍스처 상세 분석
    
    Args:
        board_cards: 보드카드 (예: '9s 8s 7c')
        analyze_draws: 드로우 분석 포함 여부 (기본값: true)
    
    Returns:
        dict: 보드 텍스처 분석 결과
    """
    try:
        # 보드카드 파싱
        if not board_cards.strip():
            raise ValueError("보드카드가 필요합니다")
        
        board_card_strings = board_cards.split()
        board_cards_parsed = [Card.from_string(card) for card in board_card_strings]
        
        result = advanced_strategy.analyze_board_texture(board_cards_parsed, analyze_draws)
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "board_cards": board_cards,
            "analyze_draws": analyze_draws
        }}

@mcp.tool
def get_multiway_strategy(num_players: int, my_position: str, my_hand: str, board_cards: str = "") -> dict:
    """멀티웨이 팟 전략 분석
    
    Args:
        num_players: 플레이어 수
        my_position: 내 포지션 (UTG, MP, CO, BTN, SB, BB)
        my_hand: 내 핸드 (예: '88', 'AKs')
        board_cards: 보드카드 (예: '9s 6c 2h', 프리플롭시 빈 문자열)
    
    Returns:
        dict: 멀티웨이 전략 분석 결과
    """
    try:
        # 보드카드 파싱 (선택적)
        board_cards_parsed = []
        if board_cards.strip():
            board_card_strings = board_cards.split()
            board_cards_parsed = [Card.from_string(card) for card in board_card_strings]
        
        result = advanced_strategy.get_multiway_strategy(
            num_players, my_position, my_hand, board_cards_parsed
        )
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "num_players": num_players,
            "my_position": my_position,
            "my_hand": my_hand,
            "board_cards": board_cards
        }}

@mcp.tool
def calculate_outs_and_odds(my_cards: str, board_cards: str, draw_type: str) -> dict:
    """아웃츠와 확률 계산
    
    Args:
        my_cards: 내 카드 (예: 'As Ks')
        board_cards: 보드카드 (예: 'Qs Jd Tc')
        draw_type: 드로우 타입 (flush_draw, straight_draw, gutshot, combo_draw)
    
    Returns:
        dict: 아웃츠 및 확률 계산 결과
    """
    try:
        # 카드 파싱
        my_card_strings = my_cards.split()
        my_cards_parsed = [Card.from_string(card) for card in my_card_strings]
        
        board_card_strings = board_cards.split()
        board_cards_parsed = [Card.from_string(card) for card in board_card_strings]
        
        result = advanced_strategy.calculate_outs_and_odds(my_cards_parsed, board_cards_parsed, draw_type)
        return {"success": True, "result": result}
        
    except Exception as e:
        return {"success": False, "error": str(e), "input": {
            "my_cards": my_cards,
            "board_cards": board_cards,
            "draw_type": draw_type
        }}

if __name__ == "__main__":
    mcp.run()
