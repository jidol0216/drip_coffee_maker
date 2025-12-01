# backend/app/main.py
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import json

from .database import Base, engine, get_db
from . import models, schemas

Base.metadata.create_all(bind=engine)

app = FastAPI()


origins = [
    "http://localhost:5173"
   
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
