from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, Form
from pydantic import BaseModel, Field
from enum import IntEnum
from urllib3 import request
from sqlalchemy.orm import Session
from database import get_db, create_tables, User, EmotionHistory, Conversation
from llm_service.openai_llm_beta import generate_first_dialogue, generate_chat_response
from datetime import datetime
from emotion_inference import EmotionPredictor
from PIL import Image
import io
import uuid
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Expression Analysis API", version="1.0.0")

# Health check endpoint for Docker
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

# 데이터베이스 테이블 생성
create_tables()

# 임시 데이터 모델
class MobileDeviceKeyRequest(BaseModel):
    key: str

class MobileDeviceKeyResponse(BaseModel):
    status: str
    message: str

class FaceExpressionResponse(BaseModel):
    success: bool
    expression: int = None
    llm_message: str = None
    error_message: str = None

class ChatRequest(BaseModel):
    message: str
    device_key: str

class ChatResponse(BaseModel):
    message: str

class EmotionHistoryItem(BaseModel):
    emotion: int
    date: datetime
    last_conversation: str = None

class EmotionHistoryResponse(BaseModel):
    success: bool
    data: list[EmotionHistoryItem] = None
    error_message: str = None

@app.get("/")
def root():
    return {
        "name": "gamji",
        "version": "1.0"
    }

# 디바이스 인증 API
@app.post(
    "/api/devicekey",
    response_model = MobileDeviceKeyResponse,
    summary = "스마트폰 디바이스 체크",
    description = "사용자 스마트폰 디바이스 번호를 받아 기존 사용 유저인지 판단",
)
async def get_device_key(request: MobileDeviceKeyRequest, db: Session = Depends(get_db)):
    try:
        key = request.key
        if not key:
            raise HTTPException(status_code=400, detail="Key not found")

        existing_user = db.query(User).filter(User.device_key == key).first()

        if existing_user:
            # 기존 사용자의 마지막 접속일 업데이트
            existing_user.last_access_date = datetime.utcnow()
            db.commit()

            return MobileDeviceKeyResponse(
                status="exists",
                message="키가 이미 존재합니다."
            )
        else:
            # 새 사용자 생성
            new_user = User(
                device_key=key,
                last_access_date=datetime.utcnow()
            )
            db.add(new_user)
            db.commit()
            db.refresh(new_user)

            return MobileDeviceKeyResponse(
                status="saved",
                message="서비스를 처음 이용한 디바이스입니다. 키가 성공적으로 저장되었습니다."
            )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"서버 오류: {str(e)}")

# 인물 사진 표정 분석 API
@app.post(
    "/api/faceexpression",
    response_model=FaceExpressionResponse,
    summary="인물 사진 표정 분석",
    description="""
        업로드된 인물 사진을 분석하여 표정을 인식하고, 
        분석 결과에 따른 AI 메시지를 생성합니다.
        **표정 코드 설명:**
        - 1: 화남 (Angry)
        - 2: 혐오 (Disgust) 
        - 3: 두려움 (Fear)
        - 4: 기쁨 (Happy)
        - 5: 슬픔 (Sad)
        - 6: 놀람 (Surprise)
        - 7: 무표정 (Neutral)
        """,
    response_description="표정 분석 결과 및 AI 메시지"
)
async def analyze_face_expression(
    file: UploadFile = File(...), 
    device_key: str = Form(...),
    db: Session = Depends(get_db)
):
    logger.info(f"표정 분석 요청 시작 - device_key: {device_key}, file: {file.filename}")
    try:
        # 이미지 파일 검증
        logger.info(f"파일 타입 검증 - content_type: {file.content_type}")
        if not file.content_type.startswith("image/"):
            logger.warning(f"잘못된 파일 타입 - device_key: {device_key}, content_type: {file.content_type}")
            return FaceExpressionResponse(
                success=False,
                error_message="이미지 파일만 허용됩니다."
            )

        # 사용자 존재 확인
        logger.info(f"사용자 조회 - device_key: {device_key}")
        user = db.query(User).filter(User.device_key == device_key).first()
        if not user:
            logger.warning(f"등록되지 않은 디바이스 - device_key: {device_key}")
            return FaceExpressionResponse(
                success=False,
                error_message="등록되지 않은 디바이스입니다."
            )
        logger.info(f"사용자 확인 완료 - device_key: {device_key}")

        # 이미지 데이터 읽기
        logger.info(f"이미지 데이터 읽기 시작 - 파일 크기: {file.size} bytes")
        content = await file.read()
        logger.info(f"이미지 데이터 읽기 완료 - 실제 크기: {len(content)} bytes")

        # 표정 분류 모델 호출
        logger.info("표정 분류 모델 호출 시작")
        try:
            # emotion_inference.py 모델을 사용하여 표정 분석

            
            # 이미지 바이트를 PIL Image로 변환
            image = Image.open(io.BytesIO(content)).convert("RGB")
            logger.info(f"이미지 변환 완료 - size: {image.size}")
            
            # 모델 예측 수행
            predictor = EmotionPredictor()
            prediction_result = predictor.predict_from_pil(image)
            
            logger.info(f"모델 예측 결과: {prediction_result}")
            logger.info(f"예측된 감정: {prediction_result['emotion']}")
            logger.info(f"신뢰도: {prediction_result['confidence']:.4f}")
            logger.info(f"모든 확률값: {prediction_result['probabilities']}")
            
            # emotion_inference의 감정 클래스를 API 표정 코드로 매핑 (1-7 범위)
            emotion_to_code = {
                'anger': 1,      # 화남
                'disgust': 2,    # 혐오  
                'fear': 3,       # 두려움
                'happy': 4,      # 기쁨
                'sadness': 5,    # 슬픔
                'panic': 6,      # 놀람 (panic을 surprise로 매핑)
                'neutral': 7     # 무표정
            }
            
            detected_expression = emotion_to_code.get(prediction_result['emotion'], 7)
            logger.info(f"표정 분석 완료 - device_key: {device_key}, 감지된 표정 코드: {detected_expression} (감정: {prediction_result['emotion']})")
            
        except Exception as model_error:
            logger.error(f"표정 인식 실패 - device_key: {device_key}, 오류: {str(model_error)}")
            return FaceExpressionResponse(
                success=False,
                error_message=f"표정 인식에 실패했습니다: {str(model_error)}"
            )

        # 최근 표정 이력과 대화 내용 조회
        logger.info(f"이전 표정 이력 조회 - device_key: {device_key}")
        recent_emotions = db.query(EmotionHistory).filter(
            EmotionHistory.device_key == device_key
        ).order_by(EmotionHistory.date.desc()).limit(5).all()
        logger.info(f"이전 표정 이력 조회 완료 - 개수: {len(recent_emotions)}")

        recent_conversations = []
        if recent_emotions:
            for emotion in recent_emotions:
                conversations = db.query(Conversation).filter(
                    Conversation.emotion_history_id == emotion.id
                ).order_by(Conversation.timestamp.desc()).limit(3).all()
                recent_conversations.extend([conv.content for conv in conversations])

        # LLM 메시지 생성
        logger.info("LLM 메시지 생성 시작")
        try:
            # 이전 감정 찾기
            prev_emotion = None
            if len(recent_emotions) > 0:
                prev_emotion = recent_emotions[0].emotion
                logger.info(f"이전 감정 발견 - prev_emotion: {prev_emotion}")
            else:
                logger.info("이전 감정 없음 - 첫 사용자")
            
            # LLM 서비스 호출하여 첫 대화 생성
            logger.info(f"{detected_expression}에 대한 감정 llm 실행 - device_key: {device_key}")
            llm_message = generate_first_dialogue(detected_expression, prev_emotion)
            logger.info(f"LLM 메시지 생성 완료 - device_key: {device_key}")
            logger.info(f"{llm_message}")
            
        except Exception as llm_error:
            logger.error(f"LLM 메시지 생성 실패 - device_key: {device_key}, 오류: {str(llm_error)}")
            return FaceExpressionResponse(
                success=False,
                error_message=f"AI 메시지 생성에 실패했습니다: {str(llm_error)}"
            )

        # 표정 이력을 DB에 저장
        logger.info("데이터베이스 저장 시작")
        try:
            emotion_history = EmotionHistory(
                id=str(uuid.uuid4()),
                device_key=device_key,
                emotion=detected_expression,
                date=datetime.utcnow()
            )
            db.add(emotion_history)
            logger.info(f"표정 이력 저장 - id: {emotion_history.id}, emotion: {detected_expression}")
            
            # LLM 메시지를 대화 이력에 저장
            conversation = Conversation(
                id=str(uuid.uuid4()),
                emotion_history_id=emotion_history.id,
                sender="assistant",
                content=llm_message,
                timestamp=datetime.utcnow()
            )
            db.add(conversation)
            logger.info(f"대화 이력 저장 - id: {conversation.id}")
            
            db.commit()
            logger.info(f"데이터베이스 저장 완료 - device_key: {device_key}")
            
        except Exception as db_error:
            logger.error(f"데이터 저장 실패 - device_key: {device_key}, 오류: {str(db_error)}")
            db.rollback()
            return FaceExpressionResponse(
                success=False,
                error_message=f"데이터 저장에 실패했습니다: {str(db_error)}"
            )

        logger.info(f"표정 분석 API 성공 완료 - device_key: {device_key}, expression: {detected_expression}")
        return FaceExpressionResponse(
            success=True,
            expression=detected_expression,
            llm_message=llm_message
        )
        
    except Exception as e:
        logger.error(f"표정 분석 API 서버 오류 - device_key: {device_key}, 오류: {str(e)}")
        db.rollback()
        return FaceExpressionResponse(
            success=False,
            error_message=f"서버 오류: {str(e)}"
        )

# 대화 처리 API
@app.post(
    "/api/speak",
    response_model = ChatResponse,
    summary = "표정 분석 후 이어지는 대화",
    description = """
    표정 분석(/api/faceexpression) 후 이어지는 대화를 처리합니다.
    가장 최근 표정 분석 결과를 기반으로 사용자의 감정 상태를 고려하여 응답합니다.
    사용자 입력과 LLM 응답 모두 해당 표정 히스토리에 연결되어 저장됩니다.
    """
)
async def speak_chat(request: ChatRequest, db: Session = Depends(get_db)):
    logger.info(f"대화 요청 시작 - device_key: {request.device_key}, message: {request.message[:50]}...")
    try:
        message = request.message
        device_key = request.device_key

        if not message:
            logger.warning(f"빈 메시지 요청 - device_key: {device_key}")
            raise HTTPException(status_code=400, detail="메시지가 비어있습니다.")
        
        if not device_key:
            logger.warning("디바이스 키 누락")
            raise HTTPException(status_code=400, detail="디바이스 키가 필요합니다.")

        # 사용자 존재 확인
        logger.info(f"사용자 확인 - device_key: {device_key}")
        user = db.query(User).filter(User.device_key == device_key).first()
        if not user:
            logger.warning(f"등록되지 않은 디바이스 - device_key: {device_key}")
            raise HTTPException(status_code=404, detail="등록되지 않은 디바이스입니다.")

        # 가장 최근 표정 히스토리 조회
        logger.info(f"최근 표정 히스토리 조회 - device_key: {device_key}")
        latest_emotion_history = db.query(EmotionHistory).filter(
            EmotionHistory.device_key == device_key
        ).order_by(EmotionHistory.date.desc()).first()

        if not latest_emotion_history:
            logger.warning(f"표정 히스토리 없음 - device_key: {device_key}")
            raise HTTPException(status_code=404, detail="표정 히스토리가 없습니다. 먼저 표정 분석을 진행해주세요.")
        
        logger.info(f"최근 표정 히스토리 확인 - emotion: {latest_emotion_history.emotion}, date: {latest_emotion_history.date}")

        # 최근 대화 이력 조회
        logger.info(f"대화 이력 조회 - emotion_history_id: {latest_emotion_history.id}")
        recent_conversations = db.query(Conversation).filter(
            Conversation.emotion_history_id == latest_emotion_history.id
        ).order_by(Conversation.timestamp.desc()).limit(10).all()
        
        conversation_history = [conv.content for conv in reversed(recent_conversations)]
        logger.info(f"대화 이력 조회 완료 - 이력 개수: {len(conversation_history)}")
        
        # LLM 대화 처리
        logger.info(f"LLM 대화 응답 생성 시작 - emotion: {latest_emotion_history.emotion}")
        try:
            response = generate_chat_response(message, latest_emotion_history.emotion, conversation_history)
            logger.info(f"LLM 대화 응답 생성 완료 - device_key: {device_key}")
        except Exception as llm_error:
            logger.error(f"LLM 응답 생성 실패 - device_key: {device_key}, 오류: {str(llm_error)}")
            raise HTTPException(status_code=500, detail=f"LLM 응답 생성 실패: {str(llm_error)}")

        # 대화 이력 저장
        logger.info("대화 이력 저장 시작")
        try:
            # 사용자 입력 메시지를 대화 이력에 저장
            user_conversation = Conversation(
                id=str(uuid.uuid4()),
                emotion_history_id=latest_emotion_history.id,
                sender="user",
                content=message,
                timestamp=datetime.utcnow()
            )
            db.add(user_conversation)
            logger.info(f"사용자 메시지 저장 - id: {user_conversation.id}")

            # LLM 응답을 대화 이력에 저장
            assistant_conversation = Conversation(
                id=str(uuid.uuid4()),
                emotion_history_id=latest_emotion_history.id,
                sender="assistant",
                content=response,
                timestamp=datetime.utcnow()
            )
            db.add(assistant_conversation)
            logger.info(f"LLM 응답 저장 - id: {assistant_conversation.id}")
            
            db.commit()
            logger.info(f"대화 이력 저장 완료 - device_key: {device_key}")
            
        except Exception as db_error:
            logger.error(f"대화 저장 실패 - device_key: {device_key}, 오류: {str(db_error)}")
            db.rollback()
            raise HTTPException(status_code=500, detail=f"대화 저장 실패: {str(db_error)}")

        logger.info(f"대화 API 성공 완료 - device_key: {device_key}")
        return ChatResponse(message=response)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"대화 API 서버 오류 - device_key: {request.device_key if hasattr(request, 'device_key') else 'unknown'}, 오류: {str(e)}")
        db.rollback()
        raise HTTPException(status_code = 500, detail = f"서버 오류 {str(e)}")

# 표정 히스토리 조회 API
@app.get(
    "/api/emotion-history/{device_key}",
    response_model=EmotionHistoryResponse,
    summary="표정 히스토리 조회",
    description="디바이스 키에 해당하는 표정 히스토리를 조회합니다. 표정, 날짜, 해당 표정에 대한 마지막 대화 내용을 반환합니다."
)
async def get_emotion_history(device_key: str, db: Session = Depends(get_db)):
    try:
        # 사용자 존재 확인
        user = db.query(User).filter(User.device_key == device_key).first()
        if not user:
            return EmotionHistoryResponse(
                success=False,
                error_message="등록되지 않은 디바이스입니다."
            )

        # 표정 히스토리 조회 (최신순)
        emotion_histories = db.query(EmotionHistory).filter(
            EmotionHistory.device_key == device_key
        ).order_by(EmotionHistory.date.desc()).all()

        if not emotion_histories:
            return EmotionHistoryResponse(
                success=True,
                data=[]
            )

        # 각 표정 히스토리에 대한 마지막 대화 내용 조회
        result_data = []
        for emotion_history in emotion_histories:
            # 해당 표정 히스토리의 가장 마지막 대화 내용 조회
            last_conversation = db.query(Conversation).filter(
                Conversation.emotion_history_id == emotion_history.id
            ).order_by(Conversation.timestamp.desc()).first()

            last_conversation_content = None
            if last_conversation:
                last_conversation_content = last_conversation.content

            result_data.append(EmotionHistoryItem(
                emotion=emotion_history.emotion,
                date=emotion_history.date,
                last_conversation=last_conversation_content
            ))

        return EmotionHistoryResponse(
            success=True,
            data=result_data
        )

    except Exception as e:
        return EmotionHistoryResponse(
            success=False,
            error_message=f"서버 오류: {str(e)}"
        )
