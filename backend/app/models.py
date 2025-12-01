# backend/app/models.py
from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


class Bean(Base):
    __tablename__ = "beans"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    origin = Column(String, nullable=False)
    tasting_note = Column(String, nullable=False)
    image_key = Column(String, nullable=False)

    acidity = Column(String, nullable=False)
    body = Column(String, nullable=False)
    roast = Column(String, nullable=False)

    description = Column(Text, nullable=False)
    recommended_recipe = Column(Text, nullable=False)
    recipes = relationship("Recipe", back_populates="bean", cascade="all, delete")


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)


    bean_id = Column(Integer, ForeignKey("beans.id"), nullable=True)

    name = Column(String, nullable=False)
    subtitle = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    process = Column(Text, nullable=False)
    flavor_tip = Column(Text, nullable=False)
    image_key = Column(String, nullable=False)

    # Admin 페이지에서 입력하는 1~3차 추출 설정을 JSON으로 저장
    steps_json = Column(Text, nullable=True)

    # 원두 객체 가져오기
    bean = relationship("Bean", back_populates="recipes")
