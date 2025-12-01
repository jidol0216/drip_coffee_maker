// src/screens/BeanScreen.tsx
import React from "react";
import type { Bean } from "../types";

type Props = {
  beans: Bean[];
  selectedBeanId: number | null;
  selectedBean: Bean | null;
  onSelectBean: (id: number) => void;
  onNext: () => void;
};

const BeanScreen: React.FC<Props> = ({
  beans,
  selectedBeanId,
  selectedBean,
  onSelectBean,
  onNext,
}) => {
  const canGoNext = !!selectedBean;

  return (
    <div className="customer-screen">
      <header className="customer-header">
        <div className="logo">BaRo Coffee</div>
        <div className="subtitle">STEP 1 · BEAN SELECTION</div>
      </header>

      <main className="customer-main">
        <section className="beans-section">
          <h1 className="section-title">원두를 선택해 주세요</h1>
          <p className="section-subtitle">
            {beans.length > 0
              ? `${beans.length}가지 원두 중 오늘의 취향을 골라 보세요.`
              : "등록된 원두가 없습니다. 관리자 화면에서 먼저 추가해 주세요."}
          </p>

          <div className="bean-grid">
            {beans.map((bean) => {
              const isSelected = bean.id === selectedBeanId;
              return (
                <button
                  key={bean.id}
                  className={`bean-card ${
                    isSelected ? "bean-card--selected" : ""
                  }`}
                  onClick={() => onSelectBean(bean.id)}
                >
                  <div className="bean-card__image-wrapper">
                    <img
                      src={bean.imageUrl}
                      alt={bean.name}
                      className="bean-card__image"
                    />
                  </div>
                  <div className="bean-card__info">
                    <div className="bean-card__name">{bean.name}</div>
                    <div className="bean-card__origin">{bean.origin}</div>
                    <div className="bean-card__note">
                      {bean.tastingNote}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        <section className="selection-info">
          {selectedBean ? (
            <>
              <div className="selection-body">
                <div className="selection-label">선택된 원두</div>
                <div className="selection-name">
                  {selectedBean.name}
                </div>
                <div className="selection-note">
                  {selectedBean.origin} · {selectedBean.tastingNote}
                </div>

                <div className="selection-tags">
                  <span className="selection-tag">
                    산미: {selectedBean.acidity}
                  </span>
                  <span className="selection-tag">
                    바디: {selectedBean.body}
                  </span>
                  <span className="selection-tag">
                    로스팅: {selectedBean.roast}
                  </span>
                </div>

                <div className="selection-description">
                  {selectedBean.description}
                </div>

                <div className="selection-recipe-title">
                  기본 추천 추출
                </div>
                <div className="selection-recipe-text">
                  {selectedBean.recommendedRecipe}
                </div>
              </div>

              <button
                className="next-button"
                onClick={onNext}
                disabled={!canGoNext}
              >
                다음 단계 · 레시피 선택
              </button>
            </>
          ) : (
            <>
              <div className="selection-placeholder">
                원두를 선택하면 향·산미·추천 레시피 정보가 여기 표시됩니다.
              </div>
              <button className="next-button" disabled>
                원두를 먼저 선택해 주세요
              </button>
            </>
          )}
        </section>
      </main>
    </div>
  );
};

export default BeanScreen;
