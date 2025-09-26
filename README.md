# 포커 AI MCP 서버

실전 포커 전략 분석을 위한 MCP(Model Context Protocol) 서버입니다.

## 기능

### Phase 1: 기본 포커 엔진
- 카드 파싱 및 핸드 분석
- 포지션별 레인지 데이터
- 대소문자 무관 핸드 입력 처리

### Phase 2: 핸드 평가 엔진
- 스트리트별 핸드 평가 (프리플롭/플롭/턴/리버)
- 정확한 포커 핸드 랭킹 시스템
- 조합 최적화 알고리즘

### Phase 3: 전략적 의사결정 엔진
- 팟 오즈 계산 및 승률 기반 의사결정
- 포지션별 전략적 플레이 조정
- 베팅 사이징 최적화
- 3가지 어드밴티지 분석 (Card, Position, Skill)

### Phase 4: 고급 포커 전략 기능
- 상대방 레인지 추정 및 레인지 vs 레인지 분석
- 블러프 캐치 상황 분석 (MDF 계산)
- 베팅 패턴 분석 및 텔 감지
- 보드 텍스처 분석 (드로우 가능성, 보드 연결성)
- 멀티웨이 팟 전략
- 아웃츠 및 확률 계산

## 파일 구조

```
poker-ai-mcp/
├── main.py                 # MCP 서버 메인 파일
├── poker_engine.py         # 기본 포커 엔진
├── poker_ranges.py         # 포지션별 레인지 데이터
├── strategy_engine.py      # 전략적 의사결정 엔진
├── advanced_strategy.py    # 고급 포커 전략 기능
├── requirements.txt        # Python 의존성
└── FASTMCP_DEPLOYMENT_GUIDE.md  # 배포 가이드
```

## 설치 및 실행

1. 의존성 설치:
```bash
pip install -r requirements.txt
```

2. MCP 서버 실행:
```bash
python main.py
```

## MCP 도구들

### 기본 도구
- `parse_hand`: 포커 핸드 파싱 및 분석
- `get_opening_range`: 포지션별 오픈 레인지
- `analyze_hand_strength`: 핸드 강도 분석
- `get_calling_range`: 콜링 레인지 분석

### 전략 도구
- `evaluate_hand_strength`: 스트리트별 핸드 강도 평가
- `analyze_poker_situation`: 포커 상황 종합 분석
- `calculate_pot_odds`: 팟 오즈 계산
- `get_betting_recommendation`: 베팅 사이징 추천
- `analyze_3bet_defense`: 3베팅 상황 대응 전략

### 고급 도구
- `estimate_opponent_range`: 상대방 레인지 추정
- `analyze_bluff_catch`: 블러프 캐치 상황 분석
- `analyze_board_texture`: 보드 텍스처 분석
- `get_multiway_strategy`: 멀티웨이 팟 전략
- `calculate_outs_and_odds`: 아웃츠 및 확률 계산

## 기술 스택

- Python 3.8+
- MCP (Model Context Protocol)
- FastMCP (선택적 배포)

## 라이선스

MIT License
