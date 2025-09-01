# Gamji API 문서

## 개요
Gamji는 표정 인식과 AI 대화 기능을 제공하는 감정 분석 API입니다.

## Base URL
```
http://localhost:8000
```

## 인증
모든 API 호출에는 `device_key`가 필요합니다.

---

## API 엔드포인트

### 1. Health Check
서버 상태를 확인합니다.

**GET** `/health`

**응답**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00.000000"
}
```

---

### 2. 디바이스 등록/확인
디바이스 키를 등록하거나 기존 사용자인지 확인합니다.

**POST** `/api/devicekey`

**요청 본문**
```json
{
  "key": "device-unique-key"
}
```

**응답**
```json
{
  "status": "saved" | "exists",
  "message": "상태 메시지"
}
```

**상태 코드**
- `200`: 성공
- `400`: 잘못된 요청 (키 누락)
- `500`: 서버 오류

---

### 3. 표정 분석
업로드된 이미지의 표정을 분석하고 AI 메시지를 생성합니다.

**POST** `/api/faceexpression`

**요청 (multipart/form-data)**
- `file`: 이미지 파일 (required)
- `device_key`: 디바이스 키 (required)

**응답**
```json
{
  "success": true,
  "expression": 4,
  "llm_message": "AI가 생성한 메시지",
  "error_message": null
}
```

**표정 코드**
- `1`: 화남 (Angry)
- `2`: 혐오 (Disgust)
- `3`: 두려움 (Fear)
- `4`: 기쁨 (Happy)
- `5`: 슬픔 (Sad)
- `6`: 놀람 (Surprise)
- `7`: 무표정 (Neutral)

**상태 코드**
- `200`: 성공
- `400`: 잘못된 파일 형식
- `404`: 등록되지 않은 디바이스
- `500`: 서버 오류

---

### 4. 대화 처리
표정 분석 후 이어지는 대화를 처리합니다.

**POST** `/api/speak`

**요청 본문**
```json
{
  "message": "사용자 메시지",
  "device_key": "device-unique-key"
}
```

**응답**
```json
{
  "message": "AI 응답 메시지"
}
```

**상태 코드**
- `200`: 성공
- `400`: 메시지 누락 또는 디바이스 키 누락
- `404`: 등록되지 않은 디바이스 또는 표정 히스토리 없음
- `500`: 서버 오류

---

### 5. 표정 히스토리 조회
디바이스의 표정 히스토리를 조회합니다.

**GET** `/api/emotion-history/{device_key}`

**응답**
```json
{
  "success": true,
  "data": [
    {
      "emotion": 4,
      "date": "2024-01-01T10:00:00.000000",
      "last_conversation": "마지막 대화 내용"
    }
  ],
  "error_message": null
}
```

**상태 코드**
- `200`: 성공
- `404`: 등록되지 않은 디바이스
- `500`: 서버 오류

---

## 오류 응답 형식
```json
{
  "detail": "오류 메시지"
}
```

## 사용 플로우
1. `/api/devicekey`로 디바이스 등록
2. `/api/faceexpression`으로 표정 분석 및 첫 AI 메시지 받기
3. `/api/speak`로 대화 계속하기
4. `/api/emotion-history/{device_key}`로 히스토리 조회