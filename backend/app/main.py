"""서버 시작점.

실행: backend 폴더에서  .venv\\Scripts\\uvicorn app.main:app --reload
배포: frontend/dist(만든 화면)가 있으면 같은 서버가 화면도 보낸다.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

from . import auth, config, db
from .routers import auto_orders, holdings, market, mock, stocks, watchlist

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    with db.connect() as conn:
        result = auth.ensure_admin_from_env(conn)
    if result != "skip":
        # 비밀번호는 절대 찍지 않는다
        log.info("관리자 계정 확인: %s", result)
    yield


app = FastAPI(title="TickrPilot", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    if config.COOKIE_SECURE:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


# 로그인 API (로그인 없이 쓸 수 있는 유일한 API)
app.include_router(auth.router)

# 데이터 API: 모두 로그인 필요
app.include_router(stocks.router, dependencies=[Depends(auth.require_login)])
app.include_router(market.router, dependencies=[Depends(auth.require_login)])
app.include_router(watchlist.router, dependencies=[Depends(auth.require_login)])
app.include_router(holdings.router, dependencies=[Depends(auth.require_login)])
app.include_router(mock.router, dependencies=[Depends(auth.require_login)])
app.include_router(auto_orders.router, dependencies=[Depends(auth.require_login)])


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str):
    """만든 화면 파일을 보낸다. 없는 주소는 index.html (화면 안에서 길을 찾는다)."""
    if path == "api" or path.startswith("api/"):
        raise HTTPException(404, "없는 주소예요")
    dist = config.FRONTEND_DIST.resolve()
    index = dist / "index.html"
    if not index.is_file():
        raise HTTPException(404, "화면 파일이 없어요 (frontend에서 npm run build)")
    if path:
        target = (dist / path).resolve()
        # dist 바깥 파일은 절대 보내지 않는다 (../ 같은 주소 막기)
        if target.is_relative_to(dist) and target.is_file():
            headers = {"Cache-Control": "public, max-age=31536000, immutable"} if path.startswith("assets/") else None
            return FileResponse(target, headers=headers)
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
