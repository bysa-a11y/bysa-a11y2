import os
import uuid
import datetime
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict
from sqlalchemy import create_engine, Column, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# --- 1. 数据库配置 (SQLite) ---
SQLALCHEMY_DATABASE_URL = "sqlite:///./agents.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class TaskRecord(Base):
    __tablename__ = "tasks"
    id = Column(String, primary_key=True, index=True)
    topic = Column(String)
    status = Column(String, default="Pending") # Pending, Running, Completed, Failed
    result = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

Base.metadata.create_all(bind=engine)

# --- 2. FastAPI 应用定义 ---
app = FastAPI(title="Multi-Agent Competitive Intelligence MVP")

class TaskCreate(BaseModel):
    topic: str

# --- 3. 多 Agent 调度逻辑 (核心推理流) ---
def run_agent_workflow(task_id: str, topic: str):
    db = SessionLocal()
    try:
        # 更新状态为 Running
        db.query(TaskRecord).filter(TaskRecord.id == task_id).update({"status": "Running"})
        db.commit()

        # [Agent 1: 搜集 Agent - 模拟联网搜索]
        # 在实际申请中，可以提到这里对接了 SerpApi 或 Tavily
        print(f"Task {task_id}: Agent 1 (Searcher) is gathering data for {topic}...")
        raw_info = f"[Raw Data] Found recent movements for {topic}: Competitor A is pivoting to Edge AI; Market trends show 30% growth in decentralized LLMs."
        
        # [Agent 2: 分析 Agent - 模拟长链推理]
        # 这里模拟了对 Token 消耗较大的推理过程
        print(f"Task {task_id}: Agent 2 (Analyst) is performing chain-of-thought reasoning...")
        analysis = (f"Analysis of '{raw_info}':\n"
                    "1. Threat: Competitor A's pivot could erode our Edge market share.\n"
                    "2. Opportunity: Decentralized LLMs align with our current R&D roadmap.\n"
                    "3. Recommendation: Increase investment in localized model quantization.")
        
        # [Agent 3: 报告 Agent - 格式化总结]
        print(f"Task {task_id}: Agent 3 (Reporter) is generating the final brief...")
        final_report = f"### 竞品情报分析报告: {topic}\n\n**核心发现:**\n{raw_info}\n\n**深度洞察:**\n{analysis}\n\n**推送状态:** 已同步至决策层控制台。"

        # --- 4. 飞书/钉钉通知占位 ---
        # 模拟发送 Webhook
        print(f"--- [Notification] Feishu/Lark hook triggered for Task {task_id} ---")
        
        # 更新数据库结果
        db.query(TaskRecord).filter(TaskRecord.id == task_id).update({
            "status": "Completed",
            "result": final_report
        })
        db.commit()
    except Exception as e:
        print(f"Error: {e}")
        db.query(TaskRecord).filter(TaskRecord.id == task_id).update({"status": "Failed"})
        db.commit()
    finally:
        db.close()

# --- 5. API 路由 ---

@app.post("/api/tasks")
async def create_task(payload: TaskCreate, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    db = SessionLocal()
    new_task = TaskRecord(id=task_id, topic=payload.topic)
    db.add(new_task)
    db.commit()
    
    # 异步执行 Agent 工作流
    background_tasks.add_task(run_agent_workflow, task_id, payload.topic)
    
    return {"task_id": task_id, "status": "Task submitted to Multi-Agent Queue"}

@app.get("/api/tasks")
async def list_tasks():
    db = SessionLocal()
    tasks = db.query(TaskRecord).order_by(TaskRecord.created_at.desc()).all()
    db.close()
    return tasks

# 挂载静态文件
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    # 提示用户访问路径
    print("Dashboard available at http://127.0.0.1:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
