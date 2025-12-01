from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
from app.ros_bridge import start_brew, stop_brew

router = APIRouter()

@router.post("/start/{recipe_id}")
def start_robot(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    start_brew(recipe)
    return {"message": "Brewing started"}

@router.post("/stop")
def stop_robot():
    stop_brew()
    return {"message": "Robot stopped"}
