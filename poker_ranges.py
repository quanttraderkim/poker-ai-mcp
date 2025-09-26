"""
실전 포커 레인지 데이터
6-max 테이블 기준 정확한 오픈 레인지 및 콜링 레인지
"""

from typing import Dict, List, Optional, Set
from poker_engine import Position
import re


class PokerRanges:
    """포커 레인지 데이터 관리 클래스"""
    
    def __init__(self):
        """레인지 데이터 초기화"""
        self._initialize_opening_ranges()
        self._initialize_calling_ranges()
    
    def _initialize_opening_ranges(self):
        """포지션별 오픈 레인지 초기화 (실전 데이터)"""
        self.opening_ranges = {
            Position.UTG: {
                "percentage": 9.80,
                "range_string": "66+, ATs+, KJs+, JTs, AJo+, KQo",
                "description": "언더더건 - 가장 타이트한 레인지",
                "hands": [
                    # 포켓페어
                    "AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66",
                    # Suited 브로드웨이
                    "AKs", "AQs", "AJs", "ATs",
                    "KQs", "KJs",
                    "JTs",
                    # Offsuited 브로드웨이
                    "AKo", "AQo", "AJo",
                    "KQo"
                ]
            },
            
            Position.MP: {
                "percentage": 15.20,
                "range_string": "55+, A9s+, KTs+, QJs, JTs, T9s, ATo+, KJo+, QJo",
                "description": "미들 포지션 - UTG보다 약간 루즈",
                "hands": [
                    # 포켓페어
                    "AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66", "55",
                    # Suited
                    "AKs", "AQs", "AJs", "ATs", "A9s",
                    "KQs", "KJs", "KTs",
                    "QJs",
                    "JTs",
                    "T9s",
                    # Offsuited
                    "AKo", "AQo", "AJo", "ATo",
                    "KQo", "KJo",
                    "QJo"
                ]
            },
            
            Position.CO: {
                "percentage": 22.17,
                "range_string": "22+, A2s+, K9s+, QTs+, J9s+, T8s+, 97s+, 86s+, 76s, A9o+, KTo+, QJo",
                "description": "컷오프 - 상당히 어그레시브한 레인지",
                "hands": [
                    # 포켓페어
                    "AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66", "55", "44", "33", "22",
                    # Suited Aces
                    "AKs", "AQs", "AJs", "ATs", "A9s", "A8s", "A7s", "A6s", "A5s", "A4s", "A3s", "A2s",
                    # Suited Kings
                    "KQs", "KJs", "KTs", "K9s",
                    # Suited Queens
                    "QJs", "QTs",
                    # Suited Jacks
                    "JTs", "J9s",
                    # Suited connectors
                    "T9s", "T8s",
                    "98s", "97s",
                    "87s", "86s",
                    "76s",
                    # Offsuited
                    "AKo", "AQo", "AJo", "ATo", "A9o",
                    "KQo", "KJo", "KTo",
                    "QJo"
                ]
            },
            
            Position.BTN: {
                "percentage": 35.44,
                "range_string": "22+, A2s+, K7s+, Q8s+, J8s+, T8s+, 97s+, 86s+, 75s+, 65s, 54s, A2o+, K9o+, QTo+, JTo, T9o, 98o",
                "description": "버튼 - 가장 와이드한 오픈 레인지",
                "hands": [
                    # 포켓페어 (모든 페어)
                    "AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66", "55", "44", "33", "22",
                    # Suited Aces (모든 Ace suited)
                    "AKs", "AQs", "AJs", "ATs", "A9s", "A8s", "A7s", "A6s", "A5s", "A4s", "A3s", "A2s",
                    # Suited Kings
                    "KQs", "KJs", "KTs", "K9s", "K8s", "K7s",
                    # Suited Queens
                    "QJs", "QTs", "Q9s", "Q8s",
                    # Suited Jacks
                    "JTs", "J9s", "J8s",
                    # Suited 10s
                    "T9s", "T8s",
                    # Suited connectors
                    "98s", "97s",
                    "87s", "86s",
                    "76s", "75s",
                    "65s",
                    "54s",
                    # Offsuited Aces
                    "AKo", "AQo", "AJo", "ATo", "A9o", "A8o", "A7o", "A6o", "A5o", "A4o", "A3o", "A2o",
                    # Offsuited Kings
                    "KQo", "KJo", "KTo", "K9o",
                    # Offsuited Queens
                    "QJo", "QTo",
                    # Offsuited Jacks
                    "JTo",
                    # Offsuited connectors
                    "T9o",
                    "98o"
                ]
            },
            
            Position.SB: {
                "percentage": 28.50,
                "range_string": "22+, A2s+, K8s+, Q9s+, J9s+, T8s+, 97s+, 86s+, 75s+, 64s+, 54s, A5o+, K9o+, QTo+, JTo",
                "description": "스몰 블라인드 - 버튼보다 타이트",
                "hands": [
                    # 포켓페어
                    "AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66", "55", "44", "33", "22",
                    # Suited Aces
                    "AKs", "AQs", "AJs", "ATs", "A9s", "A8s", "A7s", "A6s", "A5s", "A4s", "A3s", "A2s",
                    # Suited Kings
                    "KQs", "KJs", "KTs", "K9s", "K8s",
                    # Suited Queens
                    "QJs", "QTs", "Q9s",
                    # Suited Jacks
                    "JTs", "J9s",
                    # Suited connectors
                    "T9s", "T8s",
                    "98s", "97s",
                    "87s", "86s",
                    "76s", "75s",
                    "65s", "64s",
                    "54s",
                    # Offsuited
                    "AKo", "AQo", "AJo", "ATo", "A9o", "A8o", "A7o", "A6o", "A5o",
                    "KQo", "KJo", "KTo", "K9o",
                    "QJo", "QTo",
                    "JTo"
                ]
            },
            
            Position.BB: {
                "percentage": 20.00,
                "range_string": "44+, A8s+, K9s+, QTs+, J9s+, T9s, 98s, ATo+, KJo+, QJo",
                "description": "빅 블라인드 - 디펜시브 레인지",
                "hands": [
                    # 포켓페어
                    "AA", "KK", "QQ", "JJ", "TT", "99", "88", "77", "66", "55", "44",
                    # Suited
                    "AKs", "AQs", "AJs", "ATs", "A9s", "A8s",
                    "KQs", "KJs", "KTs", "K9s",
                    "QJs", "QTs",
                    "JTs", "J9s",
                    "T9s",
                    "98s",
                    # Offsuited
                    "AKo", "AQo", "AJo", "ATo",
                    "KQo", "KJo",
                    "QJo"
                ]
            }
        }
    
    def _initialize_calling_ranges(self):
        """콜드콜링 레인지 초기화"""
        self.calling_ranges = {
            # UTG vs CO
            ("UTG", "CO"): {
                "range_string": "QQ-44, AQs-AJs, KQs, JTs, T9s, 98s, AQo+",
                "description": "UTG 오픈에 대한 CO 콜 레인지",
                "hands": [
                    # 포켓페어
                    "QQ", "JJ", "TT", "99", "88", "77", "66", "55", "44",
                    # Suited
                    "AQs", "AJs",
                    "KQs",
                    "JTs",
                    "T9s",
                    "98s",
                    # Offsuited
                    "AKo", "AQo"
                ]
            },
            
            # CO vs BTN
            ("CO", "BTN"): {
                "range_string": "TT-22, ATs, KTs+, QTs+, J9s+, T9s, 98s, 87s, 76s, 65s, 54s, AJo, KJo+",
                "description": "CO 오픈에 대한 BTN 콜 레인지",
                "hands": [
                    # 포켓페어
                    "TT", "99", "88", "77", "66", "55", "44", "33", "22",
                    # Suited
                    "ATs",
                    "KQs", "KJs", "KTs",
                    "QJs", "QTs",
                    "JTs", "J9s",
                    "T9s",
                    "98s",
                    "87s",
                    "76s",
                    "65s",
                    "54s",
                    # Offsuited
                    "AJo",
                    "KQo", "KJo"
                ]
            },
            
            # BTN vs SB
            ("BTN", "SB"): {
                "range_string": "99-22, A9s+, K9s+, Q9s+, J9s+, T8s+, 97s+, 86s+, 75s+, 64s+, 54s, 43s, AJo+, KJo+, QJo+, JTo",
                "description": "BTN 오픈에 대한 SB 콜 레인지",
                "hands": [
                    # 포켓페어
                    "99", "88", "77", "66", "55", "44", "33", "22",
                    # Suited
                    "AKs", "AQs", "AJs", "ATs", "A9s",
                    "KQs", "KJs", "KTs", "K9s",
                    "QJs", "QTs", "Q9s",
                    "JTs", "J9s",
                    "T9s", "T8s",
                    "98s", "97s",
                    "87s", "86s",
                    "76s", "75s",
                    "65s", "64s",
                    "54s",
                    "43s",
                    # Offsuited
                    "AKo", "AQo", "AJo",
                    "KQo", "KJo",
                    "QJo",
                    "JTo"
                ]
            },
            
            # BTN vs BB
            ("BTN", "BB"): {
                "range_string": "88-22, A8s+, K8s+, Q8s+, J8s+, T8s+, 97s+, 86s+, 75s+, 64s+, 53s+, 42s+, ATo+, K9o+, QTo+, JTo, T9o",
                "description": "BTN 오픈에 대한 BB 콜 레인지",
                "hands": [
                    # 포켓페어
                    "88", "77", "66", "55", "44", "33", "22",
                    # Suited
                    "AKs", "AQs", "AJs", "ATs", "A9s", "A8s",
                    "KQs", "KJs", "KTs", "K9s", "K8s",
                    "QJs", "QTs", "Q9s", "Q8s",
                    "JTs", "J9s", "J8s",
                    "T9s", "T8s",
                    "98s", "97s",
                    "87s", "86s",
                    "76s", "75s",
                    "65s", "64s",
                    "54s", "53s",
                    "43s", "42s",
                    # Offsuited
                    "AKo", "AQo", "AJo", "ATo",
                    "KQo", "KJo", "KTo", "K9o",
                    "QJo", "QTo",
                    "JTo",
                    "T9o"
                ]
            }
        }
    
    def get_opening_range(self, position: str) -> Dict:
        """
        포지션별 오픈 레인지 반환
        
        Args:
            position: 포지션 문자열
            
        Returns:
            레인지 정보 딕셔너리
        """
        try:
            pos_enum = Position(position.upper())
            if pos_enum in self.opening_ranges:
                range_data = self.opening_ranges[pos_enum].copy()
                range_data["position"] = position.upper()
                return {
                    "success": True,
                    "data": range_data
                }
            else:
                return {
                    "success": False,
                    "error": f"해당 포지션의 레인지 데이터가 없습니다: {position}"
                }
        except ValueError:
            return {
                "success": False,
                "error": f"잘못된 포지션: {position}",
                "valid_positions": [pos.value for pos in Position]
            }
    
    def get_calling_range(self, raiser_position: str, caller_position: str) -> Dict:
        """
        콜링 레인지 반환
        
        Args:
            raiser_position: 레이즈한 포지션
            caller_position: 콜하는 포지션
            
        Returns:
            콜링 레인지 정보
        """
        key = (raiser_position.upper(), caller_position.upper())
        
        if key in self.calling_ranges:
            range_data = self.calling_ranges[key].copy()
            range_data["raiser_position"] = raiser_position.upper()
            range_data["caller_position"] = caller_position.upper()
            return {
                "success": True,
                "data": range_data
            }
        else:
            return {
                "success": False,
                "error": f"해당 상황의 콜링 레인지 데이터가 없습니다: {raiser_position} vs {caller_position}",
                "available_scenarios": list(self.calling_ranges.keys())
            }
    
    def is_hand_in_range(self, hand: str, position: str, action: str = "open") -> Dict:
        """
        특정 핸드가 레인지에 포함되는지 확인
        
        Args:
            hand: 확인할 핸드
            position: 포지션
            action: 액션 타입 ("open" 또는 "call")
            
        Returns:
            포함 여부 및 상세 정보
        """
        if action == "open":
            range_info = self.get_opening_range(position)
        else:
            # 콜링 레인지는 추후 확장
            return {
                "success": False,
                "error": "콜링 레인지 확인은 아직 구현되지 않았습니다"
            }
        
        if not range_info.get("success"):
            return range_info
        
        hands_in_range = range_info["data"]["hands"]
        hand_upper = hand.upper()
        
        # 정확한 매치 확인
        is_included = hand_upper in hands_in_range
        
        # 레인지 표기법 확인 (예: AKs가 A2s+에 포함되는지)
        # 이 부분은 추후 더 정교하게 구현 가능
        
        return {
            "success": True,
            "hand": hand_upper,
            "position": position.upper(),
            "is_included": is_included,
            "range_percentage": range_info["data"]["percentage"],
            "range_description": range_info["data"]["description"]
        }
    
    def get_all_positions(self) -> List[str]:
        """모든 유효한 포지션 반환"""
        return [pos.value for pos in Position]
    
    def get_range_statistics(self) -> Dict:
        """레인지 통계 정보 반환"""
        stats = {
            "total_positions": len(self.opening_ranges),
            "position_ranges": {},
            "average_range_percentage": 0
        }
        
        total_percentage = 0
        for position, range_data in self.opening_ranges.items():
            pos_name = position.value
            stats["position_ranges"][pos_name] = {
                "percentage": range_data["percentage"],
                "hand_count": len(range_data["hands"]),
                "description": range_data["description"]
            }
            total_percentage += range_data["percentage"]
        
        stats["average_range_percentage"] = round(total_percentage / len(self.opening_ranges), 2)
        
        return stats


if __name__ == "__main__":
    # 테스트
    ranges = PokerRanges()
    
    print("=== 포커 레인지 데이터 테스트 ===")
    
    # 포지션별 오픈 레인지 테스트
    for position in ["UTG", "CO", "BTN"]:
        result = ranges.get_opening_range(position)
        if result["success"]:
            data = result["data"]
            print(f"\n{position} 오픈 레인지:")
            print(f"  퍼센티지: {data['percentage']}%")
            print(f"  핸드 수: {len(data['hands'])}개")
            print(f"  설명: {data['description']}")
            print(f"  레인지: {data['range_string']}")
    
    # 콜링 레인지 테스트
    print(f"\n콜링 레인지 테스트:")
    call_result = ranges.get_calling_range("UTG", "CO")
    if call_result["success"]:
        data = call_result["data"]
        print(f"  시나리오: {data['raiser_position']} vs {data['caller_position']}")
        print(f"  레인지: {data['range_string']}")
        print(f"  핸드 수: {len(data['hands'])}개")
    
    # 통계 정보
    print(f"\n=== 레인지 통계 ===")
    stats = ranges.get_range_statistics()
    print(f"총 포지션 수: {stats['total_positions']}")
    print(f"평균 오픈 퍼센티지: {stats['average_range_percentage']}%")
    
    for pos, info in stats["position_ranges"].items():
        print(f"{pos}: {info['percentage']}% ({info['hand_count']}핸드)")
