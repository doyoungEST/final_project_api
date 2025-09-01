# 표정 인식 모델 문서

## 개요
Gamji는 EfficientNet-B0 기반의 딥러닝 모델을 사용하여 얼굴 표정을 7가지 감정으로 분류합니다.

## 모델 아키텍처
- **베이스 모델**: EfficientNet-B0
- **분류기**: Linear Layer (in_features → 7 classes)
- **출력**: 7개 감정 클래스에 대한 확률

## 감정 클래스
모델이 인식하는 7가지 감정:

```python
class_names = ['anger', 'disgust', 'fear', 'happy', 'neutral', 'panic', 'sadness']
```

1. **anger**: 화남
2. **disgust**: 혐오
3. **fear**: 두려움
4. **happy**: 기쁨
5. **neutral**: 무표정
6. **panic**: 공황/놀람
7. **sadness**: 슬픔

---

## EmotionPredictor 클래스

### 초기화
```python
predictor = EmotionPredictor(model_path="best.pt", device="cpu")
```

**매개변수**
- `model_path`: 모델 가중치 파일 경로 (기본값: "best.pt")
- `device`: 연산 디바이스 ("cpu", "cuda" 또는 None for auto)

### 이미지 전처리
```python
transform = transforms.Compose([
    transforms.Resize((224, 224)),          # 224x224 크기로 조정
    transforms.ToTensor(),                  # 텐서 변환
    transforms.Normalize(                   # ImageNet 평균/표준편차로 정규화
        [0.485, 0.456, 0.406], 
        [0.229, 0.224, 0.225]
    )
])
```

---

## 예측 메서드

### 1. 파일 경로로 예측
```python
result = predictor.predict_from_path("image.jpg")
```

### 2. PIL 이미지로 예측  
```python
from PIL import Image
image = Image.open("image.jpg")
result = predictor.predict_from_pil(image)
```

### 예측 결과 형식
```python
{
    'emotion': 'happy',           # 예측된 감정
    'confidence': 0.8542,         # 신뢰도 (0-1)
    'probabilities': {            # 모든 클래스별 확률
        'anger': 0.0123,
        'disgust': 0.0045,
        'fear': 0.0234,
        'happy': 0.8542,
        'neutral': 0.0789,
        'panic': 0.0156,
        'sadness': 0.0111
    }
}
```

---

## API 감정 코드 매핑

모델의 감정 클래스는 API에서 사용하는 숫자 코드로 매핑됩니다:

```python
emotion_to_code = {
    'anger': 1,      # 화남
    'disgust': 2,    # 혐오  
    'fear': 3,       # 두려움
    'happy': 4,      # 기쁨
    'sadness': 5,    # 슬픔
    'panic': 6,      # 놀람
    'neutral': 7     # 무표정
}
```

**⚠️ 주의사항**: 현재 API 코드에서 `sadness` 매핑이 누락되어 있어 수정이 필요합니다.

---

## 사용 예제

### 기본 사용법
```python
from emotion_inference import EmotionPredictor

# 모델 로드
predictor = EmotionPredictor("best.pt")

# 이미지 예측
result = predictor.predict_from_path("face.jpg")

print(f"감정: {result['emotion']}")
print(f"신뢰도: {result['confidence']:.2%}")
```

### 간단한 함수 사용
```python
from emotion_inference import predict_emotion

# 일회성 예측
result = predict_emotion("face.jpg")
```

---

## 모델 파일 구조

### best.pt 파일 내용
```python
checkpoint = torch.load("best.pt")
{
    "model": state_dict,      # 모델 가중치
    # 기타 체크포인트 정보...
}
```

### 모델 로딩 과정
1. EfficientNet-B0 아키텍처 구축
2. 분류기 레이어를 7개 클래스로 수정
3. best.pt에서 가중치 로드
4. evaluation 모드로 설정
5. 지정된 디바이스로 이동

---

## 성능 최적화

### GPU 사용
```python
predictor = EmotionPredictor(device="cuda")
```

### 배치 예측 (향후 개선 가능)
현재는 단일 이미지만 지원하지만, 배치 처리로 확장 가능합니다.

---

## 문제 해결

### 일반적인 오류
1. **모델 파일 없음**: best.pt 파일이 프로젝트 루트에 있는지 확인
2. **이미지 형식 오류**: PIL이 지원하는 이미지 형식인지 확인
3. **메모리 부족**: 큰 이미지의 경우 리사이징 확인
4. **CUDA 오류**: GPU 드라이버 및 PyTorch CUDA 버전 확인

### 로깅
모든 예측 과정은 main.py에서 상세하게 로깅됩니다:
- 이미지 로드 및 변환
- 모델 예측 결과
- 감정 매핑 결과