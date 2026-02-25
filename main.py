"""
dongsu-api-server
FastAPI 기반 에이전트 제어 API
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
import os
import sys
import json

# 부모 디렉토리에서 에이전트 임포트
sys.path.append('/root/.openclaw/workspace/agents/trading')
sys.path.append('/root/.openclaw/workspace/agents/research')
sys.path.append('/root/.openclaw/workspace/agents/onchain')

app = FastAPI(
    title="dongsu Agent API",
    description="AI Agent Control API",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 특정 도메인으로 제한
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ 모델 정의 ============

class AgentStatus(BaseModel):
    name: str
    status: str  # "running", "stopped", "error"
    last_run: Optional[str]
    next_run: Optional[str]
    logs: List[str]

class TradingSignal(BaseModel):
    symbol: str
    type: str  # "BUY", "SELL"
    price: float
    target: float
    stop: float
    confidence: int
    timestamp: str
    reason: str

class AnalysisRequest(BaseModel):
    symbol: str
    timeframe: Optional[str] = "1h"

class AgentControlRequest(BaseModel):
    agent_name: str
    action: str  # "start", "stop", "restart"

# ============ 전역 상태 ============

agent_status = {
    "trading": AgentStatus(
        name="Trading Agent",
        status="running",
        last_run=datetime.now().isoformat(),
        next_run=None,
        logs=["Agent initialized"]
    ),
    "research": AgentStatus(
        name="Research Agent",
        status="running",
        last_run=datetime.now().isoformat(),
        next_run=None,
        logs=["Agent initialized"]
    ),
    "onchain": AgentStatus(
        name="On-Chain Agent",
        status="running",
        last_run=datetime.now().isoformat(),
        next_run=None,
        logs=["Agent initialized"]
    )
}

recent_signals: List[TradingSignal] = []

# ============ API 엔드포인트 ============

@app.get("/")
async def root():
    return {
        "message": "dongsu Agent API",
        "version": "1.0.0",
        "status": "online",
        "agents": list(agent_status.keys())
    }

@app.get("/api/agents", response_model=Dict[str, AgentStatus])
async def get_agents():
    """모든 에이전트 상태 조회"""
    return agent_status

@app.get("/api/agents/{agent_name}", response_model=AgentStatus)
async def get_agent(agent_name: str):
    """특정 에이전트 상태 조회"""
    if agent_name not in agent_status:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent_status[agent_name]

@app.post("/api/agents/{agent_name}/control")
async def control_agent(agent_name: str, request: AgentControlRequest):
    """에이전트 제어 (start/stop/restart)"""
    if agent_name not in agent_status:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent = agent_status[agent_name]
    
    if request.action == "start":
        agent.status = "running"
        agent.logs.append(f"[{datetime.now().isoformat()}] Agent started")
    elif request.action == "stop":
        agent.status = "stopped"
        agent.logs.append(f"[{datetime.now().isoformat()}] Agent stopped")
    elif request.action == "restart":
        agent.status = "running"
        agent.logs.append(f"[{datetime.now().isoformat()}] Agent restarted")
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    return {"status": "success", "agent": agent_name, "action": request.action}

@app.post("/api/trading/analyze")
async def analyze_trading(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """트레이딩 분석 실행"""
    try:
        from core import TradingAgent
        
        agent = TradingAgent()
        result = agent.analyze(request.symbol)
        
        # 시그널 저장
        for signal in result.get('signals', []):
            recent_signals.append(TradingSignal(
                symbol=signal.symbol,
                type=signal.signal_type.value.upper(),
                price=signal.price,
                target=signal.target_price,
                stop=signal.stop_loss,
                confidence=int(signal.confidence * 100),
                timestamp=datetime.fromtimestamp(signal.timestamp / 1000).isoformat(),
                reason=signal.reason
            ))
        
        # 상태 업데이트
        agent_status["trading"].last_run = datetime.now().isoformat()
        agent_status["trading"].logs.append(
            f"[{datetime.now().isoformat()}] Analyzed {request.symbol}: {len(result.get('signals', []))} signals"
        )
        
        return {
            "status": "success",
            "symbol": request.symbol,
            "signals_count": len(result.get('signals', [])),
            "current_price": result.get('current_price'),
            "journal_path": result.get('journal_path')
        }
        
    except Exception as e:
        agent_status["trading"].status = "error"
        agent_status["trading"].logs.append(f"[{datetime.now().isoformat()}] Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/trading/signals", response_model=List[TradingSignal])
async def get_signals(limit: int = 10):
    """최근 트레이딩 시그널 조회"""
    return recent_signals[-limit:]

@app.post("/api/research/run")
async def run_research(background_tasks: BackgroundTasks):
    """리서치 실행"""
    try:
        from core import ResearchAgent
        
        agent = ResearchAgent()
        report_path = agent.run_daily_research()
        
        agent_status["research"].last_run = datetime.now().isoformat()
        agent_status["research"].logs.append(
            f"[{datetime.now().isoformat()}] Research completed: {report_path}"
        )
        
        return {
            "status": "success",
            "report_path": report_path
        }
        
    except Exception as e:
        agent_status["research"].status = "error"
        agent_status["research"].logs.append(f"[{datetime.now().isoformat()}] Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/onchain/run")
async def run_onchain(background_tasks: BackgroundTasks):
    """온체인 분석 실행"""
    try:
        from core import OnChainAgent
        
        agent = OnChainAgent()
        report_path = agent.run_analysis()
        
        agent_status["onchain"].last_run = datetime.now().isoformat()
        agent_status["onchain"].logs.append(
            f"[{datetime.now().isoformat()}] On-chain analysis completed: {report_path}"
        )
        
        return {
            "status": "success",
            "report_path": report_path
        }
        
    except Exception as e:
        agent_status["onchain"].status = "error"
        agent_status["onchain"].logs.append(f"[{datetime.now().isoformat()}] Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/logs/{agent_name}")
async def get_logs(agent_name: str, lines: int = 50):
    """에이전트 로그 조회"""
    if agent_name not in agent_status:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return {
        "agent": agent_name,
        "logs": agent_status[agent_name].logs[-lines:]
    }

@app.get("/api/metrics")
async def get_metrics():
    """전체 메트릭 조회"""
    return {
        "active_agents": sum(1 for a in agent_status.values() if a.status == "running"),
        "total_signals": len(recent_signals),
        "last_update": datetime.now().isoformat(),
        "agents": {name: {"status": a.status, "last_run": a.last_run} 
                  for name, a in agent_status.items()}
    }

# ============ 실행 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
