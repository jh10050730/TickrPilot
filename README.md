# TICKER — 부모님용 주식 모아보기

가족 전용, 조회 전용 주식 정보 웹앱입니다. 매매·예측 기능은 없습니다.

## 처음 한 번 준비

```powershell
# 서버
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python scripts\set_password.py   # 가족 비밀번호 정하기 (.env에 해시로 저장)

# 화면
cd ..\frontend
npm install
```

## 실행 (창 2개)

```powershell
# 창 1: 서버
cd backend
.\.venv\Scripts\uvicorn app.main:app --reload

# 창 2: 화면
cd frontend
npm run dev
```

컴퓨터에서 http://localhost:5173 을 엽니다. 휴대폰은 같은 와이파이에서 `npm run dev`가 보여주는 Network 주소로 엽니다.

## 확인용 명령

```powershell
cd backend
.\.venv\Scripts\python -m pytest -q           # 테스트
.\.venv\Scripts\python scripts\check_fdr.py   # 주가 데이터가 받아지는지 확인
```

## 주의

- `.env`(비밀번호 해시, 비밀키)와 DB 파일은 GitHub에 올리지 않습니다. 이 저장소는 공개입니다.
