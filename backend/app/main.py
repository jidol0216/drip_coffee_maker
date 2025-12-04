# backend/app/main.py
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import json

from .database import Base, engine, get_db
from . import models, schemas, ros_bridge
from app.ros.ros_runner import start_ros_system
import app.ros.ros_interface as ros_if
from . import models, schemas
from . import ros_bridge

Base.metadata.create_all(bind=engine)

app = FastAPI()


origins = [
    "http://localhost:5173",
    "http://192.168.10.42:5173",
   
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Bean ----------

@app.get("/beans", response_model=list[schemas.BeanRead])
def get_beans(db: Session = Depends(get_db)):
    beans = db.query(models.Bean).all()
    return beans

@app.post("/beans", response_model=schemas.BeanRead)
def create_bean(bean: schemas.BeanCreate, db: Session = Depends(get_db)):
    db_bean = models.Bean(**bean.dict())
    db.add(db_bean)
    db.commit()
    db.refresh(db_bean)
    return db_bean

# ---------- Recipe ----------


@app.get("/recipes", response_model=list[schemas.RecipeRead])
def get_recipes(db: Session = Depends(get_db)):
    recipes = db.query(models.Recipe).all()
    result = []
    for r in recipes:
        steps = None
        if r.steps_json:
            try:
                steps = json.loads(r.steps_json)
            except Exception:
                steps = None

        result.append(
            schemas.RecipeRead(
                id=r.id,
                bean_id=r.bean_id,      
                name=r.name,
                subtitle=r.subtitle,
                description=r.description,
                process=r.process,
                flavor_tip=r.flavor_tip,
                image_key=r.image_key,
                steps=steps,
            )
        )
    return result


@app.post("/recipes", response_model=schemas.RecipeRead)
def create_recipe(recipe: schemas.RecipeCreate, db: Session = Depends(get_db)):
    steps_json = (
        json.dumps([s.dict() for s in recipe.steps])
        if recipe.steps
        else None
    )

    db_recipe = models.Recipe(
        bean_id=recipe.bean_id,
        name=recipe.name,
        subtitle=recipe.subtitle,
        description=recipe.description,
        process=recipe.process,
        flavor_tip=recipe.flavor_tip,
        image_key=recipe.image_key,
        steps_json=steps_json,
    )
    db.add(db_recipe)
    db.commit()
    db.refresh(db_recipe)

 
    return schemas.RecipeRead(
        id=db_recipe.id,
        bean_id=db_recipe.bean_id,    
        name=db_recipe.name,
        subtitle=db_recipe.subtitle,
        description=db_recipe.description,
        process=db_recipe.process,
        flavor_tip=db_recipe.flavor_tip,
        image_key=db_recipe.image_key,
        steps=recipe.steps,
    )

@app.delete("/beans/{bean_id}")
def delete_bean(bean_id: int, db: Session = Depends(get_db)):
    bean = db.query(models.Bean).filter(models.Bean.id == bean_id).first()
    if not bean:
        raise HTTPException(status_code=404, detail="Bean not found")

    # Bean 삭제할 때 연관된 레시피도 모두 삭제 (옵션)
    db.query(models.Recipe).filter(models.Recipe.bean_id == bean_id).delete()

    db.delete(bean)
    db.commit()
    return {"message": "Bean deleted"}

@app.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    db.delete(recipe)
    db.commit()
    return {"message": "Recipe deleted"}

@app.post("/brew/start")
def start_brew(
    request: schemas.BrewingRequest,
    db: Session = Depends(get_db),
):

    # 1) 레시피 존재 여부 확인
    recipe = db.query(models.Recipe).filter(models.Recipe.id == request.recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    # 2) 원두 존재 여부 확인 (UI상 이미 선택했겠지만 백엔드에서도 한 번 검증)
    bean = db.query(models.Bean).filter(models.Bean.id == request.bean_id).first()
    if not bean:
        raise HTTPException(status_code=404, detail="Bean not found")

    # 3) 레시피 스텝 JSON 파싱 → PourStep 리스트로 변환
    steps: list[schemas.PourStep] = []
    if recipe.steps_json:
        try:
            raw_steps = json.loads(recipe.steps_json)  # list[dict]
            steps = [schemas.PourStep(**s) for s in raw_steps]
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to parse recipe steps: {e}",
            )

    if not steps:
        raise HTTPException(status_code=400, detail="Recipe has no steps")


    # 4) ROS2 recipe_manager 실행
    try:
        pid = ros_bridge.start_recipe_brew(steps)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start ROS recipe_manager: {e}",
        )

    # 5) 프론트엔드에 성공 응답 반환
    return {
        "status": "started",
        "recipe_id": request.recipe_id,
        "bean_id": request.bean_id,
        "pid": pid,
        "message": "Brewing started via ROS2 recipe_manager",
    }

@app.on_event("startup")
def startup_event():
    # 백엔드 시작할 때 상태 리스너도 같이 시작
    start_ros_system()

@app.get("/brew/status")
def brew_status():
    status = ros_bridge.get_last_status()
    if status is None:
        return {"status": "idle"}
    return {"status": status}

@app.get("/weight")
def get_weight():
    return {"latest_weight": ros_if.latest_weight}