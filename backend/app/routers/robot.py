# app/routers/robot.py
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

    start_brew(recipe)  # recipe 객체 전체 전달
    return {"message": "Robot brewing started", "recipe": recipe_id}

@router.post("/stop")
def stop_robot():
    stop_brew()
    return {"message": "Robot stopped"}
