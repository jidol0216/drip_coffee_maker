// src/screens/RecipeScreen.tsx
import React from "react";
import type { Bean, Recipe } from "../types";

type Props = {
  bean: Bean | null;
  recipes: Recipe[];
  selectedRecipe: Recipe | null;
  selectedRecipeId: number | null;
  onSelectRecipe: (id: number) => void;
  onBack: () => void;
  onStartRecipe: () => void;
};

const RecipeScreen: React.FC<Props> = ({
  bean,
  recipes,
  selectedRecipe,
  selectedRecipeId,
  onSelectRecipe,
  onBack,
  onStartRecipe,
}) => {
  const canConfirm = !!selectedRecipeId;

  const handleStartClick = () => {
    if (!canConfirm) return;
    onStartRecipe();
  };

  return (
    <div className="recipe-screen">
      <header className="customer-header">
        <div className="logo">BaRo Coffee</div>
        <div className="subtitle">STEP 2 · RECIPE SELECTION</div>
      </header>

      <main className="recipe-main">
        <section className="recipe-list">
          <h1 className="section-title">추출 레시피를 선택해 주세요</h1>
          <p className="section-subtitle">
            {bean
              ? `${bean.name} 원두에 어울리는 레시피를 선택해 주세요.`
              : "원두에 맞는 추출 스타일을 선택해 주세요."}
          </p>

          <div className="recipe-card-list">
            {recipes.map((recipe) => {
              const selected = recipe.id === selectedRecipeId;
              return (
                <button
                  key={recipe.id}
                  className={`recipe-card ${
                    selected ? "recipe-card--selected" : ""
                  }`}
                  onClick={() => onSelectRecipe(recipe.id)}
                >
                  <div className="recipe-card__name">
                    {recipe.name}
                  </div>
                  <div className="recipe-card__subtitle">
                    {recipe.subtitle}
                  </div>
                </button>
              );
            })}
          </div>

          <div className="recipe-actions">
            <button className="secondary-button" onClick={onBack}>
              이전 단계 · 원두 다시 선택
            </button>
            <button
              className="primary-button"
              disabled={!canConfirm}
              onClick={handleStartClick}
            >
              이 레시피로 진행
            </button>
          </div>
        </section>

        <section className="recipe-detail">
          {selectedRecipe ? (
            <div className="recipe-detail-body">
              <div className="recipe-detail-image-wrapper">
                <img
                  src={selectedRecipe.imageUrl}
                  alt={selectedRecipe.name}
                  className="recipe-detail-image"
                />
                <div className="recipe-detail-chip">
                  {selectedRecipe.name}
                </div>
              </div>

              <div className="selection-label">선택된 레시피</div>
              <div className="recipe-detail-name">
                {selectedRecipe.name}
              </div>
              <div className="recipe-detail-subtitle">
                {selectedRecipe.subtitle}
              </div>

              <div className="recipe-detail-block">
                <div className="recipe-detail-title">
                  레시피 컨셉
                </div>
                <div className="recipe-detail-text">
                  {selectedRecipe.description}
                </div>
              </div>

              <div className="recipe-detail-block">
                <div className="recipe-detail-title">
                  추출 과정
                </div>
                <div className="recipe-detail-text">
                  {selectedRecipe.process}
                </div>
              </div>

              <div className="recipe-detail-block">
                <div className="recipe-detail-title">
                  맛을 끌어올리는 포인트
                </div>
                <div className="recipe-detail-text">
                  {selectedRecipe.flavorTip}
                </div>
              </div>
            </div>
          ) : (
            <div className="recipe-detail-placeholder">
              왼쪽에서 레시피를 선택하면{"\n"}
              원두 사진과 함께 레시피 컨셉, 추출 과정,\n
              맛을 끌어올리는 포인트가 여기 표시됩니다.
            </div>
          )}
        </section>
      </main>
    </div>
  );
};

export default RecipeScreen;
