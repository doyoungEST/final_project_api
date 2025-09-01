from openai import OpenAI
from typing import List, Optional
from dotenv import load_dotenv
import random
import os

# ------------------------------
# 환경설정
# ------------------------------
load_dotenv()

# OPENAI_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_KEY = os.getenv("OPENAI_KEY")

client = OpenAI(api_key=OPENAI_KEY)

EMOTION_MAP = {
    1: "화남",
    2: "혐오",
    3: "두려움",
    4: "기쁨",
    5: "슬픔",
    6: "놀람",
    7: "무표정"
}
VOICE = "com.apple.voice.enhanced.ko-KR.Yuna - Yuna (Enhanced) - 2"
FILLERS = ["아...", "어...", "음...", "흠..."]

# ------------------------------
# 프롬프트 빌더
# ------------------------------
def _build_prompt_first(prev_emotion: Optional[int], curr_emotion: int) -> str:
    prev_txt = EMOTION_MAP.get(prev_emotion, "없음") if prev_emotion is not None else "없음"
    curr_txt = EMOTION_MAP.get(curr_emotion, "알 수 없음")

    return f"""
    당신은 감정을 반영하여 **SSML 형식**으로 첫 대화문을 만드는 대화형 AI입니다.

    [이전 감정] : {prev_txt}
    [현재 감정] : {curr_txt}
    출력:
    """.strip()

def _build_prompt_chat(user_message: str, curr_emotion_txt: str, history_context: str) -> str:
    return f"""
    당신은 사용자의 감정 상태를 고려하여 공감적이고 도움이 되는 대화를 나누는 AI입니다.

    현재 사용자의 감정 상태: {curr_emotion_txt}
    {history_context}

    사용자 메시지: {user_message}
    """.strip()

# ------------------------------
# LLM 응답 생성
# ------------------------------
def generate_response(
    mode: str,                    # "first" | "chat"
    emotion: int,
    prev_emotion: Optional[int] = None,
    user_message: Optional[str] = None,
    conversation_history: Optional[List[str]] = None,
    filler_prob: float = 0.3,
    model: str = "gpt-4o-mini",
    temperature: float = 0.9,
    top_p: float = 0.9,
) -> str:

    # ------------------------------
    # Prompt 준비
    # ------------------------------
    if mode == "first":
        prompt = _build_prompt_first(prev_emotion, emotion)
        messages = [
            {"role": "system", "content": "너는 감정을 반영하는 대화형 AI다. 항상 SSML 한 개의 <speak> 블록만 출력한다."},
            {"role": "user", "content": prompt},
        ]
    elif mode == "chat":
        curr_txt = EMOTION_MAP.get(emotion, "알 수 없음")
        history_context = "\n이전 대화 내용:\n" + "\n".join(conversation_history[-5:]) if conversation_history else ""
        prompt = _build_prompt_chat(user_message or "", curr_txt, history_context)
        messages = [
            {"role": "system", "content": "너는 사용자의 감정에 공감하며 도움을 주는 친근한 AI 어시스턴트다."},
            {"role": "user", "content": prompt},
        ]
    else:
        raise ValueError("mode must be 'first' or 'chat'")

    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        top_p=top_p,
    )

    text = resp.choices[0].message.content

    # ------------------------------
    # 확률적 filler 삽입
    # ------------------------------
    if random.random() < filler_prob:
        filler = random.choice(FILLERS)
        # <speak> 태그 안쪽에 삽입
        if text.startswith("<speak>") and text.endswith("</speak>"):
            inner = text[len("<speak>"):-len("</speak>")].strip()
            text = f"<speak>\n    {filler} {inner}\n</speak>"
        else:
            text = f"{filler} {text}"

    return text

# ------------------------------
# 대화 생성 함수
# ------------------------------
def generate_first_dialogue(emotion: int, prev_emotion: Optional[int] = None, filler_prob: float = 0.3):
    return generate_response(mode="first", emotion=emotion, prev_emotion=prev_emotion, filler_prob=filler_prob)

def generate_chat_response(user_message: str, emotion: int, conversation_history: list = None, filler_prob: float = 0.3):
    return generate_response(mode="chat", emotion=emotion, user_message=user_message, conversation_history=conversation_history, filler_prob=filler_prob)

# ------------------------------
# main 테스트
# ------------------------------
if __name__ == "__main__":
    # 1) 첫 발화
    prev_emotion = 4
    curr_emotion = 5
    print("===== 첫 발화 =====")
    ssml_output = generate_first_dialogue(curr_emotion, prev_emotion, filler_prob=0.4)
    print(ssml_output)

    # 2) 일반 대화
    print("\n===== 일반 대화 =====")
    user_message = "오늘 날씨가 흐려서 그런지 기분이 좀 가라앉네..."
    history = ["요즘 잠을 잘 못 자는 것 같아.", "그래서 하루 종일 피곤해."]
    chat_output = generate_chat_response(user_message, emotion=5, conversation_history=history, filler_prob=0.4)
    print(chat_output)
