# 데이터베이스 스키마 문서

## 개요
Gamji API는 MySQL 데이터베이스를 사용하여 사용자, 표정 히스토리, 대화 이력을 관리합니다.

## 데이터베이스 연결
- **엔진**: MySQL + PyMySQL
- **ORM**: SQLAlchemy
- **연결 URL**: `mysql+pymysql://{user}:{password}@{host}:{port}/{database}`
---

## 테이블 구조

### 1. users 테이블
사용자 디바이스 정보를 저장합니다.

```sql
CREATE TABLE users (
    device_key VARCHAR(255) PRIMARY KEY,
    last_access_date DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_device_key (device_key)
);
```

**필드 설명**
- `device_key`: 디바이스 고유 식별키 (Primary Key)
- `last_access_date`: 마지막 접속 일시
- `created_at`: 계정 생성 일시

---

### 2. emotion_histories 테이블
표정 분석 결과 히스토리를 저장합니다.

```sql
CREATE TABLE emotion_histories (
    id VARCHAR(255) PRIMARY KEY,
    device_key VARCHAR(255) NOT NULL,
    emotion INT NOT NULL,
    date DATETIME NOT NULL,
    INDEX idx_id (id),
    INDEX idx_device_key (device_key),
    INDEX idx_date (date),
    FOREIGN KEY (device_key) REFERENCES users(device_key) ON DELETE CASCADE,
    CHECK (emotion >= 1 AND emotion <= 7)
);
```

**필드 설명**
- `id`: 표정 히스토리 고유 ID (UUID)
- `device_key`: 사용자 디바이스 키 (Foreign Key)
- `emotion`: 감지된 표정 코드 (1-7)
- `date`: 표정 분석 일시

**표정 코드**
- `1`: 화남 (Angry)
- `2`: 혐오 (Disgust)
- `3`: 두려움 (Fear)
- `4`: 기쁨 (Happy)
- `5`: 슬픔 (Sad)
- `6`: 놀람 (Surprise)
- `7`: 무표정 (Neutral)

---

### 3. conversations 테이블
사용자와 AI 간의 대화 이력을 저장합니다.

```sql
CREATE TABLE conversations (
    id VARCHAR(255) PRIMARY KEY,
    emotion_history_id VARCHAR(255) NOT NULL,
    sender VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    timestamp DATETIME NOT NULL,
    INDEX idx_id (id),
    INDEX idx_emotion_history_id (emotion_history_id),
    INDEX idx_timestamp (timestamp),
    FOREIGN KEY (emotion_history_id) REFERENCES emotion_histories(id) ON DELETE CASCADE,
    CHECK (sender IN ('user', 'assistant'))
);
```

**필드 설명**
- `id`: 대화 고유 ID (UUID)
- `emotion_history_id`: 연결된 표정 히스토리 ID (Foreign Key)
- `sender`: 메시지 발신자 (`user` 또는 `assistant`)
- `content`: 대화 내용
- `timestamp`: 메시지 발송 일시

---

## 관계 (Relationships)

### 1:N 관계
```
users (1) ←→ (N) emotion_histories
emotion_histories (1) ←→ (N) conversations
```

### Cascade 삭제
- 사용자 삭제 시 → 모든 표정 히스토리 삭제
- 표정 히스토리 삭제 시 → 모든 관련 대화 삭제

---

## 인덱스
효율적인 쿼리를 위한 인덱스 설정:

- `users.device_key` (Primary Key + Index)
- `emotion_histories.id` (Primary Key + Index)  
- `emotion_histories.device_key` (Foreign Key + Index)
- `emotion_histories.date` (Index for 시간순 정렬)
- `conversations.id` (Primary Key + Index)
- `conversations.emotion_history_id` (Foreign Key + Index)
- `conversations.timestamp` (Index for 시간순 정렬)

---

## 자주 사용되는 쿼리

### 1. 최신 표정 히스토리 조회
```sql
SELECT * FROM emotion_histories 
WHERE device_key = 'user_device_key' 
ORDER BY date DESC 
LIMIT 1;
```

### 2. 특정 표정의 최근 대화 조회
```sql
SELECT c.* FROM conversations c
JOIN emotion_histories eh ON c.emotion_history_id = eh.id
WHERE eh.device_key = 'user_device_key'
ORDER BY c.timestamp DESC
LIMIT 10;
```

### 3. 사용자별 표정 히스토리 (마지막 대화 포함)
```sql
SELECT eh.emotion, eh.date, c.content as last_conversation
FROM emotion_histories eh
LEFT JOIN (
    SELECT emotion_history_id, content,
           ROW_NUMBER() OVER (PARTITION BY emotion_history_id ORDER BY timestamp DESC) as rn
    FROM conversations
) c ON eh.id = c.emotion_history_id AND c.rn = 1
WHERE eh.device_key = 'user_device_key'
ORDER BY eh.date DESC;
```

---

## 데이터 제약사항
- `emotion`: 1-7 범위 (체크 제약조건)
- `sender`: 'user' 또는 'assistant'만 허용
- 모든 외래키는 CASCADE 삭제 설정
