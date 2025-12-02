// src/screens/AdminScreen.tsx
import React, { useState } from "react";
import type { PourStep, Bean, Recipe } from "../types";
import {
  createRecipe,
  createBean,
  deleteBean,
  deleteRecipe,
} from "../api";

type Props = {
  onExit: () => void;
  onRecipeSaved: () => Promise<void>;
  onBeanSaved?: () => Promise<void>;
  beans: Bean[];
  recipes?: Recipe[];
};

type ActiveMenu =
  | "beanAdd"
  | "beanDelete"
  | "recipeAdd"
  | "recipeDelete"
  | "dashboard";

const AdminScreen: React.FC<Props> = ({
  onExit,
  onRecipeSaved,
  onBeanSaved,
  beans,
  recipes = [],
}) => {
  const [activeMenu, setActiveMenu] = useState<ActiveMenu>("recipeAdd");

  // =============================
  // 공통 블랭크 스텝
  // =============================
  const blankStep: PourStep = {
    water: "",
    speed: "midium",
    circleSize: "medium",
    circleSpeed: "midium",
  };

  // =============================
  // 레시피 입력 상태
  // =============================
  const [beanId, setBeanId] = useState<number>(
    beans.length > 0 ? beans[0].id : 1
  );
  const [recipeName, setRecipeName] = useState("");
  const [subtitle, setSubtitle] = useState("");
  const [description, setDescription] = useState("");
  const [process, setProcess] = useState("");
  const [flavorTip, setFlavorTip] = useState("");
  const [imageKey, setImageKey] = useState("recipe1");

  const [step1, setStep1] = useState<PourStep>(blankStep);
  const [step2, setStep2] = useState<PourStep>(blankStep);
  const [step3, setStep3] = useState<PourStep>(blankStep);

  // =============================
  // 원두 입력 상태
  // =============================
  const [beanName, setBeanName] = useState("");
  const [origin, setOrigin] = useState("");
  const [tastingNote, setTastingNote] = useState("");
  const [acidity, setAcidity] = useState("중간");
  const [body, setBody] = useState("중간");
  const [roast, setRoast] = useState("");
  const [beanImageKey, setBeanImageKey] = useState("bean1");
  const [beanDescription, setBeanDescription] = useState("");
  const [recommendedRecipe, setRecommendedRecipe] = useState("");

  // =============================
  // 공통 Step 렌더러
  // =============================
  const renderStepBlock = (
    title: string,
    step: PourStep,
    setStep: (s: PourStep) => void
  ) => (
    <div className="admin-step-block">
      <div className="admin-step-header">{title}</div>
      <div className="admin-step-grid">
        <label className="admin-field-label">
          물양 (ml)
          <input
            type="number"
            className="admin-input"
            value={step.water}
            onChange={(e) => setStep({ ...step, water: e.target.value })}
          />
        </label>

        <label className="admin-field-label">
          붓는 속도
          <select
            className="admin-select"
            value={step.speed}
            onChange={(e) =>
              setStep({ ...step, speed: e.target.value as PourStep["speed"] })
            }
          >
            <option value="slow">slow</option>
            <option value="midium">midium</option>
            <option value="fast">fast</option>
          </select>
        </label>

        <label className="admin-field-label">
          서클링 크기
          <select
            className="admin-select"
            value={step.circleSize}
            onChange={(e) =>
              setStep({
                ...step,
                circleSize: e.target.value as PourStep["circleSize"],
              })
            }
          >
            <option value="small">small</option>
            <option value="medium">medium</option>
            <option value="large">large</option>
          </select>
        </label>

        <label className="admin-field-label">
          서클링 속도
          <select
            className="admin-select"
            value={step.circleSpeed}
            onChange={(e) =>
              setStep({
                ...step,
                circleSpeed: e.target.value as PourStep["circleSpeed"],
              })
            }
          >
            <option value="slow">slow</option>
            <option value="midium">midium</option>
            <option value="fast">fast</option>
          </select>
        </label>
      </div>
    </div>
  );

  // =============================
  // 레시피 저장
  // =============================
  const handleRecipeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    const steps = [step1, step2, step3].filter((s) => s.water !== "");

    await createRecipe({
      bean_id: beanId,
      name: recipeName,
      subtitle,
      description,
      process,
      flavorTip,
      imageKey,
      steps,
    });

    alert("레시피 저장 완료!");

    // reset
    setRecipeName("");
    setSubtitle("");
    setDescription("");
    setProcess("");
    setFlavorTip("");
    setImageKey("recipe1");
    setStep1(blankStep);
    setStep2(blankStep);
    setStep3(blankStep);

    await onRecipeSaved();
  };

  // =============================
  // 원두 저장
  // =============================
  const handleBeanSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    await createBean({
      name: beanName,
      origin,
      tasting_note: tastingNote,
      acidity,
      body,
      roast,
      image_key: beanImageKey,
      description: beanDescription,
      recommended_recipe: recommendedRecipe,
    });

    alert("원두 저장 완료!");

    // reset
    setBeanName("");
    setOrigin("");
    setTastingNote("");
    setAcidity("중간");
    setBody("중간");
    setRoast("");
    setBeanImageKey("bean1");
    setBeanDescription("");
    setRecommendedRecipe("");

    if (onBeanSaved) await onBeanSaved();
  };

  // =============================
  // 원두 삭제 화면
  // =============================
  const renderBeanDelete = () => (
    <div>
      <h2 className="admin-main-title">원두 삭제</h2>
      {beans.length === 0 ? (
        <div>등록된 원두 없음</div>
      ) : (
        <ul>
          {beans.map((b) => (
            <li key={b.id} className="admin-list-item">
              {b.name}
              <button
                className="admin-danger-btn"
                onClick={async () => {
                  if (window.confirm(`${b.name} 원두 삭제할까요?`)) {
                    await deleteBean(b.id);
                    if (onBeanSaved) await onBeanSaved();
                  }
                }}
              >
                삭제
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );

  // =============================
  // 레시피 삭제 화면
  // =============================
  const renderRecipeDelete = () => (
    <div>
      <h2 className="admin-main-title">레시피 삭제</h2>
      {recipes.length === 0 ? (
        <div>등록된 레시피 없음</div>
      ) : (
        <ul>
          {recipes.map((r) => (
            <li key={r.id} className="admin-list-item">
              {r.name}
              <button
                className="admin-danger-btn"
                onClick={async () => {
                  if (window.confirm(`${r.name} 레시피 삭제할까요?`)) {
                    await deleteRecipe(r.id);
                    await onRecipeSaved();
                  }
                }}
              >
                삭제
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );

  // =============================
  // 메인 패널 스위치
  // =============================
  const renderMainPanel = () => {
    switch (activeMenu) {
      case "beanAdd":
        return (
          <form className="admin-recipe-form" onSubmit={handleBeanSubmit}>
            <h2 className="admin-main-title">원두 추가</h2>

            <label className="admin-field-label">
              원두 이름
              <input
                className="admin-input"
                value={beanName}
                onChange={(e) => setBeanName(e.target.value)}
              />
            </label>

            <label className="admin-field-label">
              원산지
              <input
                className="admin-input"
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
              />
            </label>

            <label className="admin-field-label">
              향미
              <input
                className="admin-input"
                value={tastingNote}
                onChange={(e) => setTastingNote(e.target.value)}
              />
            </label>

            <label className="admin-field-label">
              산미
              <select
                className="admin-select"
                value={acidity}
                onChange={(e) => setAcidity(e.target.value)}
              >
                <option value="낮음">낮음</option>
                <option value="중간">중간</option>
                <option value="높음">높음</option>
              </select>
            </label>

            <label className="admin-field-label">
              바디
              <select
                className="admin-select"
                value={body}
                onChange={(e) => setBody(e.target.value)}
              >
                <option value="가벼움">가벼움</option>
                <option value="중간">중간</option>
                <option value="묵직함">묵직함</option>
              </select>
            </label>

            <label className="admin-field-label">
              로스팅
              <input
                className="admin-input"
                value={roast}
                onChange={(e) => setRoast(e.target.value)}
              />
            </label>

            <label className="admin-field-label">
              이미지
              <select
                className="admin-select"
                value={beanImageKey}
                onChange={(e) => setBeanImageKey(e.target.value)}
              >
                {Array.from({ length: 9 }, (_, i) => (
                  <option key={i} value={`bean${i + 1}`}>
                    bean{i + 1}
                  </option>
                ))}
              </select>
            </label>

            <label className="admin-field-label">
              설명
              <textarea
                className="admin-input"
                value={beanDescription}
                onChange={(e) => setBeanDescription(e.target.value)}
                style={{ minHeight: 80 }}
              />
            </label>

            <label className="admin-field-label">
              추천 레시피 설명
              <textarea
                className="admin-input"
                value={recommendedRecipe}
                onChange={(e) => setRecommendedRecipe(e.target.value)}
                style={{ minHeight: 80 }}
              />
            </label>

            <button className="admin-primary-btn" type="submit">
              저장
            </button>
          </form>
        );

      case "beanDelete":
        return renderBeanDelete();

      case "recipeAdd":
        return (
          <form className="admin-recipe-form" onSubmit={handleRecipeSubmit}>
            <h2 className="admin-main-title">레시피 추가</h2>

            <label className="admin-field-label">
              원두 선택
              <select
                className="admin-select"
                value={beanId}
                onChange={(e) => setBeanId(Number(e.target.value))}
              >
                {beans.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="admin-field-label">
              레시피 이름
              <input
                className="admin-input"
                value={recipeName}
                onChange={(e) => setRecipeName(e.target.value)}
              />
            </label>

            <label className="admin-field-label">
              부제
              <input
                className="admin-input"
                value={subtitle}
                onChange={(e) => setSubtitle(e.target.value)}
              />
            </label>

            <label className="admin-field-label">
              설명
              <textarea
                className="admin-input"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                style={{ minHeight: 80 }}
              />
            </label>

            <label className="admin-field-label">
              추출 과정
              <textarea
                className="admin-input"
                value={process}
                onChange={(e) => setProcess(e.target.value)}
                style={{ minHeight: 80 }}
              />
            </label>

            <label className="admin-field-label">
              맛 포인트
              <textarea
                className="admin-input"
                value={flavorTip}
                onChange={(e) => setFlavorTip(e.target.value)}
                style={{ minHeight: 80 }}
              />
            </label>

            <label className="admin-field-label">
              이미지 선택
              <select
                className="admin-select"
                value={imageKey}
                onChange={(e) => setImageKey(e.target.value)}
              >
                <option value="recipe1">recipe1</option>
                <option value="recipe2">recipe2</option>
                <option value="recipe3">recipe3</option>
              </select>
            </label>

            {renderStepBlock("1차 추출", step1, setStep1)}
            {renderStepBlock("2차 추출", step2, setStep2)}
            {renderStepBlock("3차 추출", step3, setStep3)}

            <button className="admin-primary-btn" type="submit">
              저장
            </button>
          </form>
        );

      case "recipeDelete":
        return renderRecipeDelete();

      default:
        return <div>준비 중…</div>;
    }
  };

  // =============================
  // 최종 렌더링
  // =============================
  return (
    <div className="admin-screen" onClick={onExit}>
      <div className="admin-panel" onClick={(e) => e.stopPropagation()}>
        {/* 헤더 */}
        <header className="admin-header">
          <div>
            <div className="admin-header-title">BaRo Coffee Admin</div>
            <div className="admin-header-sub">
              핸드드립 로봇 · 레시피 & 매장 설정
            </div>
          </div>
          <button className="admin-close-btn" onClick={onExit}>
            고객 화면
          </button>
        </header>

        {/* 메뉴 + 본문 */}
        <div className="admin-body">
          <nav className="admin-menu">
            <div className="admin-menu-label">원두 관리</div>
            <button
              className={`admin-menu-item ${
                activeMenu === "beanAdd" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("beanAdd")}
            >
              원두 추가
            </button>
            <button
              className={`admin-menu-item ${
                activeMenu === "beanDelete" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("beanDelete")}
            >
              원두 삭제
            </button>

            <div className="admin-menu-divider" />

            <div className="admin-menu-label">레시피 관리</div>
            <button
              className={`admin-menu-item ${
                activeMenu === "recipeAdd" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("recipeAdd")}
            >
              레시피 추가
            </button>
            <button
              className={`admin-menu-item ${
                activeMenu === "recipeDelete" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("recipeDelete")}
            >
              레시피 삭제
            </button>
          </nav>

          <section className="admin-main">{renderMainPanel()}</section>
        </div>
      </div>
    </div>
  );
};

export default AdminScreen;
