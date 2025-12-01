# backend/app/seed_data.py
from app.database import SessionLocal, engine, Base
from app import models

Base.metadata.create_all(bind=engine)

db = SessionLocal()

# =======================
# Bean 데이터 넣기
# =======================
if db.query(models.Bean).count() == 0:
    beans = [
        models.Bean(
            id=1,
            name="에티오피아",
            origin="Ethiopia",
            tasting_note="플로럴, 복숭아",
            image_key="bean1",
            acidity="높음",
            body="가벼움",
            roast="라이트~미디엄 로스트",
            description="꽃향과 복숭아, 감귤류 느낌이 나는 밝고 화사한 원두입니다.",
            recommended_recipe="원두 18g / 물 270g"
        ),
    ]
    db.add_all(beans)

# =======================
# Recipe 데이터 넣기
# =======================
if db.query(models.Recipe).count() == 0:
    recipes = [
        models.Recipe(
            id=1,
            bean_id=1,   
            name="클래식 밸런스 드립",
            subtitle="산미·단맛·바디를 고르게",
            description="밸런스 좋은 기본 드립 레시피",
            process="블루밍 30초 후 여러 차례 나눠 붓기",
            flavor_tip="물줄기를 일정하게 유지",
            image_key="recipe1",
            steps_json=None
        ),
    ]
    db.add_all(recipes)

db.commit()
db.close()

print("Seed done")
