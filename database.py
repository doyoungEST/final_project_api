from sqlalchemy import create_engine, Column, String, DateTime, Integer, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

SQLALCHEMY_DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    device_key = Column(String(255), primary_key=True, index=True)
    last_access_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # 관계 설정
    emotion_histories = relationship("EmotionHistory", back_populates="user", cascade="all, delete-orphan")


class EmotionHistory(Base):
    __tablename__ = "emotion_histories"

    id = Column(String(255), primary_key=True, index=True)
    device_key = Column(String(255), ForeignKey("users.device_key"), nullable=False, index=True)
    emotion = Column(Integer, nullable=False)  # 1-7 범위 (체크 제약조건은 별도 추가 필요)
    date = Column(DateTime, nullable=False, index=True)

    # 관계 설정
    user = relationship("User", back_populates="emotion_histories")
    conversations = relationship("Conversation", back_populates="emotion_history", cascade="all, delete-orphan")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(255), primary_key=True, index=True)
    emotion_history_id = Column(String(255), ForeignKey("emotion_histories.id"), nullable=False, index=True)
    sender = Column(String(20), nullable=False)  # 'user' 또는 'assistant'
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)

    # 관계 설정
    emotion_history = relationship("EmotionHistory", back_populates="conversations")


def create_tables():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()