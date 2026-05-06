import os
import asyncio
from pathlib import Path
from typing import Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from config import get_settings
from database import (
    init_db, get_project_by_url, create_project,
    update_project_analysis, get_chat_history, add_chat_message
)
from repo_analyzer import (
    clone_repo, get_directory_tree, get_code_files,
    detect_tech_stack, extract_file_summaries
)
from llm_service import analyze_project, chat_stream

settings = get_settings()
os.makedirs(settings.CLONE_DIR, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="Project Helper API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RepoRequest(BaseModel):
    repo_url: str

class ChatRequest(BaseModel):
    project_id: int
    message: str

class ChatMessage(BaseModel):
    role: str
    content: str

analysis_progress = {}

@app.post("/api/analyze")
async def analyze_repository(request: RepoRequest, background_tasks: BackgroundTasks):
    """开始分析仓库"""
    repo_url = request.repo_url.strip()

    if not repo_url.startswith(("https://github.com/", "http://github.com/")):
        raise HTTPException(status_code=400, detail="仅支持 GitHub 仓库")

    # 检查缓存
    existing = await get_project_by_url(repo_url)
    if existing and existing["status"] == "completed":
        return {
            "id": existing["id"],
            "repo_name": existing["repo_name"],
            "status": "completed",
            "cached": True
        }

    repo_name = repo_url.rstrip('/').split('/')[-1].replace('.git', '')

    if existing:
        project_id = existing["id"]
    else:
        project_id = await create_project(repo_url, repo_name)

    analysis_progress[project_id] = {"status": "cloning", "message": "正在克隆仓库..."}

    # 后台执行分析
    background_tasks.add_task(run_analysis, project_id, repo_url, repo_name)

    return {
        "id": project_id,
        "repo_name": repo_name,
        "status": "analyzing",
        "cached": False
    }

@app.get("/api/analysis/{project_id}/progress")
async def get_analysis_progress(project_id: int):
    """获取分析进度"""
    progress = analysis_progress.get(project_id, {"status": "unknown", "message": ""})
    return progress

@app.get("/api/analysis/{project_id}")
async def get_analysis_result(project_id: int):
    """获取分析结果"""
    # 这里简化处理，实际应该通过 project_id 查询
    # 由于我们使用 repo_url 作为唯一标识，这里需要调整
    # 暂时返回空，前端可以通过 repo_url 获取
    return {"status": "ok"}

@app.post("/api/analysis/{project_id}/chat")
async def chat_with_project(project_id: int, request: ChatRequest):
    """与项目进行对话"""
    # 获取项目信息
    # 简化处理：直接进行流式对话
    messages = [{"role": "user", "content": request.message}]

    async def event_generator():
        full_response = ""
        async for chunk in chat_stream(messages):
            full_response += chunk
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"
        await add_chat_message(project_id, "user", request.message)
        await add_chat_message(project_id, "assistant", full_response)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )

@app.get("/api/analysis/{project_id}/chat/history")
async def get_chat_history_endpoint(project_id: int):
    """获取聊天历史"""
    history = await get_chat_history(project_id)
    return {"history": history}

async def run_analysis(project_id: int, repo_url: str, repo_name: str):
    """后台运行分析任务"""
    try:
        # 1. 克隆仓库
        analysis_progress[project_id] = {"status": "cloning", "message": "正在克隆仓库..."}
        await asyncio.sleep(0.5)
        local_path = clone_repo(repo_url, settings.CLONE_DIR)

        # 2. 检测技术栈
        analysis_progress[project_id] = {"status": "detecting", "message": "正在检测技术栈..."}
        await asyncio.sleep(0.5)
        tech_stack = detect_tech_stack(local_path)

        # 3. 生成目录树
        analysis_progress[project_id] = {"status": "scanning", "message": "正在扫描目录结构..."}
        await asyncio.sleep(0.5)
        directory_tree = get_directory_tree(local_path)

        # 4. 获取代码文件
        analysis_progress[project_id] = {"status": "reading", "message": "正在读取代码文件..."}
        await asyncio.sleep(0.5)
        code_files = get_code_files(local_path, settings.MAX_FILES_TO_ANALYZE)
        file_summaries = extract_file_summaries(code_files)

        # 5. AI 分析
        analysis_progress[project_id] = {"status": "analyzing", "message": "AI 正在分析源码..."}
        sections = await analyze_project(repo_name, tech_stack, directory_tree, file_summaries)

        # 6. 保存结果
        analysis_progress[project_id] = {"status": "saving", "message": "正在保存分析结果..."}
        await update_project_analysis(project_id, sections)
        analysis_progress[project_id] = {"status": "completed", "message": "分析完成！"}

    except Exception as e:
        analysis_progress[project_id] = {"status": "error", "message": f"分析失败: {str(e)}"}

@app.get("/api/projects")
async def list_projects():
    """列出所有分析过的项目"""
    import aiosqlite
    from database import DB_PATH

    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, repo_url, repo_name, status, created_at FROM projects ORDER BY updated_at DESC"
        ) as cursor:
            rows = await cursor.fetchall()
            return {"projects": [dict(row) for row in rows]}

@app.get("/api/projects/{project_id}")
async def get_project(project_id: int):
    """获取项目详情"""
    import aiosqlite
    from database import DB_PATH

    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="项目不存在")
            return dict(row)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
