// src/App.tsx
import { useState } from "react";
import "./App.css";

// 원두 이미지 import
import bean1Img from "./assets/bean1.jpg";
import bean2Img from "./assets/bean2.jpg";
import bean3Img from "./assets/bean3.jpg";
import bean4Img from "./assets/bean4.jpg";
import bean5Img from "./assets/bean5.jpg";
import bean6Img from "./assets/bean6.jpg";
import bean7Img from "./assets/bean7.jpg";
import bean8Img from "./assets/bean8.jpg";
import bean9Img from "./assets/bean9.jpg";

// 레시피 이미지 import
import recipe1Img from "./assets/recipe1.jpg";
import recipe2Img from "./assets/recipe2.jpg";
import recipe3Img from "./assets/recipe3.jpg";

type Mode = "customer" | "admin";
type Screen = "welcome" | "beans" | "recipes" | "progress" | "end";

type Bean = {
  id: number;
  name: string;
  origin: string;
  tastingNote: string;
  imageUrl: string;

  acidity: "낮음" | "중간" | "높음";
  body: "가벼움" | "중간" | "묵직함";
  roast: string;
  description: string;
  recommendedRecipe: string;
};

type Recipe = {
  id: number;
  name: string;
  subtitle: string;
  description: string;
  process: string;
  flavorTip: string;
  imageUrl: string;
};

const BEANS: Bean[] = [
  {
    id: 1,
    name: "에티오피아",
    origin: "Ethiopia",
    tastingNote: "플로럴, 복숭아",
    imageUrl: bean1Img,
    acidity: "높음",
    body: "가벼움",
    roast: "라이트~미디엄 로스트",
    description:
      "꽃향과 복숭아, 감귤류 느낌이 나는 밝고 화사한 원두입니다.\n\n산뜻한 산미와 깨끗한 피니시가 특징이라 아이스 핸드드립에도 잘 어울립니다.",
    recommendedRecipe:
      "원두 18g / 물 270g, 추출 시간 2분 30초 내외.\n\n92~93℃의 비교적 낮은 온도에서 여러 번 나누어 부어주면 향이 잘 살아납니다.",
  },
  {
    id: 2,
    name: "케냐",
    origin: "Kenya",
    tastingNote: "블랙커런트, 와이니",
    imageUrl: bean2Img,
    acidity: "높음",
    body: "중간",
    roast: "미디엄 로스트",
    description:
      "블랙커런트와 포도주 같은 와이니한 느낌이 강한 개성 있는 원두입니다.\n\n산미가 또렷하고 단맛도 좋아 Tasting용으로 많이 사용됩니다.",
    recommendedRecipe:
      "원두 18g / 물 270g, 93~94℃.\n\n30초 블루밍 후 2~3회에 나누어 빠르게 부어주면 화사한 산미와 단맛을 동시에 느낄 수 있습니다.",
  },
  {
    id: 3,
    name: "콜롬비아",
    origin: "Colombia",
    tastingNote: "넛티, 밸런스",
    imageUrl: bean3Img,
    acidity: "중간",
    body: "중간",
    roast: "미디엄 로스트",
    description:
      "견과류와 카라멜 계열 향, 산미와 단맛이 균형 잡힌 대표적인 밸런스형 원두입니다.\n\n누구에게나 무난하게 추천하기 좋은 스타일입니다.",
    recommendedRecipe:
      "원두 18g / 물 270g, 93℃ 전후.\n\n40초 블루밍 후 2분 30초~3분 추출, 중간 속도로 부어 균일한 추출을 노려주세요.",
  },
  {
    id: 4,
    name: "과테말라",
    origin: "Guatemala",
    tastingNote: "카카오, 스파이스",
    imageUrl: bean4Img,
    acidity: "중간",
    body: "묵직함",
    roast: "미디엄~미디엄 다크",
    description:
      "카카오파우더·다크 초콜릿·은은한 향신료 느낌이 나는 깊은 맛의 커피입니다.\n\n묵직한 바디감과 적당한 산미가 조화를 이룹니다.",
    recommendedRecipe:
      "원두 18g / 물 270g, 93~94℃.\n\n30초 블루밍 후 중앙 집중형 포어링으로 2분 30초 내외 추출, 진한 맛을 원하면 분쇄를 조금 더 곱게 조정합니다.",
  },
  {
    id: 5,
    name: "브라질",
    origin: "Brazil",
    tastingNote: "초콜릿, 고소함",
    imageUrl: bean5Img,
    acidity: "낮음",
    body: "중간",
    roast: "미디엄~다크 로스트",
    description:
      "견과류와 밀크 초콜릿, 구수한 곡물 향이 특징인 부드러운 원두입니다.\n\n산미가 낮아 누구나 편하게 마실 수 있고 라떼·아메리카노에 잘 어울립니다.",
    recommendedRecipe:
      "원두 17~18g / 물 260~270g, 92~93℃.\n\n천천히 일정하게 부어주며 3분 안팎 추출하면 진하고 고소한 아메리카노 베이스가 됩니다.",
  },
  {
    id: 6,
    name: "예멘",
    origin: "Yemen",
    tastingNote: "스파이시, 와인",
    imageUrl: bean6Img,
    acidity: "중간",
    body: "묵직함",
    roast: "미디엄 로스트",
    description:
      "고급 향신료와 건과일, 와인 같은 매력적인 향을 가진 개성 강한 원두입니다.\n\n천천히 향을 음미하면서 마시기 좋은 스타일입니다.",
    recommendedRecipe:
      "원두 18g / 물 270g, 93℃.\n\n40초 이상 블루밍으로 가스를 충분히 제거한 뒤 2~3회 나누어 부어 3분 이내로 마무리합니다.",
  },
  {
    id: 7,
    name: "에스프레소 블렌드",
    origin: "Blend",
    tastingNote: "다크초콜릿, 바디",
    imageUrl: bean7Img,
    acidity: "낮음",
    body: "묵직함",
    roast: "다크 로스트",
    description:
      "바디감이 좋고 다크초콜릿·카라멜 계열의 진한 맛이 나는 블렌드입니다.\n\n에스프레소와 라떼용 베이스로 설계된 프로파일에 가깝습니다.",
    recommendedRecipe:
      "핸드드립 기준 원두 18g / 물 260g, 93℃.\n\n비교적 빠른 추출(2분 30초 근처)로 쓴맛이 과하지 않게 잡아주는 것이 포인트입니다.",
  },
  {
    id: 8,
    name: "하우스 블렌드",
    origin: "Blend",
    tastingNote: "밸런스, 데일리",
    imageUrl: bean8Img,
    acidity: "중간",
    body: "중간",
    roast: "미디엄 로스트",
    description:
      "산미·단맛·바디감이 모두 무난하게 조화된 데일리용 블렌드입니다.\n\n매일 마셔도 질리지 않는 커피를 목표로 설계된 레시피입니다.",
    recommendedRecipe:
      "원두 18g / 물 270g, 93℃.\n\n30초 블루밍 후 2분 30초~3분 추출, 포트 움직임을 과하게 주지 않고 안정적으로 부어주는 것이 좋습니다.",
  },
  {
    id: 9,
    name: "시즌 한정",
    origin: "Seasonal",
    tastingNote: "바리스타 추천",
    imageUrl: bean9Img,
    acidity: "중간",
    body: "중간",
    roast: "원두 수급에 따라 상이",
    description:
      "현재 시즌에 맞게 바리스타가 큐레이션한 스페셜티 원두입니다.\n\n매 시즌마다 다른 원두가 들어오므로, 매장 안내를 참고해 주세요.",
    recommendedRecipe:
      "매장 안내되는 시즌 레시피를 기준으로 사용하세요.\n\n기본 가이드는 원두 18g / 물 270g, 92~93℃입니다.",
  },
];

const RECIPES: Recipe[] = [
  {
    id: 1,
    name: "클래식 밸런스 드립",
    subtitle: "산미·단맛·바디를 고르게",
    description:
      "가장 기본이 되는 호텔 스타일 핸드드립 레시피입니다.\n\n대부분의 원두에서 무난하고 균형 잡힌 맛이 나오도록 설계된 레시피입니다.",
    process:
      "① 분쇄: 중간 굵기\n\n② 물 온도: 93℃ 전후\n\n③ 블루밍: 원두의 2배(약 36g) 주입 후 30~40초 대기\n\n④ 이후 2~3회에 나누어 부어 총 2분 30초~3분 안에 270g 추출",
    flavorTip:
      "물줄기를 일정하게 유지하면 균형 잡힌 한 잔이 나옵니다.\n\n새로운 원두를 처음 테스트할 때 기준 레시피로 사용하기 좋습니다.",
    imageUrl: recipe1Img,
  },
  {
    id: 2,
    name: "아로마 & 산미 강조",
    subtitle: "향과 과실감을 또렷하게",
    description:
      "꽃·과일 향을 최대한 살리고 싶은 싱글 오리진용 레시피입니다.\n\n상큼하고 화사한 한 잔을 원할 때 선택하세요.",
    process:
      "① 분쇄: 기본보다 약간 더 곱게\n\n② 물 온도: 92~93℃\n\n③ 블루밍: 원두의 2.5배(약 45g) 주입 후 40초 대기\n\n④ 이후 3~4회에 나누어 안쪽→바깥쪽으로 부드럽게 부어 2분 20초~2분 40초 추출",
    flavorTip:
      "블루밍을 충분히 해주면 과실 향과 산미가 또렷해집니다.\n\n가늘고 섬세한 물줄기를 유지하면 쓴맛은 줄이고 향과 산미를 극대화할 수 있습니다.",
    imageUrl: recipe2Img,
  },
  {
    id: 3,
    name: "바디 & 단맛 강조",
    subtitle: "묵직하고 달콤한 디저트용",
    description:
      "브라질·블렌드처럼 고소하고 초콜릿 느낌이 강한 원두에 어울립니다.\n\n디저트와 함께 마시는 진하고 포근한 한 잔을 위한 레시피입니다.",
    process:
      "① 분쇄: 기본보다 약간 더 굵게\n\n② 물 온도: 93~94℃\n\n③ 블루밍: 원두의 1.5~2배(약 30~36g) 주입 후 30초 대기\n\n④ 이후 2~3회에 나누어 중앙 위주로 천천히 부어 2분 40초~3분 10초 추출",
    flavorTip:
      "중앙 위주로 천천히 부어주면 바디감이 또렷하게 살아납니다.\n\n산미는 살짝 눌러주고 단맛과 구수함을 강조해, 디저트와 잘 어울리는 프로파일이 됩니다.",
    imageUrl: recipe3Img,
  },
];

function App() {
  const [mode, setMode] = useState<Mode>("customer");
  const [screen, setScreen] = useState<Screen>("welcome");
  const [secretTapCount, setSecretTapCount] = useState(0);
  const [selectedBeanId, setSelectedBeanId] = useState<number | null>(null);
  const [selectedRecipeId, setSelectedRecipeId] = useState<number | null>(null);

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

  const handleSelectBean = (beanId: number) => {
    setSelectedBeanId(beanId);
    setSelectedRecipeId(null);
  };

  const selectedBean = BEANS.find((b) => b.id === selectedBeanId) || null;
  const selectedRecipe =
    RECIPES.find((r) => r.id === selectedRecipeId) || null;

  const goHomeAndReset = () => {
    setScreen("welcome");
    setSelectedBeanId(null);
    setSelectedRecipeId(null);
  };

  return (
    <div className="app-root">
      {/* 숨겨진 Admin 진입 영역 */}
      {mode !== "admin" && (
        <button
          className="admin-hit-area"
          onClick={handleSecretTap}
          aria-label="admin mode area"
        />
      )}

      {mode === "admin" ? (
        <AdminScreen onExit={handleExitAdmin} />
      ) : screen === "welcome" ? (
        <WelcomeScreen onEnter={() => setScreen("beans")} />
      ) : screen === "beans" ? (
        <CustomerScreen
          beans={BEANS}
          selectedBeanId={selectedBeanId}
          selectedBean={selectedBean}
          onSelectBean={handleSelectBean}
          onNext={() => setScreen("recipes")}
        />
      ) : screen === "recipes" ? (
        <RecipeScreen
          bean={selectedBean}
          recipes={RECIPES}
          selectedRecipe={selectedRecipe}
          selectedRecipeId={selectedRecipeId}
          onSelectRecipe={setSelectedRecipeId}
          onBack={() => setScreen("beans")}
          onStartRecipe={() => setScreen("progress")}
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
    </div>
  );
}

/* ---------- Welcome Screen ---------- */

type WelcomeProps = {
  onEnter: () => void;
};

function WelcomeScreen({ onEnter }: WelcomeProps) {
  return (
    <div className="welcome-screen" onClick={onEnter}>
      {/* 패널 안쪽은 클릭 막지 않음 */}
      <div className="welcome-panel">
        <div className="welcome-logo-main">BaRo Coffee</div>
        <div className="welcome-logo-sub">HAND DRIP EXPERIENCE</div>
        <div className="welcome-divider" />
        <p className="welcome-copy">
          사람의 레시피와 로봇의 정밀함이 만나는 곳, BaRo Coffee.{"\n"}
          커피 한 잔으로 오늘 하루를 특별하게 시작해보세요.
        </p>
        <div className="welcome-hint">화면을 터치하면 시작합니다</div>
      </div>
    </div>
  );
}

/* ---------- Bean 선택 Screen ---------- */

type CustomerProps = {
  beans: Bean[];
  selectedBeanId: number | null;
  selectedBean: Bean | null;
  onSelectBean: (id: number) => void;
  onNext: () => void;
};

function CustomerScreen({
  beans,
  selectedBeanId,
  selectedBean,
  onSelectBean,
  onNext,
}: CustomerProps) {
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
            9가지 원두 중 오늘의 취향을 골라 보세요.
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
                원두를 선택하면 향·산미·추천 레시피 정보가 여기
                표시됩니다.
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
}

/* ---------- Recipe 선택 Screen ---------- */

type RecipeScreenProps = {
  bean: Bean | null;
  recipes: Recipe[];
  selectedRecipe: Recipe | null;
  selectedRecipeId: number | null;
  onSelectRecipe: (id: number) => void;
  onBack: () => void;
  onStartRecipe: () => void;
};

function RecipeScreen({
  bean,
  recipes,
  selectedRecipe,
  selectedRecipeId,
  onSelectRecipe,
  onBack,
  onStartRecipe,
}: RecipeScreenProps) {
  const canConfirm = !!selectedRecipeId;

  const handleStartClick = () => {
    if (!canConfirm) return;
    // 추후 백엔드 연동 시 여기서 POST /api/sequence/start 호출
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
              ? `${bean.name} 원두에 어울리는 3가지 추출 스타일입니다.`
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
}

/* ---------- Progress(진행 상황) Screen ---------- */

type ProgressScreenProps = {
  bean: Bean | null;
  recipe: Recipe | null;
  onExit: () => void;
  onFinish: () => void;
};

type BrewStep = {
  key: string;
  label: string;
  description: string;
};

const DUMMY_STEPS: BrewStep[] = [
  {
    key: "READY",
    label: "준비",
    description: "장비와 저울을 초기화합니다.",
  },
  {
    key: "RINSING",
    label: "린싱",
    description: "필터와 서버를 뜨거운 물로 예열합니다.",
  },
  {
    key: "POUR_BEANS",
    label: "원두 투입",
    description: "갈린 원두를 필터에 고르게 담습니다.",
  },
  {
    key: "BLOOMING",
    label: "블루밍",
    description: "소량의 물을 부어 향을 깨웁니다.",
  },
  {
    key: "EXTRACTING_MAIN",
    label: "메인 추출",
    description: "레시피에 맞춰 본 추출을 진행합니다.",
  },
  {
    key: "COMPLETE",
    label: "완료",
    description: "로봇이 포트를 제자리에 두고 대기합니다.",
  },
];

function ProgressScreen({
  bean,
  recipe,
  onExit,
  onFinish,
}: ProgressScreenProps) {
  // 지금은 더미 값으로 UI만 보여줌
  const currentStepKey = "BLOOMING";
  const progressPercent = 65;
  const currentWeight = 120;
  const targetWeight = 180;

  const currentIndex = DUMMY_STEPS.findIndex(
    (s) => s.key === currentStepKey
  );

  return (
    <div className="progress-screen">
      <header className="customer-header">
        <div className="logo">BaRo Coffee</div>
        <div className="subtitle">STEP 3 · BREWING STATUS</div>
      </header>

      <main className="progress-main">
        {/* 왼쪽: 단계 타임라인 */}
        <section className="progress-steps-card">
          <h1 className="section-title">현재 추출 진행 상황</h1>
          <p className="section-subtitle">
            로봇이 레시피에 맞춰 자동으로 추출을 진행 중입니다.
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

          <div className="progress-actions">
            <button className="secondary-button" onClick={onExit}>
              처음 화면으로 돌아가기
            </button>
            <button className="primary-button" onClick={onFinish}>
              추출 완료 · 안내 화면
            </button>
          </div>
        </section>

        {/* 오른쪽: 현재 단계 상세 */}
        <section className="progress-detail-card">
          <div className="progress-detail-header">
            <div className="progress-detail-title">
              {bean ? bean.name : "선택된 원두 없음"} ·{" "}
              {recipe ? recipe.name : "레시피 미선택"}
            </div>
            <div className="progress-detail-subtitle">
              현재 단계: {DUMMY_STEPS[currentIndex].label}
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
              <div className="progress-weight-label">
                현재 무게
              </div>
              <div className="progress-weight-value">
                {currentWeight} g
              </div>
            </div>
            <div className="progress-weight-block">
              <div className="progress-weight-label">
                목표 무게
              </div>
              <div className="progress-weight-value">
                {targetWeight} g
              </div>
            </div>
          </div>

          <div className="progress-message">
            블루밍 단계에서 향을 깨우는 중입니다. 로봇이 레시피에 맞춰
            물줄기와 각도를 자동으로 조절합니다.
          </div>

          <div className="progress-hint">
            실제 연동 시에는 로봇 컨트롤러와 무게 센서에서 전달되는{" "}
            <br />
            단계·무게·시간 정보를 기반으로 이 화면이 실시간
            업데이트됩니다.
          </div>
        </section>
      </main>
    </div>
  );
}

/* ---------- End Screen ---------- */

type EndScreenProps = {
  onRestart: () => void;
};

function EndScreen({ onRestart }: EndScreenProps) {
  return (
    <div className="end-screen">
      <div className="end-panel">
        <div className="end-logo">BaRo Coffee</div>
        <div className="end-title">주문하신 커피가 준비되었습니다</div>
        <div className="end-subtitle">
          지금 바로 카운터에서 커피를 받아가 주세요.
        </div>

        <p className="end-message">
          오늘도 BaRo Coffee를 이용해 주셔서 감사합니다.
          {"\n"}
          다음 한 잔도 정성껏 준비하겠습니다.
        </p>

        <button className="end-button" onClick={onRestart}>
          새 주문 시작하기
        </button>
      </div>
    </div>
  );
}

/* ---------- Admin Screen ---------- */

type AdminProps = {
  onExit: () => void;
};

type PourSpeed = "slow" | "midium" | "fast";
type CircleSize = "small" | "medium" | "large";

type PourStep = {
  water: string; // ml
  speed: PourSpeed; // 붓는 속도
  circleSize: CircleSize; // 서클 크기
  circleSpeed: PourSpeed; // 서클 속도
};

function AdminScreen({ onExit }: AdminProps) {
  const [activeMenu, setActiveMenu] = useState<
    "dashboard" | "payments" | "recipeAdd" | "logs"
  >("recipeAdd");

  const [recipeName, setRecipeName] = useState("");

  const [step1, setStep1] = useState<PourStep>({
    water: "",
    speed: "midium",
    circleSize: "medium",
    circleSpeed: "midium",
  });

  const [step2, setStep2] = useState<PourStep>({
    water: "",
    speed: "midium",
    circleSize: "medium",
    circleSpeed: "midium",
  });

  const [step3, setStep3] = useState<PourStep>({
    water: "",
    speed: "midium",
    circleSize: "medium",
    circleSpeed: "midium",
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const payload = {
      recipeName,
      steps: [
        { stage: "1차", ...step1 },
        { stage: "2차", ...step2 },
        { stage: "3차", ...step3 },
      ],
    };

    console.log("새 레시피 (mock):", payload);
    alert("레시피가 임시로 저장되었습니다.\n(현재는 UI 테스트용입니다.)");
  };

  const renderMainPanel = () => {
    if (activeMenu === "recipeAdd") {
      return (
        <form className="admin-recipe-form" onSubmit={handleSubmit}>
          <h2 className="admin-main-title">레시피 추가</h2>
          <p className="admin-main-desc">
            새로운 핸드드립 레시피를 단계별로 입력합니다.
            <br />
            저장 시 현재는 콘솔·알림으로만 확인되는 UI 데모입니다.
          </p>

          {/* 레시피 기본 정보 */}
          <div className="admin-field-group">
            <label className="admin-field-label">
              레시피 이름
              <input
                type="text"
                className="admin-input"
                placeholder="레시피 이름을 작성해주세요."
                value={recipeName}
                onChange={(e) => setRecipeName(e.target.value)}
              />
            </label>
          </div>

          {/* 1차 */}
          <div className="admin-step-block">
            <div className="admin-step-header">1차 추출</div>
            <div className="admin-step-grid">
              <label className="admin-field-label">
                물양 (ml)
                <input
                  type="number"
                  className="admin-input"
                  placeholder="예: 40"
                  value={step1.water}
                  onChange={(e) =>
                    setStep1({ ...step1, water: e.target.value })
                  }
                />
              </label>

              <label className="admin-field-label">
                붓는 속도
                <select
                  className="admin-select"
                  value={step1.speed}
                  onChange={(e) =>
                    setStep1({ ...step1, speed: e.target.value as PourSpeed })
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
                  value={step1.circleSize}
                  onChange={(e) =>
                    setStep1({
                      ...step1,
                      circleSize: e.target.value as CircleSize,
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
                  value={step1.circleSpeed}
                  onChange={(e) =>
                    setStep1({
                      ...step1,
                      circleSpeed: e.target.value as PourSpeed,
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

          {/* 2차 */}
          <div className="admin-step-block">
            <div className="admin-step-header">2차 추출</div>
            <div className="admin-step-grid">
              <label className="admin-field-label">
                물양 (ml)
                <input
                  type="number"
                  className="admin-input"
                  placeholder="예: 80"
                  value={step2.water}
                  onChange={(e) =>
                    setStep2({ ...step2, water: e.target.value })
                  }
                />
              </label>

              <label className="admin-field-label">
                붓는 속도
                <select
                  className="admin-select"
                  value={step2.speed}
                  onChange={(e) =>
                    setStep2({ ...step2, speed: e.target.value as PourSpeed })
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
                  value={step2.circleSize}
                  onChange={(e) =>
                    setStep2({
                      ...step2,
                      circleSize: e.target.value as CircleSize,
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
                  value={step2.circleSpeed}
                  onChange={(e) =>
                    setStep2({
                      ...step2,
                      circleSpeed: e.target.value as PourSpeed,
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

          {/* 3차 */}
          <div className="admin-step-block">
            <div className="admin-step-header">3차 추출</div>
            <div className="admin-step-grid">
              <label className="admin-field-label">
                물양 (ml)
                <input
                  type="number"
                  className="admin-input"
                  placeholder="예: 150"
                  value={step3.water}
                  onChange={(e) =>
                    setStep3({ ...step3, water: e.target.value })
                  }
                />
              </label>

              <label className="admin-field-label">
                붓는 속도
                <select
                  className="admin-select"
                  value={step3.speed}
                  onChange={(e) =>
                    setStep3({ ...step3, speed: e.target.value as PourSpeed })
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
                  value={step3.circleSize}
                  onChange={(e) =>
                    setStep3({
                      ...step3,
                      circleSize: e.target.value as CircleSize,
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
                  value={step3.circleSpeed}
                  onChange={(e) =>
                    setStep3({
                      ...step3,
                      circleSpeed: e.target.value as PourSpeed,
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

          <div className="admin-form-actions">
            <button
              type="button"
              className="admin-secondary-btn"
              onClick={onExit}
            >
              고객 화면으로 돌아가기
            </button>
            <button type="submit" className="admin-primary-btn">
              레시피 저장 (모의)
            </button>
          </div>
        </form>
      );
    }

    if (activeMenu === "payments") {
      return (
        <div className="admin-placeholder">
          <h2 className="admin-main-title">결제 내역</h2>
          <p className="admin-main-desc">
            실제 결제 데이터 연동 전까지는
            <br />
            이 영역은 디자인만 표시되는 더미 화면입니다.
          </p>
        </div>
      );
    }

    if (activeMenu === "logs") {
      return (
        <div className="admin-placeholder">
          <h2 className="admin-main-title">시스템 로그</h2>
          <p className="admin-main-desc">
            로봇 상태, 오류 로그 등을 표시할 수 있는 영역입니다.
          </p>
        </div>
      );
    }

    // dashboard
    return (
      <div className="admin-placeholder">
        <h2 className="admin-main-title">관리자 대시보드</h2>
        <p className="admin-main-desc">
          추출 횟수, 인기 원두/레시피 등을
          <br />
          향후 이 영역에서 한 눈에 볼 수 있도록 구성할 수 있습니다.
        </p>
      </div>
    );
  };

  return (
    <div className="admin-screen" onClick={onExit}>
      <div className="admin-panel" onClick={(e) => e.stopPropagation()}>
        <header className="admin-header">
          <div>
            <div className="admin-header-title">BaRo Coffee Admin</div>
            <div className="admin-header-sub">
              핸드드립 로봇 · 레시피 &amp; 매장 설정
            </div>
          </div>
          <button className="admin-close-btn" onClick={onExit} type="button">
            고객 화면
          </button>
        </header>

        <div className="admin-body">
          <nav className="admin-menu">
            <button
              type="button"
              className={`admin-menu-item ${
                activeMenu === "dashboard" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("dashboard")}
            >
              대시보드
            </button>
            <button
              type="button"
              className={`admin-menu-item ${
                activeMenu === "payments" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("payments")}
            >
              결제 내역
            </button>
            <button
              type="button"
              className={`admin-menu-item ${
                activeMenu === "logs" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("logs")}
            >
              시스템 로그
            </button>

            <div className="admin-menu-divider" />

            <div className="admin-menu-label">레시피 관리</div>
            <button
              type="button"
              className={`admin-menu-item ${
                activeMenu === "recipeAdd" ? "admin-menu-item--active" : ""
              }`}
              onClick={() => setActiveMenu("recipeAdd")}
            >
              레시피 추가
            </button>
          </nav>

          <section className="admin-main">{renderMainPanel()}</section>
        </div>
      </div>
    </div>
  );
}

export default App;



// ----------------------------------------------------------------------------------------------
//1. 기본셋팅


// import { useState } from 'react'
// import reactLogo from './assets/react.svg'
// import viteLogo from '/vite.svg'
// import './App.css'

// function App() {
//   const [count, setCount] = useState(0)

//   return (
//     <>
//       <div>
//         <a href="https://vite.dev" target="_blank">
//           <img src={viteLogo} className="logo" alt="Vite logo" />
//         </a>
//         <a href="https://react.dev" target="_blank">
//           <img src={reactLogo} className="logo react" alt="React logo" />
//         </a>
//       </div>
//       <h1>Vite + React</h1>
//       <div className="card">
//         <button onClick={() => setCount((count) => count + 1)}>
//           Hello, count is {count}
//         </button>
//         <p>
//           Edit <code>src/App.tsx</code> and save to test HMR
//         </p>
//       </div>
//       <p className="read-the-docs">
//         Click on the Vite and React logos to learn more
//       </p>
//     </>
//   )
// }

// export default App
