# 배포하기 (Render)

서버 하나가 화면(`frontend/dist`)과 API를 함께 보낸다. `Dockerfile`과 `render.yaml`이 준비돼 있다.

## 처음 한 번
1. [render.com](https://render.com)에 GitHub 계정으로 가입한다.
2. **New → Blueprint** → 이 저장소(TickrPilot)를 고른다. `render.yaml`을 읽어 서비스를 만든다.
3. 물어보는 환경 변수를 채운다.
   - `ADMIN_USERNAME`: 관리자 아이디 (한글 안 됨, 4글자 이상)
   - `ADMIN_PASSWORD`: 관리자 비밀번호 (한글 안 됨, 6글자 이상). 다른 곳에서 쓰지 않는 새 비밀번호로.
   - `ADMIN_NAME`: 화면에 보일 이름 (한글 가능)
   - `SECRET_KEY`는 Render가 자동으로 만든다.
4. 배포가 끝나면 `https://tickrpilot-xxxx.onrender.com` 같은 주소가 생긴다.

## 무료 요금제에서 알아 둘 것
- **다시 시작하거나 새로 배포하면 DB가 지워진다.** 관리자 계정은 환경 변수로 다시 만들어지지만, 가족 계정·내 종목·모의 투자 기록은 사라진다. 시험용으로만 쓴다.
- 15분 동안 아무도 안 쓰면 잠들고, 다시 열 때 30초~1분 걸린다.
- 계속 쓰려면 유료 인스턴스 + Persistent Disk를 붙이고, 디스크를 `/app/data`에 연결한다 (`DB_PATH=/app/data/ticker.db`).

## 보안 설정 (이미 켜져 있음)
- `COOKIE_SECURE=true`: 로그인 쿠키는 HTTPS에서만 보낸다.
- 보안 헤더: 다른 사이트 안에 넣어 보여 주기 막기, HTTPS 강제 등.
- 로그인 잠금: 한 IP에서 5번, 한 아이디가 10번 틀리면 10분 잠금.
