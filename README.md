# dongsu API Server

FastAPI 기반 AI Agent 제어 API

## 설치

```bash
cd dashboard/api
pip install -r requirements.txt
```

## 실행

```bash
python3 main.py
# 또는
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## API 엔드포인트

### 기본
- `GET /` - API 상태 확인
- `GET /api/agents` - 모든 에이전트 상태
- `GET /api/agents/{name}` - 특정 에이전트 상태
- `POST /api/agents/{name}/control` - 에이전트 제어

### 트레이딩
- `POST /api/trading/analyze` - 분석 실행
- `GET /api/trading/signals` - 최근 시그널 조회

### 리서치
- `POST /api/research/run` - 리서치 실행

### 온체인
- `POST /api/onchain/run` - 온체인 분석 실행

### 로그/메트릭
- `GET /api/logs/{agent_name}` - 로그 조회
- `GET /api/metrics` - 전체 메트릭

## 예시

```bash
# 에이전트 상태 확인
curl http://localhost:8000/api/agents

# 트레이딩 분석 실행
curl -X POST http://localhost:8000/api/trading/analyze \
  -H "Content-Type: application/json" \
  -d '{"symbol": "BTC"}'

# 에이전트 제어
curl -X POST http://localhost:8000/api/agents/trading/control \
  -H "Content-Type: application/json" \
  -d '{"agent_name": "trading", "action": "stop"}'
```

## 문서

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
