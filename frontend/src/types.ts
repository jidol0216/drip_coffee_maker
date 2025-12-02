// =============================
// DTO (백엔드 Raw 데이터)
// =============================
export interface BeanDto {
  id: number;
  name: string;
  origin: string;
  tasting_note: string;
  image_key: string;
  acidity: string;
  body: string;
  roast: string;
  description: string;
  recommended_recipe: string;
}

export interface PourStep {
  water: string;
  speed: "slow" | "midium" | "fast";
  circleSize: "small" | "medium" | "large";
  circleSpeed: "slow" | "midium" | "fast";
}

export interface RecipeDto {
  id: number;
  bean_id: number;   
  name: string;
  subtitle: string;
  description: string;
  process: string;
  flavor_tip: string;
  image_key: string;
  steps: PourStep[] | null;
}

// =============================
// Front-end UI Types
// =============================

export type Mode = "customer" | "admin";

export type Screen =
  | "welcome"
  | "beans"
  | "recipes"
  | "progress"
  | "end";

export interface Bean {
  id: number;
  name: string;
  origin: string;
  tastingNote: string;
  imageUrl: string;
  acidity: "높음" | "중간" | "낮음";
  body: "가벼움" | "중간" | "무거움";
  roast: string;
  description: string;
  recommendedRecipe: string;
}

export interface Recipe {
  id: number;
  bean_id: number;     
  name: string;
  subtitle: string;
  description: string;
  process: string;
  flavorTip: string;
  imageUrl: string;
  steps: PourStep[] | null;
}
