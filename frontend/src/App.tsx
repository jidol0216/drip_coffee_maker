// src/App.tsx
import React, { useState, useEffect } from "react";
import "./App.css";

import type { Mode, Screen, Bean, Recipe } from "./types";
import { fetchBeans, fetchRecipes, startBrewing } from "./api";

import WelcomeScreen from "./screens/WelcomeScreen";
import BeanScreen from "./screens/BeanScreen";
import RecipeScreen from "./screens/RecipeScreen";
import ProgressScreen from "./screens/ProgressScreen";
import EndScreen from "./screens/EndScreen";
import AdminScreen from "./screens/AdminScreen";

function App() {
  const [mode, setMode] = useState<Mode>("customer");
  const [screen, setScreen] = useState<Screen>("welcome");
  const [secretTapCount, setSecretTapCount] = useState(0);

  const [beans, setBeans] = useState<Bean[]>([]);
  const [recipes, setRecipes] = useState<Recipe[]>([]);

  const [selectedBeanId, setSelectedBeanId] = useState<number | null>(null);
  const [selectedRecipeId, setSelectedRecipeId] = useState<number | null>(null);

  // ========================================
  // 초기 데이터 로딩
  // ========================================
  useEffect(() => {
    async function load() {
      try {
        const [beanData, recipeData] = await Promise.all([
          fetchBeans(),
          fetchRecipes(),
        ]);
        setBeans(beanData);
        setRecipes(recipeData);
      } catch (e) {
        console.error("초기 데이터 로딩 실패", e);
      }
    }
    load();
  }, []);

  // ========================================
  // Admin 진입 (3번 터치)
  // ========================================
  const handleSecretTap = () => {
    const next = secretTapCount + 1;
    if (next >= 3) {
      setMode("admin");
      setSecretTapCount(0);
    } else {
      setSecretTapCount(next);
    }
  };

  const handleExitAdmin = () => {
    setMode("customer");
  };

  // ========================================
  // Bean & Recipe 선택
  // ========================================
  const handleSelectBean = (beanId: number) => {
    setSelectedBeanId(beanId);
    setSelectedRecipeId(null);
  };

  const selectedBean = beans.find((b) => b.id === selectedBeanId) || null;
  const selectedRecipe = recipes.find((r) => r.id === selectedRecipeId) || null;

  // ========================================
  // 고객 화면으로 복귀
  // ========================================
  const goHomeAndReset = () => {
    setScreen("welcome");
    setSelectedBeanId(null);
    setSelectedRecipeId(null);
  };

  // ========================================
  // Admin → 데이터 새로고침
  // ========================================
  const reloadBeans = async () => {
    setBeans(await fetchBeans());
  };

  const reloadRecipes = async () => {
    setRecipes(await fetchRecipes());
  };

  // ========================================
  // 레시피 시작 (프론트 → 백엔드 → ROS2)
  // ========================================
  const handleStartRecipe = async () => {
    if (!selectedRecipeId || !selectedBean) {
      console.warn("레시피 또는 원두가 선택되지 않았습니다.");
      return;
    }

    try {
      // 1) 백엔드에 "이 레시피로 시작해라" 요청
      await startBrewing({
        recipeId: selectedRecipeId,
        beanId: selectedBean.id,
      });

      // 2) 성공하면 브루잉 진행 화면으로 전환
      setScreen("progress");
    } catch (e) {
      console.error("브루잉 시작 요청 실패", e);
      // TODO: 나중에 UI로 에러 표시 (토스트, 모달 등)
    }
  };

  // ========================================
  // 화면 렌더링
  // ========================================
  return (
    <div className="app-root">
      {/* 관리자 진입 히든 버튼 */}
      {mode !== "admin" && (
        <button
          className="admin-hit-area"
          onClick={handleSecretTap}
          aria-label="admin mode area"
        />
      )}

      {/* ================================ */}
      {/* 관리자 모드 */}
      {/* ================================ */}
      {mode === "admin" ? (
        <AdminScreen
          onExit={handleExitAdmin}
          onRecipeSaved={reloadRecipes}
          onBeanSaved={reloadBeans}
          beans={beans}
          recipes={recipes}  
        />
      ) : (
        <>
          {screen === "welcome" ? (
            <WelcomeScreen onEnter={() => setScreen("beans")} />
          ) : screen === "beans" ? (
            <BeanScreen
              beans={beans}
              selectedBeanId={selectedBeanId}
              selectedBean={selectedBean}
              onSelectBean={handleSelectBean}
              onNext={() => setScreen("recipes")}
            />
          ) : screen === "recipes" ? (
            <RecipeScreen
              bean={selectedBean}
              recipes={recipes}
              selectedRecipe={selectedRecipe}
              selectedRecipeId={selectedRecipeId}
              onSelectRecipe={setSelectedRecipeId}
              onBack={() => setScreen("beans")}
              onStartRecipe={handleStartRecipe}
            />
          ) : screen === "progress" ? (
            <ProgressScreen
              bean={selectedBean}
              recipe={selectedRecipe}
              onExit={goHomeAndReset}
              onFinish={() => setScreen("end")}
            />
          ) : (
            <EndScreen onRestart={goHomeAndReset} />
          )}
        </>
      )}
    </div>
  );
}

export default App;
