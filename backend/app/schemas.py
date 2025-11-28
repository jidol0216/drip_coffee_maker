# app/schemas.py
from pydantic import BaseModel

class RecipeBase(BaseModel):
    name: str
    water_amount: int
    pour_speed1: str          # Slow | Medium | Fast
    circle_size1: str         # Small | Medium | Large
    circle_speed1: str        # Slow | Medium | Fast
    pour_speed2: str          # Slow | Medium | Fast
    circle_size2: str         # Small | Medium | Large
    circle_speed2: str        # Slow | Medium | Fast
    pour_speed3: str          # Slow | Medium | Fast
    circle_size3: str         # Small | Medium | Large
    circle_speed3: str        # Slow | Medium | Fast

class RecipeCreate(RecipeBase):
    pass

class RecipeOut(RecipeBase):
    id: int
    class Config:
        orm_mode = True
