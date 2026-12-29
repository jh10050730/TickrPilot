"""서버 시작점.

실행: backend 폴더에서  .venv\\Scripts\\uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from . import auth, db
from .routers import auto_orders, holdings, market, mock, stocks, watchlist


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="TickrPilot", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

# 로그인 API (로그인 없이 쓸 수 있는 유일한 API)
app.include_router(auth.router)

# 데이터 API: 모두 로그인 필요
app.include_router(stocks.router, dependencies=[Depends(auth.require_login)])
app.include_router(market.router, dependencies=[Depends(auth.require_login)])
app.include_router(watchlist.router, dependencies=[Depends(auth.require_login)])
app.include_router(holdings.router, dependencies=[Depends(auth.require_login)])
app.include_router(mock.router, dependencies=[Depends(auth.require_login)])
app.include_router(auto_orders.router, dependencies=[Depends(auth.require_login)])
