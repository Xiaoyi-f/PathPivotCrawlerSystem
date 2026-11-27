"""
FastAPI 入口

启动：
  uvicorn main:app --port 8000
或：
  python main.py

说明：不用 --reload。Windows 下 uvicorn 的 reload 会「父进程绑端口后关闭、再 spawn
子进程重新绑定」，这个间隙若撞上残留的 TIME_WAIT 连接会报 WinError 10013（访问套接字
权限被拒）。去掉 reload 后 uvicorn 会正常复用端口，避免此问题。

接口文档（自动生成）：
  http://localhost:8000/docs
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.logs import router as logs_router
from app.api.routes import router
from app.state import scheduler


@asynccontextmanager
async def lifespan(_app):
    """应用生命周期：启动定时调度引擎，关闭时停止"""
    scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(
    title="PathPivot CrawlerBackend",
    description="景枢知途 · 求职者端 —— JD 爬虫后台（Source -> Crawl -> Clean -> 结构化）",
    version="1.0.0",
    lifespan=lifespan,
)

# 跨域：前端生产走同域反代（/api -> 8000），实际不触发跨域；此处仅作开发期直连兜底，
# allow_origins 收敛到前端开发端口，避免通配 + 凭证组合的安全隐患
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8848", "http://127.0.0.1:8848"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=3600,
)

app.include_router(router)
app.include_router(logs_router)


@app.get("/")
async def root():
    return {"message": "PathPivot CrawlerBackend", "docs": "/docs"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
