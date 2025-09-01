# Gamji API 문서

Gamji는 표정 인식과 AI 대화 기능을 제공하는 감정 분석 API입니다.

## 📚 문서 목록

### [🚀 설치 및 실행 가이드 (SETUP.md)](./SETUP.md)
- 시스템 요구사항
- 설치 방법
- 실행 방법
- 문제 해결

### [🔌 API 문서 (API.md)](./API.md)
- 모든 API 엔드포인트
- 요청/응답 형식
- 상태 코드
- 사용 예제

### [🗄️ 데이터베이스 스키마 (DATABASE.md)](./DATABASE.md)
- 테이블 구조
- 관계 설정
- 인덱스 정보
- 쿼리 예제

### [🤖 표정 인식 모델 (EMOTION_MODEL.md)](./EMOTION_MODEL.md)
- 모델 아키텍처
- 감정 클래스
- 사용 방법
- 성능 최적화

## 빠른 시작

1. **환경 설정**
   ```bash
   cp .env.example .env
   # .env 파일 편집
   ```

2. **의존성 설치**
   ```bash
   uv sync
   ```

3. **서버 실행**
   ```bash
   uv run fastapi run main.py --reload
   ```

4. **API 테스트**
   ```bash
   curl http://localhost:8000/health
   ```

## 프로젝트 개요

### 주요 기능
- 📸 **표정 분석**: 얼굴 이미지에서 7가지 감정 인식
- 💬 **AI 대화**: 감정 상태에 맞는 AI 응답 생성
- 📊 **히스토리 관리**: 사용자별 감정 및 대화 이력 저장
- 🔑 **디바이스 인증**: 모바일 디바이스 기반 사용자 관리

### 기술 스택
- **Backend**: FastAPI + Uvicorn
- **Database**: MySQL + SQLAlchemy
- **AI Model**: PyTorch + EfficientNet-B0
- **LLM**: OpenAI API
- **Image Processing**: PIL + TorchVision

### 표정 클래스
1. 화남 (Angry)
2. 혐오 (Disgust)
3. 두려움 (Fear)
4. 기쁨 (Happy)
5. 슬픔 (Sad)
6. 놀람 (Surprise)
7. 무표정 (Neutral)

## 라이센스

이 프로젝트는 MIT 라이센스 하에 배포됩니다.