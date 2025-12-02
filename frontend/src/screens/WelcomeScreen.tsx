// src/screens/WelcomeScreen.tsx
import React from "react";

type WelcomeProps = {
  onEnter: () => void;
};

const WelcomeScreen: React.FC<WelcomeProps> = ({ onEnter }) => {
  return (
    <div className="welcome-screen" onClick={onEnter}>
      <div className="welcome-panel">
        <div className="welcome-logo-main">BaRo Coffee</div>
        <div className="welcome-logo-sub">HAND DRIP EXPERIENCE</div>
        <div className="welcome-divider" />
        <p className="welcome-copy">
          사람의 레시피와 로봇의 정밀함이 만나는 곳, BaRo Coffee.
          {"\n"}
          커피 한 잔으로 오늘 하루를 특별하게 시작해보세요.
        </p>
        <div className="welcome-hint">화면을 터치하면 시작합니다</div>
      </div>
    </div>
  );
};

export default WelcomeScreen;
