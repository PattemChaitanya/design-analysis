from sqlalchemy import create_engine, Column, Integer, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime

SQLALCHEMY_DATABASE_URL = "sqlite:///./design_analysis.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class ReviewHistory(Base):
    __tablename__ = "review_history"

    id = Column(Integer, primary_key=True, index=True)
    file_path = Column(String)
    review_type = Column(String)  # "design" or "code"
    results = Column(JSON)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    figma_file_key = Column(String, nullable=True)
    detected_issues = Column(String, nullable=True)
    suggestions = Column(String, nullable=True)
    annotated_image_path = Column(String, nullable=True)


# Create all tables
Base.metadata.create_all(bind=engine)
