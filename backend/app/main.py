from fastapi import FastAPI
from app.routers import recipes, robot, logs, status
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(title="Coffee Robot Backend", version="1.0")

# 라우터 등록
app.include_router(recipes.router, prefix="/recipes")
app.include_router(robot.router, prefix="/robot")
app.include_router(logs.router, prefix="/logs")
app.include_router(status.router, prefix="/ws")

@app.get("/")
def root():
    return {"message": "Coffee Robot Backend Running"}

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)