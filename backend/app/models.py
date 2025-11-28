# app/models.py
from sqlalchemy import Column, Integer, String
from app.database import Base

class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)           # 레시피 이름
    water_amount = Column(Integer, nullable=False)  # 물 양 (gram)
    pour_speed1 = Column(String, nullable=False)     # Slow | Medium | Fast
    circle_size1 = Column(String, nullable=False)    # Small | Medium | Large
    circle_speed1 = Column(String, nullable=False)   # Slow | Medium | Fast
    pour_speed2 = Column(String, nullable=False)     # Slow | Medium | Fast
    circle_size2 = Column(String, nullable=False)    # Small | Medium | Large
    circle_speed2 = Column(String, nullable=False)   # Slow | Medium | Fast
    pour_speed3 = Column(String, nullable=False)     # Slow | Medium | Fast
    circle_size3 = Column(String, nullable=False)    # Small | Medium | Large
    circle_speed3 = Column(String, nullable=False)   # Slow | Medium | Fast