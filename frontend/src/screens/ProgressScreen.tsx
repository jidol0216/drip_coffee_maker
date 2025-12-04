// src/screens/ProgressScreen.tsx
import React, { useEffect, useState } from "react";
import type { Bean, Recipe } from "../types";

import stepReadyImg from "../assets/step_ready.jpg";
import stepBeansImg from "../assets/step_beans.jpg";
import stepBloomingImg from "../assets/step_blooming.jpg";
import step1stImg from "../assets/step_1st.jpg";
import step2ndImg from "../assets/step_2nd.jpg";
import step3rdImg from "../assets/step_3rd.jpg";
import { fetchBrewStatus, fetchCurrentWeight } from "../api";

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

const STEPS: BrewStep[] = [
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

// 로봇/백엔드가 보내는 status 문자열 → 화면상의 STEP key로 매핑
function mapBackendStatusToStepKey(rawStatus: string | null | undefined): string {
  if (!rawStatus) return "READY";

  const status = rawStatus.toLowerCase(); // ex) "blooming:1", "extract_2:2", "ready", "done"

  if (status.startsWith("ready")) return "READY";
  if (status.startsWith("preparing")) return "POUR_BEANS";
  if (status.startsWith("blooming")) return "BLOOMING";
  if (status.startsWith("extract_1")) return "EXTRACT_1ST";
  if (status.startsWith("extract_2")) return "EXTRACT_2ND";
  if (status.startsWith("extract_3")) return "EXTRACT_3RD";
  if (status.startsWith("done") || status.startsWith("complete")) return "COMPLETE";

  // 그 밖의 값이 오면 일단 READY로 처리
  return "READY";
}

const ProgressScreen: React.FC<Props> = ({
  bean,
  recipe,
  onExit,
  onFinish,
}) => {
  // 현재 STEP key ("READY" | "BLOOMING" | "EXTRACT_1ST" | ...)
  const [currentStepKey, setCurrentStepKey] = useState<string>("READY");

  // 진행률 / 무게
  const [progressPercent, setProgressPercent] = useState(0);
  const [currentWeight, setCurrentWeight] = useState<number | null>(null);
  // const targetWeight = 180;

  // 현재 step index
  const currentIndex = (() => {
    const idx = STEPS.findIndex((s) => s.key === currentStepKey);
    return idx === -1 ? 0 : idx;
  })();

  const currentStep = STEPS[currentIndex];

  // ========================================
  // 백엔드 /brew/status 폴링 → currentStepKey 업데이트
  // ========================================
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const data = await fetchBrewStatus(); // { status: string }
        const key = mapBackendStatusToStepKey(data.status);
        setCurrentStepKey(key);
      } catch (e) {
        console.error("브루잉 상태 조회 실패", e);
      }
    }, 1000); // 1초마다 폴링

    return () => clearInterval(interval);
  }, []);

// ========================================
// 현재 무게 센서 값 폴링 (/api/weight)
// ========================================
useEffect(() => {
  let isMounted = true;

  const pollWeight = async () => {
    try {
      const w = await fetchCurrentWeight();
      console.log("weight from api:", w);
      if (!isMounted) return;
      if (typeof w === "number") {
        setCurrentWeight(w);
      }
    } catch (e) {
      console.error("현재 무게 조회 실패", e);
    }
  };

  // 처음 한 번 호출
  pollWeight();
  // 200ms마다 한 번씩 (5Hz 정도, 토픽 20Hz보다 약간 느리게)
  const id = setInterval(pollWeight, 200);

  return () => {
    isMounted = false;
    clearInterval(id);
  };
}, []);

  // ========================================
  // STEP에 따라 진행률 계산 (간단 매핑)
  // ========================================
  useEffect(() => {
    // STEP별 표시용 진행률 값
    const progressByStep: Record<string, number> = {
      READY: 5,
      POUR_BEANS: 10,
      BLOOMING: 30,
      EXTRACT_1ST: 50,
      EXTRACT_2ND: 75,
      EXTRACT_3RD: 90,
      COMPLETE: 100,
    };

    const p = progressByStep[currentStepKey] ?? 0;
    setProgressPercent(p);
  }, [currentStepKey]);

  // ========================================
  // COMPLETE 상태가 되면 몇 초 후 onFinish 호출
  // ========================================
  useEffect(() => {
    if (currentStepKey === "COMPLETE") {
      const t = setTimeout(() => {
        onFinish();
      }, 3000);
      return () => clearTimeout(t);
    }
  }, [currentStepKey, onFinish]);

  return (
    <div className="progress-screen">
      <header className="customer-header">
        <div className="logo">BaRo Coffee</div>
        <div className="subtitle">STEP 3 · BREWING STATUS</div>
      </header>

      <main className="progress-main">
        <section className="progress-steps-card">
          <h1 className="section-title">현재 추출 진행 상황</h1>
          <p className="section-subtitle">
            로봇의 상태에 따라 실시간으로 추출 단계를 표시합니다.
          </p>

          <div className="progress-step-list">
            {STEPS.map((step, idx) => {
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
                {currentWeight !== null ? `${currentWeight.toFixed(1)} g` : "--.- g"}
              </div>
            </div>
          </div>

          <div className="progress-message">
            {currentStepKey !== "COMPLETE"
              ? "로봇 컨트롤러에서 전달되는 단계 정보를 기반으로 실시간으로 화면이 갱신됩니다."
              : "추출이 완료되었습니다. 잠시 후 안내 화면으로 전환됩니다."}
          </div>

          <div className="progress-hint">
            무게는 로드셀 센서를 통해 실시간으로 측정되고 있습니다.
          </div>
        </section>
      </main>
    </div>
  );
};

export default ProgressScreen;
