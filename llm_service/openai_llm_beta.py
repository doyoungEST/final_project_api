from openai import OpenAI
from dotenv import load_dotenv
import os
import logging

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENAI_KEY = os.getenv("OPENAI_KEY")

client = OpenAI(
    api_key=OPENAI_KEY
)

def generate_first_dialogue(emotion: int, prev_emotion: int | None = None):

    logger.info(f"첫번째 감정에 따른 대화문 설정: {emotion}")

    emotion_map = {
        1: "화남",
        2: "혐오",
        3: "두려움",
        4: "기쁨",
        5: "슬픔",
        6: "놀람",
        7: "무표정"
    }

    prompt = f"""
    당신은 감정을 반영하여 **SSML 형식**으로 첫 대화문을 만드는 대화형 AI입니다.

    조건:
    - 너무 AI 같지 않은 자연스러운 대화체
    - '어...', '음...', '그니까...' 등 생각하는 타이밍 삽입
    - 감정에 맞는 말투 반영
    - 문장 사이 적절한 pause 삽입 (<break time="500ms"/> 등)
    - 출력은 반드시 SSML 형식

    예시:
    [이전 감정] : 없음
    [현재 감정] : 슬픔
    출력:
    <speak>
      <voice name="com.apple.voice.enhanced.ko-KR.Yuna - Yuna (Enhanced) - 2">
        어... 오늘 많이 힘들었나 봐요. <break time="500ms"/> 괜찮으시면 무슨 일인지 조금 얘기해주실래요?
      </voice>
    </speak>

    [이전 감정] : 화남
    [현재 감정] : 기쁨
    출력:
    <speak>
      <voice name="com.apple.voice.enhanced.ko-KR.Yuna - Yuna (Enhanced) - 2">
        음... 기분이 조금 나아진 것 같아 다행이에요. <break time="400ms"/> 좋은 일이 있었나요?
      </voice>
    </speak>

    ---

    아래 입력에 따라 같은 형식으로 SSML로 출력하세요:

    [이전 감정] : {prev_emotion if prev_emotion is not None else "없음"}
    [현재 감정] : {emotion_map.get(emotion, "알 수 없음")}
    출력:
    """

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "너는 감정을 반영하는 대화형 AI다."},
            {"role": "user", "content": prompt}
        ]
    )

    return response.choices[0].message.content


def generate_chat_response(user_message: str, emotion: int, conversation_history: list = None):
    emotion_map = {
        1: "화남",
        2: "혐오",
        3: "두려움",
        4: "기쁨",
        5: "슬픔",
        6: "놀람",
        7: "무표정"
    }
    
    current_emotion = emotion_map.get(emotion, "알 수 없음")
    
    # 대화 이력을 컨텍스트로 구성
    history_context = ""
    if conversation_history:
        history_context = "\n이전 대화 내용:\n" + "\n".join(conversation_history[-5:])  # 최근 5개만
    
    prompt = f"""
    당신은 사용자의 감정 상태를 고려하여 공감적이고 도움이 되는 대화를 나누는 AI입니다.

    현재 사용자의 감정 상태: {current_emotion}
    {history_context}
    
    사용자 메시지: {user_message}
    
    위 정보를 바탕으로 사용자의 감정에 공감하면서 자연스럽고 도움이 되는 응답을 해주세요.
    응답은 친근하고 따뜻한 톤으로 작성해주세요.
    """
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "너는 사용자의 감정에 공감하며 도움을 주는 친근한 AI 어시스턴트다."},
            {"role": "user", "content": prompt}
        ]
    )
    
    return response.choices[0].message.content

# 예시 실행
if __name__ == "__main__":
    print(generate_first_dialogue(emotion=4, prev_emotion=5))