#logs.py 
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
def get_logs():
    return {"message": "log api connected"}
