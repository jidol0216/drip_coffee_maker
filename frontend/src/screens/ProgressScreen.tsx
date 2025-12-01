// src/screens/ProgressScreen.tsx
import React, { useEffect, useState } from "react";
import type { Bean, Recipe } from "../types";

import stepReadyImg from "../assets/step_ready.jpg";
import stepBeansImg from "../assets/step_beans.jpg";
import stepBloomingImg from "../assets/step_blooming.jpg";
import step1stImg from "../assets/step_1st.jpg";
import step2ndImg from "../assets/step_2nd.jpg";
import step3rdImg from "../assets/step_3rd.jpg";

type Props = {
  bean: Bean | null;
  recipe: Recipe | null;
  onExit: () => void;
  onFinish: () => void;
};

type BrewStep = {
  key: string;
  label: string;
  description: string;
  imageUrl?: string;
};

const DUMMY_STEPS: BrewStep[] = [
  {
    key: "READY",
    label: "준비",
    description: "드리퍼, 서버, 저울 등 장비와 초기 세팅을 준비합니다.",
    imageUrl: stepReadyImg,
  },
  {
    key: "POUR_BEANS",
    label: "원두 투입",
    description: "분쇄된 원두를 필터에 고르게 담습니다.",
    imageUrl: stepBeansImg,
  },
  {
    key: "BLOOMING",
    label: "블루밍",
    description: "소량의 물을 부어 원두를 적시고 향을 깨웁니다.",
    imageUrl: stepBloomingImg,
  },
  {
    key: "EXTRACT_1ST",
    label: "1차 추출",
    description: "첫 번째 물을 부어 원두 전체에 고르게 추출을 시작합니다.",
    imageUrl: step1stImg,
  },
  {
    key: "EXTRACT_2ND",
    label: "2차 추출",
    description: "두 번째 물을 부어 본 추출의 중심 구간을 만들어 줍니다.",
    imageUrl: step2ndImg,
  },
  {
    key: "EXTRACT_3RD",
    label: "3차 추출",
    description: "세 번째 물로 목표 무게까지 부드럽게 마무리합니다.",
    imageUrl: step3rdImg,
  },
  {
    key: "COMPLETE",
    label: "완료",
    description: "로봇이 포트를 제자리에 두고 추출을 마무리합니다.",
  },
];

const ProgressScreen: React.FC<Props> = ({
  bean,
  recipe,
  onExit,
  onFinish,
}) => {
  const [progressPercent, setProgressPercent] = useState(0);
  const [currentWeight, setCurrentWeight] = useState(0);
  const targetWeight = 180;

  const currentIndex = (() => {
    if (progressPercent < 7) return 0;
    if (progressPercent < 17) return 1;
    if (progressPercent < 30) return 2;
    if (progressPercent < 55) return 3;
    if (progressPercent < 80) return 4;
    if (progressPercent < 100) return 5;
    return 6;
  })();

  const currentStep = DUMMY_STEPS[currentIndex];

  useEffect(() => {
    const timer = setInterval(() => {
      setProgressPercent((prev) => {
        const next = prev + 2;
        return next >= 100 ? 100 : next;
      });

      setCurrentWeight((prev) => {
        const next = prev + targetWeight / 50;
        return next >= targetWeight ? targetWeight : next;
      });
    }, 500);

    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (progressPercent >= 100) {
      const t = setTimeout(() => {
        onFinish();
      }, 3000);
      return () => clearTimeout(t);
    }
  }, [progressPercent, onFinish]);

  return (
    <div className="progress-screen">
      <header className="customer-header">
        <div className="logo">BaRo Coffee</div>
        <div className="subtitle">STEP 3 · BREWING STATUS (DEMO)</div>
      </header>

      <main className="progress-main">
        <section className="progress-steps-card">
          <h1 className="section-title">현재 추출 진행 상황</h1>
          <p className="section-subtitle">
            데모 모드에서 로봇이 레시피에 맞춰 추출한다고 가정하고 있습니다.
          </p>

          <div className="progress-step-list">
            {DUMMY_STEPS.map((step, idx) => {
              const isDone = idx < currentIndex;
              const isCurrent = idx === currentIndex;
              return (
                <div
                  key={step.key}
                  className={`progress-step ${
                    isDone
                      ? "progress-step--done"
                      : isCurrent
                      ? "progress-step--current"
                      : ""
                  }`}
                >
                  <div className="progress-step__indicator" />
                  <div className="progress-step__content">
                    <div className="progress-step__label">
                      {step.label}
                    </div>
                    <div className="progress-step__desc">
                      {step.description}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        <section className="progress-detail-card">
          {currentStep.imageUrl && (
            <div className="progress-step-image-wrapper">
              <img
                src={currentStep.imageUrl}
                alt={currentStep.label}
                className="progress-step-image"
              />
            </div>
          )}

          <div className="progress-detail-header">
            <div className="progress-detail-title">
              {bean ? bean.name : "선택된 원두 없음"} ·{" "}
              {recipe ? recipe.name : "레시피 미선택"}
            </div>
            <div className="progress-detail-subtitle">
              현재 단계: {currentStep.label}
            </div>
          </div>

          <div className="progress-bar-wrapper">
            <div className="progress-bar-track">
              <div
                className="progress-bar-fill"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
            <div className="progress-bar-text">
              전체 진행률 {progressPercent}%
            </div>
          </div>

          <div className="progress-weight-row">
            <div className="progress-weight-block">
              <div className="progress-weight-label">현재 무게</div>
              <div className="progress-weight-value">
                {Math.round(currentWeight)} g
              </div>
            </div>
            <div className="progress-weight-block">
              <div className="progress-weight-label">목표 무게</div>
              <div className="progress-weight-value">
                {targetWeight} g
              </div>
            </div>
          </div>

          <div className="progress-message">
            {currentIndex < DUMMY_STEPS.length - 1
              ? "데모 모드에서 단계에 맞춰 진행률과 무게가 자동으로 증가합니다."
              : "추출이 완료되었습니다. 잠시 후 안내 화면으로 전환됩니다."}
          </div>

          <div className="progress-hint">
            실제 연동 시에는 로봇 컨트롤러와 무게 센서에서 전달되는{" "}
            단계·무게·시간 정보를 기반으로 이 화면이 실시간 업데이트됩니다.
          </div>
        </section>
      </main>
    </div>
  );
};

export default ProgressScreen;
