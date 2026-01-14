# Quick Start Guide

## 빠른 시작 가이드

---

## 1. 설치 (1분)

```bash
# 1. 폴더 이동
cd C:\Users\shwns\Desktop\ABM

# 2. Anaconda 활성화
conda activate base

# 3. 패키지 설치 (최초 1회)
python -m pip install -r requirements.txt
```

---

## 2. 실행 방법

### 방법 A: PyGame 시각화 (권장) ⭐

```bash
python mesa_visualizer.py
```

### 방법 B: CLI (명령줄)

```bash
# 기본 실행
python -m sim.cli run

# 설정 파일 사용
python -m sim.cli run --config configs/scenario_high_ai_low_verify.yaml

# 결과 저장
python -m sim.cli run --output results/
```

### 방법 C: Streamlit 대시보드

```bash
streamlit run app.py
# 브라우저에서 http://localhost:8501 접속
```

---

## 3. PyGame 조작법

### 키보드

| 키 | 동작 |
|---|------|
| `SPACE` | ▶️ 시작 / ⏸️ 일시정지 |
| `↑` `↓` | 속도 증가/감소 |
| `R` | 🔄 리셋 |
| `S` | ⚙️ 설정 |
| `+` `-` | 🔍 줌 인/아웃 |
| `ESC` | ❌ 닫기/종료 |

### 마우스

| 동작 | 기능 |
|------|------|
| 휠 스크롤 | 줌 |
| 중간 버튼 드래그 | 화면 이동 |
| 좌클릭 | 버튼/에이전트 선택 |

---

## 4. 화면 해석

### 에이전트 상태 (색상)

| 색상 | 상태 | 설명 |
|------|------|------|
| 🔵 파랑 | Idle | 대기 중 |
| 🟢 초록 | Working | 작업 중 |
| 🟡 노랑 | Reviewing | 리뷰 중 |
| 💜 보라 | Waiting | 리뷰 대기 |
| 💗 핑크 | Helping | 도움 제공 |
| 🔴 빨강 | Blocked | 막힘 |

### 대시보드 지표

| 지표 | 의미 |
|------|------|
| Step | 현재 시뮬레이션 스텝 |
| Developers | 개발자 수 |
| Deployed | 배포된 태스크 수 |
| Throughput | 생산성 (높을수록 좋음) |
| Rework Rate | 재작업률 (낮을수록 좋음) |
| AI Usage | AI 사용 횟수 |

---

## 5. 설정 변경

### 설정 열기
1. `S` 키 또는 Settings 버튼 클릭

### 변경 가능 항목
- **Number of Developers**: 개발자 수 (1-50)
- **Number of Tasks**: 태스크 수 (10-500)
- **Random Seed**: 재현성을 위한 시드

### 적용
- **Apply & Restart** 클릭 → 새 설정으로 재시작

---

## 6. 시나리오 실행

### 준비된 시나리오

| 파일명 | 특징 |
|--------|------|
| `scenario_high_ai_low_verify.yaml` | AI 많이, 검증 적게 |
| `scenario_high_ai_high_verify.yaml` | AI 많이, 검증 많이 |
| `scenario_sparse_network.yaml` | 협업 적음 |
| `scenario_dense_network.yaml` | 협업 많음 |
| `scenario_high_dependency.yaml` | 태스크 의존성 높음 |

### 실행 예시

```bash
python -m sim.cli run --config configs/scenario_high_ai_low_verify.yaml
```

---

## 7. 결과 확인

### 실행 후 출력 폴더

```
output/
└── run_20260113_123456/
    ├── config.yaml      # 사용된 설정
    ├── metrics.json     # 결과 지표
    ├── model_data.csv   # 스텝별 데이터
    └── agent_data.csv   # 에이전트별 데이터
```

### 주요 메트릭

| 메트릭 | 좋은 값 | 나쁜 값 |
|--------|---------|---------|
| Throughput | > 0.3 | < 0.1 |
| Rework Rate | < 10% | > 30% |
| Defect Rate | < 5% | > 20% |

---

## 8. 다음 단계

### 심화 학습
- `SYSTEM_SPECIFICATION.md` - 상세 명세서
- `docs/model_overview.md` - 모델 구조
- `docs/developer_guide.md` - 확장 방법

### 실험 아이디어
1. AI 사용률 vs 품질 트레이드오프
2. 팀 크기 vs 생산성
3. 네트워크 구조 vs 협업 효율

---

## 문제 해결

### 오류: ModuleNotFoundError

```bash
python -m pip install -r requirements.txt
```

### 오류: UnicodeEncodeError

```bash
set PYTHONIOENCODING=utf-8
python mesa_visualizer.py
```

### 화면이 안 보임

PyGame 창이 다른 창 뒤에 숨어있을 수 있습니다. 작업 표시줄 확인!

---

**🎮 즐거운 시뮬레이션 되세요!**

