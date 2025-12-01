from typing import List, Optional
from pydantic import BaseModel


# ===========================
# Bean Schema
# ===========================

class BeanBase(BaseModel):
    name: str
    origin: str
    tasting_note: str
    image_key: str
    acidity: str
    body: str
    roast: str
    description: str
    recommended_recipe: str


class BeanCreate(BeanBase):
    pass


class BeanRead(BeanBase):
    id: int

    class Config:
        from_attributes = True   # Pydantic v2


# ===========================
# Pouring Step Schema
# ===========================

class PourStep(BaseModel):
    water: str
    speed: str
    circleSize: str
    circleSpeed: str


# ===========================
# Recipe Schema
# ===========================

class RecipeBase(BaseModel):
    bean_id: int                       
    name: str
    subtitle: str
    description: str
    process: str
    flavor_tip: str
    image_key: str
    steps: Optional[List[PourStep]] = None


class RecipeCreate(RecipeBase):
    pass


class RecipeRead(RecipeBase):
    id: int

    class Config:
        from_attributes = True

# ===========================
# Brew Schema
# ===========================

class BrewingRequest(BaseModel):
    recipe_id: int
    bean_id: int
