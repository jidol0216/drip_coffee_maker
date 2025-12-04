// src/api.ts
import axios from "axios";
import type { BeanDto, Bean, RecipeDto, Recipe, PourStep } from "./types";

import bean1Img from "./assets/bean1.jpg";
import bean2Img from "./assets/bean2.jpg";
import bean3Img from "./assets/bean3.jpg";
import bean4Img from "./assets/bean4.jpg";
import bean5Img from "./assets/bean5.jpg";
import bean6Img from "./assets/bean6.jpg";
import bean7Img from "./assets/bean7.jpg";
import bean8Img from "./assets/bean8.jpg";
import bean9Img from "./assets/bean9.jpg";

import recipe1Img from "./assets/recipe1.jpg";
import recipe2Img from "./assets/recipe2.jpg";
import recipe3Img from "./assets/recipe3.jpg";

const api = axios.create();

// 이미지 매핑
const beanImages: Record<string, string> = {
  bean1: bean1Img,
  bean2: bean2Img,
  bean3: bean3Img,
  bean4: bean4Img,
  bean5: bean5Img,
  bean6: bean6Img,
  bean7: bean7Img,
  bean8: bean8Img,
  bean9: bean9Img,
};

const recipeImages: Record<string, string> = {
  recipe1: recipe1Img,
  recipe2: recipe2Img,
  recipe3: recipe3Img,
};

// =============================
// BEANS
// =============================
export async function fetchBeans(): Promise<Bean[]> {
  const res = await api.get<BeanDto[]>("/api/beans");
  return res.data.map((b) => ({
    id: b.id,
    name: b.name,
    origin: b.origin,
    tastingNote: b.tasting_note,
    imageUrl: beanImages[b.image_key] ?? bean1Img,
    acidity: b.acidity as Bean["acidity"],
    body: b.body as Bean["body"],
    roast: b.roast,
    description: b.description,
    recommendedRecipe: b.recommended_recipe,
  }));
}

export async function createBean(bean: {
  name: string;
  origin: string;
  tasting_note: string;
  image_key: string;
  acidity: string;
  body: string;
  roast: string;
  description: string;
  recommended_recipe: string;
}) {
  const res = await api.post("/api/beans", bean);
  return res.data;
}

// =============================
// RECIPES
// =============================
export async function fetchRecipes(): Promise<Recipe[]> {
  const res = await api.get<RecipeDto[]>("/api/recipes");
    return res.data.map((r) => ({
    id: r.id,
    bean_id: r.bean_id,
    name: r.name,
    subtitle: r.subtitle,
    description: r.description,
    process: r.process,
    flavorTip: r.flavor_tip,
    imageUrl: recipeImages[r.image_key] ?? recipe1Img,
    steps: r.steps,
  }));
}

export async function createRecipe(params: {
  bean_id: number;
  name: string;
  subtitle: string;
  description: string;
  process: string;
  flavorTip: string;
  imageKey: string;
  steps: PourStep[];
}) {
  const res = await api.post<RecipeDto>("/api/recipes", {
    bean_id: params.bean_id,
    name: params.name,
    subtitle: params.subtitle,
    description: params.description,
    process: params.process,
    flavor_tip: params.flavorTip,
    image_key: params.imageKey,
    steps: params.steps,
  });

  const r = res.data;
  return {
    id: r.id,
    bean_id: r.bean_id,
    name: r.name,
    subtitle: r.subtitle,
    description: r.description,
    process: r.process,
    flavorTip: r.flavor_tip,
    imageUrl: recipeImages[r.image_key] ?? recipe1Img,
    steps: r.steps,
  };
}


export async function deleteBean(beanId: number) {
  await api.delete(`/api/beans/${beanId}`);
}

export async function deleteRecipe(recipeId: number) {
  await api.delete(`/api/recipes/${recipeId}`);
}

export async function startBrewing(params: {
  recipeId: number;
  beanId: number;
}) {
  const res = await api.post("/api/brew/start", {
    recipe_id: params.recipeId,
    bean_id: params.beanId,
  });

  return res.data;
}

export async function fetchBrewStatus(): Promise<{ status: string }> {
  const res = await api.get<{ status: string }>("/api/brew/status");
  return res.data;
}

export async function fetchCurrentWeight(): Promise<number | null> {
  const res = await api.get<{ latest_weight: number }>("/api/weight");

  const w = res.data.latest_weight;

  return typeof w === "number" ? w : null;
}
