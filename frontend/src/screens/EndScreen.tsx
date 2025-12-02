// src/screens/EndScreen.tsx
import React from "react";

type Props = {
  onRestart: () => void;
};

const EndScreen: React.FC<Props> = ({ onRestart }) => {
  return (
    <div className="end-screen">
      <div className="end-panel">
        <div className="end-logo">BaRo Coffee</div>
        <div className="end-title">주문하신 커피가 준비되었습니다.</div>
        <p className="end-text">
          감사합니다.
          <br />
          잠시 후 바리스타가 커피를 전달해 드립니다.
        </p>
        <button className="end-button" onClick={onRestart}>
          처음 화면으로 돌아가기
        </button>
      </div>
    </div>
  );
};

export default EndScreen;
