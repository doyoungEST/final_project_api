# Gamji API 설치 및 실행 가이드

## 시스템 요구사항

### 필수 요구사항
- **Python**: 3.11 이상 3.13 미만
- **MySQL**: 5.7 이상 또는 MariaDB 10.3 이상
- **메모리**: 최소 4GB RAM (모델 로드를 위해)
- **저장공간**: 최소 2GB 여유 공간

### 선택 사항
- **GPU**: CUDA 지원 GPU (빠른 추론을 위해)
- **Docker**: 컨테이너 배포용

---

## 프로젝트 구조
```
gamji-api/
├── docs/                    # 문서
│   ├── API.md              # API 문서
│   ├── DATABASE.md         # 데이터베이스 스키마
│   ├── EMOTION_MODEL.md    # 표정 인식 모델 문서
│   └── SETUP.md           # 이 파일
├── llm_service/            # LLM 서비스
│   ├── __init__.py
│   └── openai_llm.py      # OpenAI API 래퍼
├── best.pt                 # 표정 인식 모델 가중치
├── database.py             # 데이터베이스 모델
├── emotion_inference.py    # 표정 인식 모듈
├── main.py                # FastAPI 애플리케이션
├── pyproject.toml         # 프로젝트 설정
├── uv.lock               # 의존성 락 파일
└── README.md
```

---

## 설치 가이드

### 1. 저장소 클론
```bash
git clone <repository-url>
cd gamji-api
```

### 2. UV 설치 (권장)
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 3. 의존성 설치
```bash
# UV 사용 (권장)
uv sync

# 또는 pip 사용
pip install -r requirements.txt
```

### 4. 환경 변수 설정
`.env` 파일을 프로젝트 루트에 생성:

```env
# 데이터베이스 설정
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=gamji_db

# OpenAI API 설정 (llm_service용)
OPENAI_API_KEY=your_openai_api_key
```

### 5. MySQL 데이터베이스 설정
```sql
-- 데이터베이스 생성
CREATE DATABASE gamji_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 사용자 생성 및 권한 부여 (선택사항)
CREATE USER 'gamji_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON gamji_db.* TO 'gamji_user'@'localhost';
FLUSH PRIVILEGES;
```

### 6. 모델 파일 확인
`best.pt` 파일이 프로젝트 루트에 있는지 확인하세요. 이 파일은 표정 인식에 필요한 딥러닝 모델 가중치입니다.

---

## 실행 방법

### 1. 개발 서버 실행
```bash
# UV 사용
uv run fastapi run main.py --reload

# 또는 직접 uvicorn 사용
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2. 프로덕션 실행
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 3. Health Check
서버 실행 후 브라우저에서 확인:
```
http://localhost:8000/health
```

---

## API 문서 확인

### Swagger UI
```
http://localhost:8000/docs
```

### ReDoc
```
http://localhost:8000/redoc
```

---

## 주요 의존성

### 웹 프레임워크
- **FastAPI**: 웹 API 프레임워크
- **Uvicorn**: ASGI 서버

### 데이터베이스
- **SQLAlchemy**: ORM
- **PyMySQL**: MySQL 연결 드라이버

### 머신러닝
- **PyTorch**: 딥러닝 프레임워크 (2.3.1)
- **TorchVision**: 이미지 처리 (0.18.1)
- **Pillow**: 이미지 조작

### 기타
- **OpenAI**: LLM API 클라이언트
- **python-dotenv**: 환경 변수 로드
- **NumPy**: 수치 연산

---

## 문제 해결

### 일반적인 문제

#### 1. 모듈 import 오류
```bash
# Python 경로 확인
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

#### 2. MySQL 연결 오류
- MySQL 서비스가 실행 중인지 확인
- 연결 정보(.env 파일)가 정확한지 확인
- 방화벽 설정 확인

#### 3. PyTorch/CUDA 문제
```bash
# CPU 버전으로 재설치
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# CUDA 버전 (GPU 있을 때)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

#### 4. 메모리 부족
- 시스템 메모리 확인 (최소 4GB)
- 다른 프로세스 종료
- 스왑 메모리 증설

### 로그 확인
서버 실행 시 상세한 로그가 출력됩니다:
- INFO: 정상 동작 로그
- WARNING: 주의사항 로그  
- ERROR: 오류 로그

---

## 배포 고려사항

### Docker 배포 (권장)
1. Dockerfile 작성
2. 환경 변수를 Docker secret으로 관리
3. 데이터베이스는 별도 컨테이너로 분리

### 보안 설정
- API 키는 환경 변수로 관리
- HTTPS 사용 (프로덕션 환경)
- CORS 설정 검토
- 데이터베이스 연결 암호화

### 성능 최적화
- 적절한 워커 수 설정
- 데이터베이스 연결 풀 설정
- GPU 사용 (가능한 경우)
- 로드 밸런서 사용

---

## 개발 환경 설정

### 코드 포매팅
```bash
# Black 설치 및 사용
pip install black
black .

# isort로 import 정렬
pip install isort
isort .
```

### 린팅
```bash
# flake8 설치 및 사용
pip install flake8
flake8 .
```

### 테스트
```bash
# pytest 설치 및 실행
pip install pytest
pytest
```