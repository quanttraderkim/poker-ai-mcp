#!/usr/bin/env python3
"""
포커 전략 분석 MCP 서버
실전 포커 레인지 데이터를 기반으로 한 전략 분석 도구
"""

import asyncio
import json
from typing import Any, Dict, List, Optional
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    Tool,
    TextContent,
)

from poker_engine import PokerEngine, Card, Position, HandRank, Street, GameState, HandEvaluator
from poker_ranges import PokerRanges
from strategy_engine import StrategyEngine
from advanced_strategy import AdvancedStrategy

# MCP 서버 인스턴스 생성
server = Server("poker-strategy-analyzer")

# 포커 엔진 및 레인지 데이터 초기화
poker_engine = PokerEngine()
poker_ranges = PokerRanges()
hand_evaluator = HandEvaluator()
strategy_engine = StrategyEngine()
advanced_strategy = AdvancedStrategy()

@server.list_tools()
async def list_tools() -> ListToolsResult:
    """사용 가능한 도구 목록 반환"""
    return ListToolsResult(
        tools=[
            Tool(
                name="parse_hand",
                description="포커 핸드를 파싱하고 분석합니다. 대소문자 무관, Suited/Offsuited 구분 처리",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "hand_input": {
                            "type": "string",
                            "description": "파싱할 핸드 입력 (예: 'aks', 'AKo', 'AA', 'as kh')"
                        }
                    },
                    "required": ["hand_input"]
                }
            ),
            Tool(
                name="get_opening_range",
                description="포지션별 오픈 레인지를 반환합니다",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "포지션"
                        }
                    },
                    "required": ["position"]
                }
            ),
            Tool(
                name="analyze_hand_strength",
                description="핸드의 강도를 분석하고 포지션별 적합성을 평가합니다",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "hand_input": {
                            "type": "string",
                            "description": "분석할 핸드 입력"
                        },
                        "position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "현재 포지션"
                        }
                    },
                    "required": ["hand_input", "position"]
                }
            ),
            Tool(
                name="get_calling_range",
                description="특정 상황에서의 콜링 레인지를 반환합니다",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "raiser_position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "레이즈한 플레이어의 포지션"
                        },
                        "caller_position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "콜하는 플레이어의 포지션"
                        }
                    },
                    "required": ["raiser_position", "caller_position"]
                }
            ),
            Tool(
                name="evaluate_hand_strength",
                description="현재 스트리트에서 핸드 강도 평가",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "hole_cards": {
                            "type": "string",
                            "description": "홀카드 (예: 'As Kh')"
                        },
                        "board_cards": {
                            "type": "string",
                            "description": "보드카드 (예: 'Ac 7s 2d', 프리플롭시 빈 문자열)"
                        },
                        "street": {
                            "type": "string",
                            "enum": ["PREFLOP", "FLOP", "TURN", "RIVER"],
                            "description": "현재 스트리트"
                        }
                    },
                    "required": ["hole_cards", "board_cards", "street"]
                }
            ),
            Tool(
                name="analyze_poker_situation",
                description="포커 상황 종합 분석 및 최적 액션 추천",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "hole_cards": {
                            "type": "string",
                            "description": "홀카드 (예: 'As Kh')"
                        },
                        "board_cards": {
                            "type": "string",
                            "description": "보드카드 (예: 'Ac 7s 2d', 프리플롭시 빈 문자열)"
                        },
                        "pot_size": {
                            "type": "number",
                            "description": "팟 사이즈"
                        },
                        "bet_to_call": {
                            "type": "number",
                            "description": "콜해야 할 베팅 금액"
                        },
                        "position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "현재 포지션"
                        },
                        "num_opponents": {
                            "type": "integer",
                            "description": "상대방 수"
                        },
                        "opponent_action": {
                            "type": "string",
                            "enum": ["fold", "call", "raise", "bet", "check"],
                            "description": "상대방 액션"
                        }
                    },
                    "required": ["hole_cards", "board_cards", "pot_size", "bet_to_call", "position"]
                }
            ),
            Tool(
                name="calculate_pot_odds",
                description="팟 오즈 계산 및 승률 기반 의사결정",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "pot_size": {
                            "type": "number",
                            "description": "팟 사이즈"
                        },
                        "bet_to_call": {
                            "type": "number",
                            "description": "콜해야 할 베팅 금액"
                        },
                        "estimated_equity": {
                            "type": "number",
                            "description": "추정 승률 (0-1)"
                        }
                    },
                    "required": ["pot_size", "bet_to_call", "estimated_equity"]
                }
            ),
            Tool(
                name="get_betting_recommendation",
                description="최적 베팅 사이즈 및 액션 추천",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "pot_size": {
                            "type": "number",
                            "description": "팟 사이즈"
                        },
                        "hand_strength": {
                            "type": "string",
                            "enum": ["premium", "strong", "medium", "weak"],
                            "description": "핸드 강도"
                        },
                        "board_texture": {
                            "type": "string",
                            "enum": ["dry", "wet", "coordinated"],
                            "description": "보드 텍스처"
                        },
                        "action_type": {
                            "type": "string",
                            "enum": ["value_bet", "bluff", "protection", "semi_bluff"],
                            "description": "액션 타입"
                        }
                    },
                    "required": ["pot_size", "hand_strength", "action_type"]
                }
            ),
            Tool(
                name="analyze_3bet_defense",
                description="3베팅 상황 대응 전략 분석",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "opponent_3bet_frequency": {
                            "type": "number",
                            "description": "상대방 3베팅 비율 (%)"
                        },
                        "my_hand": {
                            "type": "string",
                            "description": "내 핸드 (예: 'AA', 'AKs')"
                        },
                        "position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "포지션"
                        },
                        "original_raise_size": {
                            "type": "number",
                            "description": "원래 레이즈 사이즈 (기본값: 3.0)"
                        }
                    },
                    "required": ["opponent_3bet_frequency", "my_hand", "position"]
                }
            ),
            Tool(
                name="estimate_opponent_range",
                description="상대방 레인지 추정 및 분석",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "opponent_position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "상대방 포지션"
                        },
                        "action_sequence": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "액션 시퀀스 (예: ['raise', 'call'])"
                        },
                        "board_cards": {
                            "type": "string",
                            "description": "보드카드 (예: '9s 8s 7c')"
                        },
                        "betting_sizes": {
                            "type": "array",
                            "items": {"type": "number"},
                            "description": "베팅 사이즈들"
                        }
                    },
                    "required": ["opponent_position", "action_sequence"]
                }
            ),
            Tool(
                name="analyze_bluff_catch",
                description="블러프 캐치 상황 분석",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "my_hand": {
                            "type": "string",
                            "description": "내 핸드 (예: 'As Qd')"
                        },
                        "board_cards": {
                            "type": "string",
                            "description": "보드카드 (예: 'Ad 7c 2h 5s Kh')"
                        },
                        "pot_size": {
                            "type": "number",
                            "description": "팟 사이즈"
                        },
                        "bet_size": {
                            "type": "number",
                            "description": "상대방 베팅 사이즈"
                        },
                        "opponent_type": {
                            "type": "string",
                            "enum": ["TAG", "LAG", "NIT", "FISH", "UNKNOWN"],
                            "description": "상대방 플레이어 타입"
                        }
                    },
                    "required": ["my_hand", "board_cards", "pot_size", "bet_size"]
                }
            ),
            Tool(
                name="analyze_board_texture",
                description="보드 텍스처 상세 분석",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "board_cards": {
                            "type": "string",
                            "description": "보드카드 (예: '9s 8s 7c')"
                        },
                        "analyze_draws": {
                            "type": "boolean",
                            "description": "드로우 분석 포함 여부 (기본값: true)"
                        }
                    },
                    "required": ["board_cards"]
                }
            ),
            Tool(
                name="get_multiway_strategy",
                description="멀티웨이 팟 전략 분석",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "num_players": {
                            "type": "integer",
                            "description": "플레이어 수"
                        },
                        "my_position": {
                            "type": "string",
                            "enum": ["UTG", "MP", "CO", "BTN", "SB", "BB"],
                            "description": "내 포지션"
                        },
                        "my_hand": {
                            "type": "string",
                            "description": "내 핸드 (예: '88', 'AKs')"
                        },
                        "board_cards": {
                            "type": "string",
                            "description": "보드카드 (예: '9s 6c 2h', 프리플롭시 빈 문자열)"
                        }
                    },
                    "required": ["num_players", "my_position", "my_hand"]
                }
            ),
            Tool(
                name="calculate_outs_and_odds",
                description="아웃츠와 확률 계산",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "my_cards": {
                            "type": "string",
                            "description": "내 카드 (예: 'As Ks')"
                        },
                        "board_cards": {
                            "type": "string",
                            "description": "보드카드 (예: 'Qs Jd Tc')"
                        },
                        "draw_type": {
                            "type": "string",
                            "enum": ["flush_draw", "straight_draw", "gutshot", "combo_draw"],
                            "description": "드로우 타입"
                        }
                    },
                    "required": ["my_cards", "board_cards", "draw_type"]
                }
            )
        ]
    )

@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
    """도구 호출 처리"""
    
    if name == "parse_hand":
        hand_input = arguments.get("hand_input", "")
        result = poker_engine.parse_hand(hand_input)
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
        )
    
    elif name == "get_opening_range":
        position = arguments.get("position", "")
        result = poker_ranges.get_opening_range(position)
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
        )
    
    elif name == "analyze_hand_strength":
        hand_input = arguments.get("hand_input", "")
        position = arguments.get("position", "")
        result = poker_engine.analyze_hand_strength(hand_input, position)
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
        )
    
    elif name == "get_calling_range":
        raiser_position = arguments.get("raiser_position", "")
        caller_position = arguments.get("caller_position", "")
        result = poker_ranges.get_calling_range(raiser_position, caller_position)
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
        )
    
    elif name == "evaluate_hand_strength":
        hole_cards_str = arguments.get("hole_cards", "")
        board_cards_str = arguments.get("board_cards", "")
        street_str = arguments.get("street", "")
        
        try:
            # 홀카드 파싱
            hole_card_strings = hole_cards_str.split()
            if len(hole_card_strings) != 2:
                raise ValueError("홀카드는 정확히 2장이어야 합니다")
            
            hole_cards = [Card.from_string(card) for card in hole_card_strings]
            
            # 보드카드 파싱 (빈 문자열일 수 있음)
            board_cards = []
            if board_cards_str.strip():
                board_card_strings = board_cards_str.split()
                board_cards = [Card.from_string(card) for card in board_card_strings]
            
            # 스트리트 검증
            street = Street(street_str)
            
            # 스트리트별 평가
            if street == Street.PREFLOP:
                result = hand_evaluator.evaluate_preflop(hole_cards)
            elif street == Street.FLOP:
                result = hand_evaluator.evaluate_flop(hole_cards, board_cards)
            elif street == Street.TURN:
                result = hand_evaluator.evaluate_turn(hole_cards, board_cards)
            elif street == Street.RIVER:
                result = hand_evaluator.evaluate_river(hole_cards, board_cards)
            else:
                raise ValueError(f"지원하지 않는 스트리트: {street_str}")
            
            # 추가 정보
            result["street"] = street_str
            result["input"] = {
                "hole_cards": hole_cards_str,
                "board_cards": board_cards_str
            }
            
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {
                "success": False,
                "error": str(e),
                "input": {
                    "hole_cards": hole_cards_str,
                    "board_cards": board_cards_str,
                    "street": street_str
                }
            }
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "analyze_poker_situation":
        try:
            game_state = {
                "hole_cards": arguments.get("hole_cards", ""),
                "board_cards": arguments.get("board_cards", ""),
                "pot_size": arguments.get("pot_size", 0),
                "bet_to_call": arguments.get("bet_to_call", 0),
                "position": arguments.get("position", ""),
                "num_opponents": arguments.get("num_opponents", 1),
                "opponent_action": arguments.get("opponent_action", "")
            }
            
            result = strategy_engine.analyze_situation(game_state)
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "calculate_pot_odds":
        try:
            pot_size = arguments.get("pot_size", 0)
            bet_to_call = arguments.get("bet_to_call", 0)
            estimated_equity = arguments.get("estimated_equity", 0)
            
            result = strategy_engine.calculate_pot_odds_decision(pot_size, bet_to_call, estimated_equity)
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "get_betting_recommendation":
        try:
            pot_size = arguments.get("pot_size", 0)
            hand_strength = arguments.get("hand_strength", "medium")
            board_texture = arguments.get("board_texture", "dry")
            action_type = arguments.get("action_type", "value_bet")
            
            result = strategy_engine.get_optimal_bet_size(pot_size, action_type, hand_strength, board_texture)
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "analyze_3bet_defense":
        try:
            opponent_3bet_frequency = arguments.get("opponent_3bet_frequency", 0)
            my_hand = arguments.get("my_hand", "")
            position = arguments.get("position", "")
            original_raise_size = arguments.get("original_raise_size", 3.0)
            
            result = strategy_engine.analyze_3bet_situation(
                opponent_3bet_frequency, my_hand, position, original_raise_size
            )
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "estimate_opponent_range":
        try:
            opponent_position = arguments.get("opponent_position", "")
            action_sequence = arguments.get("action_sequence", [])
            board_cards_str = arguments.get("board_cards", "")
            betting_sizes = arguments.get("betting_sizes", [])
            
            # 보드카드 파싱
            board_cards = []
            if board_cards_str.strip():
                board_card_strings = board_cards_str.split()
                board_cards = [Card.from_string(card) for card in board_card_strings]
            
            # 베팅 패턴 구성
            betting_pattern = {"sizes": betting_sizes}
            
            result = advanced_strategy.estimate_opponent_range(
                opponent_position, action_sequence, board_cards, betting_pattern
            )
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "analyze_bluff_catch":
        try:
            my_hand = arguments.get("my_hand", "")
            board_cards_str = arguments.get("board_cards", "")
            pot_size = arguments.get("pot_size", 0)
            bet_size = arguments.get("bet_size", 0)
            opponent_type = arguments.get("opponent_type", "UNKNOWN")
            
            # 보드카드 파싱
            board_cards = []
            if board_cards_str.strip():
                board_card_strings = board_cards_str.split()
                board_cards = [Card.from_string(card) for card in board_card_strings]
            
            # 간단한 핸드 강도 추정 (실제로는 더 정교해야 함)
            if any(rank in my_hand.upper() for rank in ["A", "K"]):
                hand_strength = "medium"
            else:
                hand_strength = "weak"
            
            result = advanced_strategy.analyze_bluff_catch_spot(
                hand_strength, board_cards, {}, pot_size, bet_size, opponent_type
            )
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "analyze_board_texture":
        try:
            board_cards_str = arguments.get("board_cards", "")
            analyze_draws = arguments.get("analyze_draws", True)
            
            # 보드카드 파싱
            if not board_cards_str.strip():
                raise ValueError("보드카드가 필요합니다")
            
            board_card_strings = board_cards_str.split()
            board_cards = [Card.from_string(card) for card in board_card_strings]
            
            result = advanced_strategy.analyze_board_texture(board_cards, analyze_draws)
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "get_multiway_strategy":
        try:
            num_players = arguments.get("num_players", 2)
            my_position = arguments.get("my_position", "")
            my_hand = arguments.get("my_hand", "")
            board_cards_str = arguments.get("board_cards", "")
            
            # 보드카드 파싱 (선택적)
            board_cards = []
            if board_cards_str.strip():
                board_card_strings = board_cards_str.split()
                board_cards = [Card.from_string(card) for card in board_card_strings]
            
            result = advanced_strategy.get_multiway_strategy(
                num_players, my_position, my_hand, board_cards
            )
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    elif name == "calculate_outs_and_odds":
        try:
            my_cards_str = arguments.get("my_cards", "")
            board_cards_str = arguments.get("board_cards", "")
            draw_type = arguments.get("draw_type", "")
            
            # 카드 파싱
            my_card_strings = my_cards_str.split()
            my_cards = [Card.from_string(card) for card in my_card_strings]
            
            board_card_strings = board_cards_str.split()
            board_cards = [Card.from_string(card) for card in board_card_strings]
            
            result = advanced_strategy.calculate_outs_and_odds(my_cards, board_cards, draw_type)
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
            )
            
        except Exception as e:
            error_result = {"success": False, "error": str(e), "input": arguments}
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(error_result, ensure_ascii=False, indent=2))]
            )
    
    else:
        raise ValueError(f"Unknown tool: {name}")

async def main():
    """MCP 서버 실행"""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="poker-strategy-analyzer",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None,
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())
