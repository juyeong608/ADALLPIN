# CLAUDE.md

## 실행 방법

### 백엔드

```bash
uv sync                      # 최초 1회 또는 의존성 변경 시
uv run python run_server.py  # 백엔드 서버 실행
```

### 프론트엔드

```bash
cd frontend
npm install                  # 최초 1회 또는 package.json 변경 시
npm run dev                  # 프론트엔드 개발 서버 실행
```

### 접속 URL

- 프론트엔드: http://localhost:5173/
- 백엔드 API: http://localhost:8000/
- API 문서: http://localhost:8000/docs

## Git Commit Convention

커밋 메시지는 반드시 아래 형식을 따른다.

```
<type>: <설명>
```

### 규칙

- 콜론(`:`) 앞에는 **type만** 명시한다. scope `()` 는 사용하지 않는다.
- 설명은 한글로 작성하며, 명사형 종결("-구현", "-추가", "-수정", "-해결", "-삭제", "-개선")을 사용한다.
- 설명에 모듈/에이전트/영역명을 자연스럽게 포함시킨다.
- 제목은 50자 이내로 작성한다.
- 본문이 필요한 경우 제목과 한 줄 공백 후 작성한다.
- `Co-Authored-By` 줄은 추가하지 않는다.

### Type 목록

| type | 용도 |
|---|---|
| feat | 새로운 기능 추가 |
| fix | 버그 수정 |
| docs | 문서 변경 (README, 주석 등) |
| style | 코드 포맷팅, 세미콜론 등 (동작 변경 없음) |
| refactor | 기능 변경 없는 코드 구조 개선 |
| test | 테스트 추가·수정 |
| chore | 빌드, 설정, 패키지 등 잡일 |
| perf | 성능 개선 |
| ci | CI/CD 파이프라인 변경 |
| build | 빌드 시스템·외부 의존성 변경 |
| revert | 이전 커밋 되돌리기 |

### 예시

```
feat: cognitive 에이전트 3-depth 의도분류 구현
fix: 토큰 만료 시 크래시 해결
docs: API 사용법 추가
style: 들여쓰기 통일
refactor: 인증 로직 분리
test: 회원가입 유닛테스트 추가
chore: eslint 설정 업데이트
perf: 쿼리 인덱스 최적화
ci: GitHub Actions 워크플로우 수정
build: webpack 5 마이그레이션
revert: feat: 로그인 API 구현
```

## 기술 부채 추적

- 목업 데이터, 임시 에러 무시(`try/except pass`), 하드코딩 값 등 임시 처리를 구현하면 `docs/TECH_DEBT.md`에 아래 형식으로 기록한다.
- 해당 임시 처리를 실제 구현으로 교체하면 `docs/TECH_DEBT.md`에서 해당 항목을 삭제한다.
- 항목이 모두 삭제되어 테이블이 비면 헤더만 남겨둔다.

### 기록 형식

| 파일 | 줄 | 내용 | 이유 | 날짜 |
|------|-----|------|------|------|
