# Developer-AI Interaction ABM Simulation System

## 시스템 명세서 (System Specification)

**버전**: 1.0.0  
**작성일**: 2026-01-13  
**기반 프레임워크**: Mesa (Python Agent-Based Modeling)

---

## 목차

1. [시스템 개요](#1-시스템-개요)
2. [시스템 구조](#2-시스템-구조)
3. [핵심 컴포넌트](#3-핵심-컴포넌트)
4. [설치 및 실행](#4-설치-및-실행)
5. [사용 방법](#5-사용-방법)
6. [설정 파라미터](#6-설정-파라미터)
7. [규칙 시스템](#7-규칙-시스템)
8. [KPI 및 메트릭](#8-kpi-및-메트릭)
9. [시나리오](#9-시나리오)
10. [확장 가이드](#10-확장-가이드)

---

## 1. 시스템 개요

### 1.1 목적

본 시스템은 **AI 도구를 사용하는 소프트웨어 개발 팀**의 동적 상호작용을 시뮬레이션하는 Agent-Based Model(ABM)입니다.

### 1.2 주요 기능

- 개발자 에이전트의 행동 시뮬레이션 (태스크 수행, AI 사용, 협업)
- 다양한 AI 사용 정책의 효과 비교
- 생산성, 품질, 협업 지표의 정량적 측정
- 실시간 이소메트릭 2.5D 시각화
- GUI 기반 설정 및 제어

### 1.3 기술 스택

| 구분 | 기술 |
|------|------|
| 언어 | Python 3.9+ |
| ABM 프레임워크 | Mesa |
| 시각화 | PyGame |
| 설정 관리 | Pydantic, YAML |
| 네트워크 | NetworkX |
| 데이터 저장 | CSV, Parquet |

---

## 2. 시스템 구조

### 2.1 디렉토리 구조

```
ABM/
├── sim/                          # Mesa 기반 시뮬레이션 코어
│   ├── __init__.py
│   ├── model.py                  # ProjectModel (메인 모델)
│   ├── agents.py                 # DeveloperAgent (개발자 에이전트)
│   ├── tasks.py                  # Task, Backlog, DependencyGraph
│   ├── network.py                # CollaborationNetwork
│   ├── config.py                 # SimulationConfig (설정 관리)
│   ├── metrics.py                # KPI 계산 및 리포트
│   ├── io.py                     # 입출력 유틸리티
│   ├── cli.py                    # 명령줄 인터페이스
│   └── policies/                 # 정책 플러그인
│       ├── __init__.py
│       ├── base.py               # 정책 베이스 클래스
│       ├── task_selection.py     # 태스크 선택 정책
│       ├── ai_usage.py           # AI 사용 정책
│       ├── review.py             # 코드 리뷰 정책
│       ├── help.py               # 도움 요청 정책
│       └── integration.py        # 통합 정책
│
├── configs/                      # YAML 설정 파일
│   ├── base.yaml                 # 기본 설정
│   ├── scenario_high_ai_low_verify.yaml
│   ├── scenario_high_ai_high_verify.yaml
│   ├── scenario_sparse_network.yaml
│   ├── scenario_dense_network.yaml
│   └── scenario_high_dependency.yaml
│
├── mesa_visualizer.py            # PyGame 시각화 (Mesa 연동)
├── app.py                        # Streamlit 대시보드
│
├── tests/                        # 테스트
│   ├── test_config.py
│   ├── test_metrics.py
│   ├── test_model.py
│   └── ...
│
├── docs/                         # 문서
│   ├── model_overview.md
│   ├── developer_guide.md
│   └── experiment_guide.md
│
└── requirements.txt              # 의존성
```

### 2.2 아키텍처 다이어그램

```
┌─────────────────────────────────────────────────────────────────┐
│                        User Interface                           │
├──────────────────────┬──────────────────────────────────────────┤
│   PyGame Visualizer  │           CLI / Streamlit                │
│  (mesa_visualizer.py)│         (sim/cli.py, app.py)             │
└──────────┬───────────┴──────────────────┬───────────────────────┘
           │                              │
           ▼                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Mesa Simulation Core                        │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ ProjectModel│  │DeveloperAgent│  │    StagedActivation    │  │
│  │ (mesa.Model)│◄─┤(mesa.Agent) │◄─┤   (mesa.time)          │  │
│  └──────┬──────┘  └──────┬──────┘  └─────────────────────────┘  │
│         │                │                                       │
│         ▼                ▼                                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   Backlog   │  │   Network   │  │       Policies          │  │
│  │  (Tasks)    │  │ (NetworkX)  │  │ (Task/AI/Review/Help)   │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Data & Configuration                         │
├─────────────────────────────────────────────────────────────────┤
│  SimulationConfig (Pydantic)  │  YAML Files  │  CSV/Parquet     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. 핵심 컴포넌트

### 3.1 ProjectModel (`sim/model.py`)

메인 시뮬레이션 모델로, Mesa의 `Model` 클래스를 상속합니다.

```python
class ProjectModel(Model):
    def __init__(self, config: SimulationConfig):
        # 개발자 에이전트 생성
        # 태스크 백로그 초기화
        # 협업 네트워크 구축
        # 정책 로드
        
    def step(self):
        # StagedActivation으로 에이전트 실행
        # 1. 태스크 선택
        # 2. 작업 수행
        # 3. 상호작용
        # 4. 리뷰 처리
        # 5. 학습/피로 업데이트
```

**주요 속성:**
| 속성 | 타입 | 설명 |
|------|------|------|
| `developers` | `List[DeveloperAgent]` | 개발자 에이전트 목록 |
| `backlog` | `Backlog` | 태스크 관리 |
| `network` | `CollaborationNetwork` | 협업 네트워크 |
| `schedule` | `StagedActivation` | 스케줄러 |
| `current_step` | `int` | 현재 스텝 |

### 3.2 DeveloperAgent (`sim/agents.py`)

개발자를 나타내는 에이전트 클래스입니다.

**속성 (17개):**

| 카테고리 | 속성 | 범위 | 설명 |
|----------|------|------|------|
| **기본** | `skill_general` | 0-1 | 일반 기술 수준 |
| | `skill_domain` | Dict | 도메인별 기술 |
| | `experience_years` | 0-20 | 경력 연수 |
| **AI** | `ai_proficiency` | 0-1 | AI 도구 숙련도 |
| | `ai_trust` | 0-1 | AI 신뢰도 |
| | `ai_dependency` | 0-1 | AI 의존도 |
| **협업** | `communication` | 0-1 | 의사소통 능력 |
| | `helpfulness` | 0-1 | 도움 성향 |
| | `review_strictness` | 0-1 | 리뷰 엄격도 |
| **작업** | `focus_duration` | 1-8 | 집중 지속 시간 |
| | `multitask_ability` | 0-1 | 멀티태스킹 능력 |
| | `quality_preference` | 0-1 | 품질 선호도 |
| **상태** | `fatigue` | 0-1 | 피로도 |
| | `current_focus` | 0-1 | 현재 집중도 |

**상태 (DeveloperState):**
- `IDLE` - 유휴
- `WORKING` - 작업 중
- `WAITING_REVIEW` - 리뷰 대기
- `REVIEWING` - 리뷰 수행
- `HELPING` - 도움 제공
- `BLOCKED` - 블로킹
- `RESOLVING_CONFLICT` - 충돌 해결

### 3.3 Task (`sim/tasks.py`)

태스크를 나타내는 클래스입니다.

**태스크 상태:**
```
TODO → IN_PROGRESS → IN_REVIEW → DONE → MERGED → DEPLOYED
                         ↓
                      REWORK
```

**속성:**
| 속성 | 타입 | 설명 |
|------|------|------|
| `complexity` | `float` | 복잡도 (0-1) |
| `uncertainty` | `float` | 불확실성 (0-1) |
| `module` | `int` | 모듈 ID |
| `required_skill` | `float` | 요구 기술 |
| `dependencies` | `List[int]` | 의존 태스크 |
| `ai_used` | `bool` | AI 사용 여부 |
| `has_bug` | `bool` | 버그 포함 여부 |

### 3.4 CollaborationNetwork (`sim/network.py`)

개발자 간 협업 관계를 나타내는 네트워크입니다.

**네트워크 타입:**
- `erdos_renyi` - 랜덤 네트워크
- `watts_strogatz` - 소규모 세계 네트워크
- `barabasi_albert` - 척도 없는 네트워크
- `org_hierarchy` - 조직 계층 네트워크

**엣지 속성:**
- `trust` - 신뢰도
- `latency` - 응답 지연
- `frequency` - 소통 빈도

### 3.5 Policies (`sim/policies/`)

플러그인 방식의 정책 시스템입니다.

| 정책 | 옵션 | 설명 |
|------|------|------|
| **TaskSelection** | priority, random, skill_match, shortest_first | 태스크 선택 방식 |
| **AIUsage** | conservative, adaptive, aggressive | AI 사용 빈도 |
| **Review** | standard, strict, lenient | 리뷰 엄격도 |
| **Help** | always, selective, minimal | 도움 요청 빈도 |
| **Integration** | continuous, batched | 통합 방식 |

---

## 4. 설치 및 실행

### 4.1 요구사항

```
Python >= 3.9
mesa >= 2.0
pygame >= 2.0
pydantic >= 2.0
networkx >= 3.0
numpy >= 1.20
pandas >= 1.3
pyyaml >= 6.0
click >= 8.0
rich >= 10.0
```

### 4.2 설치

```bash
# 저장소 이동
cd C:\Users\shwns\Desktop\ABM

# Anaconda 환경 활성화
conda activate base

# 의존성 설치
python -m pip install -r requirements.txt
```

### 4.3 실행 방법

#### 방법 1: PyGame 시각화 (권장)

```bash
python mesa_visualizer.py
```

#### 방법 2: CLI

```bash
# 단일 실행
python -m sim.cli run

# 설정 파일 사용
python -m sim.cli run --config configs/scenario_high_ai_low_verify.yaml

# 배치 실행
python -m sim.cli batch --scenarios configs/ --runs 10
```

#### 방법 3: Streamlit 대시보드

```bash
streamlit run app.py
```

---

## 5. 사용 방법

### 5.1 PyGame 시각화 조작법

| 키/마우스 | 동작 |
|-----------|------|
| `SPACE` | 시뮬레이션 시작/일시정지 |
| `UP` / `DOWN` | 속도 증가/감소 |
| `R` | 시뮬레이션 리셋 |
| `S` | 설정 패널 열기 |
| `+` / `-` | 줌 인/아웃 |
| `마우스 휠` | 줌 |
| `중간 버튼 드래그` | 화면 이동 |
| `ESC` | 패널 닫기 / 종료 |

### 5.2 설정 패널

Settings 버튼 또는 `S` 키로 열 수 있습니다.

**설정 가능 항목:**
- Number of Developers (1-50)
- Number of Tasks (10-500)
- Random Seed
- AI Speed Gain
- AI Bug Risk

### 5.3 시각화 해석

**개발자 색상 (상태):**
| 색상 | 상태 |
|------|------|
| 🔵 파랑 | IDLE (유휴) |
| 🟢 초록 | WORKING (작업 중) |
| 🟡 노랑 | REVIEWING (리뷰 중) |
| 💜 보라 | WAITING_REVIEW (리뷰 대기) |
| 💗 핑크 | HELPING (도움 제공) |
| 🔴 빨강 | BLOCKED (블로킹) |

**모니터 색상:**
| 색상 | 의미 |
|------|------|
| 회색 | 비활성 |
| 초록 | 작업 중 |
| 보라 | AI 사용 중 |
| 노랑 | 리뷰 중 |

**애니메이션:**
- 타이핑 모션: 작업 중
- 회전 점: 작업 중 상태 표시
- 돋보기: 리뷰 중
- 하트: 도움 제공 중
- 물음표: 대기/생각 중
- 보라색 링: AI 사용 중

---

## 6. 설정 파라미터

### 6.1 SimulationConfig

```yaml
# configs/base.yaml
num_developers: 20      # 개발자 수
num_tasks: 100          # 태스크 수
num_steps: 300          # 시뮬레이션 스텝
seed: 42                # 랜덤 시드

# 개발자 속성 분포
developer:
  skill_general:
    type: normal
    mean: 0.6
    std: 0.15
  ai_proficiency:
    type: uniform
    min: 0.3
    max: 0.9

# 태스크 속성 분포
task:
  complexity:
    type: beta
    alpha: 2
    beta: 5
  uncertainty:
    type: uniform
    min: 0.1
    max: 0.5

# AI 효과
ai_effects:
  speed_gain: 0.25           # 속도 향상 (25%)
  bug_risk_multiplier: 1.2   # 버그 리스크 증가
  learning_boost: 0.1        # 학습 부스트

# 네트워크
network:
  type: watts_strogatz
  k: 4
  p: 0.3

# 정책
policies:
  task_selection: priority
  ai_usage: adaptive
  review: standard
  help: selective
  integration: continuous
```

### 6.2 주요 파라미터 설명

| 파라미터 | 기본값 | 범위 | 영향 |
|----------|--------|------|------|
| `num_developers` | 20 | 5-100 | 시뮬레이션 규모 |
| `num_tasks` | 100 | 20-500 | 작업량 |
| `ai_effects.speed_gain` | 0.25 | 0-0.5 | AI 생산성 향상 |
| `ai_effects.bug_risk_multiplier` | 1.2 | 1.0-2.0 | AI 버그 리스크 |
| `network.type` | watts_strogatz | - | 협업 패턴 |
| `network.p` | 0.3 | 0-1 | 네트워크 밀도 |

---

## 7. 규칙 시스템

### 7.1 행동 규칙

| 규칙 | 조건 | 결과 |
|------|------|------|
| **태스크 선택** | IDLE 상태 | 정책에 따라 태스크 할당 |
| **작업 진행** | 태스크 할당됨 | 스킬/AI에 따라 진행 |
| **AI 사용** | 작업 중 + 조건 충족 | 속도↑, 버그 리스크↑ |
| **도움 요청** | 스킬 < 요구사항 | 네트워크 내 도움 요청 |
| **리뷰 요청** | 작업 완료 | 리뷰어에게 요청 |
| **품질 이벤트** | 리뷰 수행 | 버그 탐지/승인/반려 |
| **피로 증가** | 매 스텝 | 집중도 감소 |
| **학습** | 태스크 완료 | 스킬 향상 |

### 7.2 AI 사용 규칙

```
AI 사용 확률 = base_prob × ai_proficiency × (1 - fatigue) × policy_modifier

AI 효과:
  - 속도 = base_speed × (1 + speed_gain × ai_proficiency)
  - 버그 확률 = base_bug_prob × bug_risk_multiplier × (1 - verification_level)
```

### 7.3 협업 규칙

```
도움 성공 확률 = helper_skill × network_trust × communication
도움 효과 = base_progress × help_boost × (helper_skill - requester_skill)
```

---

## 8. KPI 및 메트릭

### 8.1 생산성 지표

| 지표 | 공식 | 설명 |
|------|------|------|
| **Throughput** | deployed_tasks / steps | 스텝당 배포 태스크 |
| **Lead Time** | avg(deploy_time - create_time) | 평균 리드 타임 |
| **WIP** | count(in_progress_tasks) | 진행 중 태스크 수 |
| **Cycle Time** | avg(done_time - start_time) | 평균 작업 시간 |

### 8.2 품질 지표

| 지표 | 공식 | 설명 |
|------|------|------|
| **Defect Rate** | bugs_deployed / deployed | 배포된 버그 비율 |
| **Rework Rate** | rework_count / done_count | 재작업 비율 |
| **Detection Rate** | bugs_detected / bugs_introduced | 버그 탐지율 |

### 8.3 협업 지표

| 지표 | 공식 | 설명 |
|------|------|------|
| **Help Events** | total_help_requests | 도움 요청 수 |
| **Review Events** | total_reviews | 리뷰 수 |
| **Collaboration Load** | (help + review) / developers | 개발자당 협업 부하 |

### 8.4 AI 지표

| 지표 | 공식 | 설명 |
|------|------|------|
| **AI Usage Intensity** | ai_usage / work_time | AI 사용 강도 |
| **AI-Induced Risk** | ai_bugs / ai_tasks | AI 태스크 버그율 |
| **Verification Cost** | review_time_ai / review_time_total | AI 검증 비용 |

---

## 9. 시나리오

### 9.1 기본 시나리오

| 시나리오 | 설명 | 주요 설정 |
|----------|------|----------|
| **Baseline** | 기본 설정 | 모든 기본값 |
| **High-AI Low-Verify** | AI 많이, 검증 적게 | `ai_usage: aggressive`, `review: lenient` |
| **High-AI High-Verify** | AI 많이, 검증 많이 | `ai_usage: aggressive`, `review: strict` |
| **Sparse Network** | 희소 네트워크 | `network.p: 0.1` |
| **Dense Network** | 밀집 네트워크 | `network.p: 0.6` |
| **High Dependency** | 높은 의존성 | `task.dependency_prob: 0.5` |

### 9.2 시나리오 실행

```bash
# 특정 시나리오
python -m sim.cli run --config configs/scenario_high_ai_low_verify.yaml

# 모든 시나리오 배치 실행
python -m sim.cli batch --scenarios configs/ --runs 10 --output results/
```

---

## 10. 확장 가이드

### 10.1 새 정책 추가

```python
# sim/policies/ai_usage.py

from .base import AIUsagePolicy

class CustomAIPolicy(AIUsagePolicy):
    """커스텀 AI 정책"""
    
    name = "custom"
    
    def should_use_ai(self, agent, task) -> bool:
        # 커스텀 로직
        if task.complexity > 0.7 and agent.ai_proficiency > 0.5:
            return True
        return False
    
    def get_ai_effect(self, agent, task) -> dict:
        return {
            'speed_gain': 0.3,
            'bug_risk': 1.1,
        }
```

### 10.2 새 에이전트 속성 추가

```python
# sim/agents.py

@dataclass
class DeveloperAttributes:
    # 기존 속성...
    
    # 새 속성 추가
    new_attribute: float = 0.5
```

### 10.3 새 메트릭 추가

```python
# sim/metrics.py

def calculate_custom_metric(model: ProjectModel) -> float:
    """커스텀 메트릭 계산"""
    # 계산 로직
    return value
```

### 10.4 시각화 커스터마이징

```python
# mesa_visualizer.py

def draw_custom_effect(self, x, y, agent):
    """커스텀 시각 효과"""
    # PyGame 드로잉 코드
    pass
```

---

## 부록

### A. 참고 문헌

- Mesa Documentation: https://mesa.readthedocs.io/
- Agent-Based Modeling: Railsback & Grimm (2019)
- PyGame Documentation: https://www.pygame.org/docs/

### B. 문제 해결

| 문제 | 해결책 |
|------|--------|
| UnicodeEncodeError | `PYTHONIOENCODING=utf-8` 환경변수 설정 |
| 재현성 문제 | `shuffle=False` 확인, seed 고정 |
| 성능 저하 | 개발자 수 감소, 스텝 수 조정 |

### C. 라이선스

MIT License

---

**문의**: 이 시스템에 대한 질문이나 개선 제안은 프로젝트 관리자에게 연락하세요.

