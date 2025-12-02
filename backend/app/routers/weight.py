# backend/app/routers/weight.py
from fastapi import APIRouter
from app.ros.ros_interface import latest_weight

router = APIRouter(prefix="/weight", tags=["weight"])

@router.get("/")
def get_weight():
    return {"g": latest_weight}
