# Mesa 기반 개발자-AI 상호작용 ABM 시뮬레이션

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Mesa](https://img.shields.io/badge/Mesa-2.1+-green.svg)](https://mesa.readthedocs.io/)

인공지능 도구를 사용하는 개발자들이 협업하며 프로젝트를 수행하는 과정을 **행위자 기반 모형(Agent-Based Model)**으로 시뮬레이션합니다.

## 주요 기능

- 🧑‍💻 **개발자 에이전트**: 17개 이상의 속성을 가진 개발자 모델링
- 🤖 **AI 사용 시뮬레이션**: AI 도구 사용의 효과와 리스크 모델링
- 🔗 **협업 네트워크**: 4가지 네트워크 유형 지원 (소규모 세계, 척도 없는, 랜덤, 조직 계층)
- 📊 **다차원 KPI**: 처리량, 리드타임, 결함률, AI 사용률 등
- 🔧 **플러그인 정책**: AI 사용, 태스크 선택, 리뷰 등 정책 교체 가능
- 📈 **실험 자동화**: 파라미터 스윕, 배치 실행, 결과 비교

## 빠른 시작

### 설치

```bash
# 1. 저장소 클론
git clone <repository-url>
cd ABM

# 2. 가상환경 생성 및 활성화 (권장)
conda activate base  # 또는 python -m venv venv

# 3. 의존성 설치
pip install -r requirements.txt
```

### 기본 실행

```bash
# 기본 설정으로 시뮬레이션 실행
python -m sim run --config configs/base.yaml

# 결과 확인
python -m sim report results/<run_id>
```

### 시나리오 비교

```bash
# 다양한 시나리오 실행
python -m sim run --config configs/scenario_high_ai_low_verify.yaml
python -m sim run --config configs/scenario_high_ai_high_verify.yaml
python -m sim run --config configs/scenario_dense_network.yaml

# 결과 비교
python -m sim compare results/
```

### 배치 실행 (파라미터 스윕)

```bash
# AI 속도 이득 파라미터 스윕
python -m sim batch \
    --config configs/base.yaml \
    --runs 10 \
    -p ai_effects.speed_gain=0.1,0.25,0.4

# 결과 분석
python scripts/summarize_results.py batch_results/<batch_id> --plot
```

## 프로젝트 구조

```
sim/
├── __init__.py          # 패키지 초기화
├── __main__.py          # CLI 진입점
├── cli.py               # 명령줄 인터페이스
├── config.py            # 설정 시스템
├── model.py             # ProjectModel (메인 시뮬레이션)
├── agents.py            # DeveloperAgent
├── tasks.py             # Task, Backlog, DependencyGraph
├── network.py           # 협업 네트워크
├── metrics.py           # KPI 계산
├── io.py                # 입출력 처리
└── policies/            # 정책 플러그인
    ├── task_selection.py
    ├── ai_usage.py
    ├── review.py
    ├── help.py
    └── integration.py

configs/
├── base.yaml                      # 기본 설정
├── scenario_high_ai_low_verify.yaml
├── scenario_high_ai_high_verify.yaml
├── scenario_sparse_network.yaml
├── scenario_dense_network.yaml
└── scenario_high_dependency.yaml

scripts/
├── run_batch.py         # 배치 실행 스크립트
└── summarize_results.py # 결과 요약 스크립트

tests/                   # 테스트 코드
docs/                    # 상세 문서
```

## 설정 파일 구조

```yaml
# 기본 파라미터
num_steps: 300          # 시뮬레이션 스텝 수
seed: 42                # 랜덤 시드
num_developers: 30      # 개발자 수
num_tasks: 200          # 태스크 수

# 개발자 속성 분포
developer_attributes:
  skill_general:
    type: "normal"
    params: {mean: 0.60, std: 0.12}
    clip_min: 0.0
    clip_max: 1.0
  ai_usage_rate:
    type: "beta"
    params: {a: 2, b: 2}
  # ... 17개 속성

# AI 효과
ai_effects:
  speed_gain: 0.25              # 속도 증가
  bug_risk_multiplier: 1.20     # 결함 리스크 증가

# 정책 선택
policies:
  task_selection: "pull_based"  # pull_based | manager_assign
  ai_usage: "adaptive"          # conservative | aggressive | adaptive
  review: "standard"            # standard | strict | lenient
```

## 핵심 KPI

| 지표 | 설명 |
|------|------|
| **Throughput** | 스텝당 완료된 태스크 수 |
| **Lead Time** | 태스크 생성 → 배포 평균 시간 |
| **WIP** | 진행 중 태스크 수 |
| **Rework Rate** | 리워크 발생 태스크 비율 |
| **Defect Rate** | 배포 후 발견된 결함 비율 |
| **AI Usage Rate** | AI 사용 빈도 |
| **AI Induced Risk** | AI 사용으로 인한 결함 증가율 |

## 시나리오 설명

### 1. Baseline (base.yaml)
기본 설정. 중간 수준의 AI 사용과 검증.

### 2. High-AI Low-Verify
높은 AI 사용, 낮은 검증. 속도↑ 결함↑ 예상.

### 3. High-AI High-Verify
높은 AI 사용, 높은 검증. 속도와 품질의 균형.

### 4. Sparse Network
희소한 협업 네트워크. 독립적 작업 증가.

### 5. Dense Network
밀집된 협업 네트워크. 지식 공유 활발.

### 6. High Dependency
태스크 간 높은 의존성. 블로킹/리드타임 증가.

## 확장 가이드

### 새 정책 추가

1. `sim/policies/` 디렉토리에 정책 클래스 작성:

```python
# sim/policies/ai_usage.py
class MyCustomAIPolicy(AIUsagePolicy):
    def should_use_ai(self, developer, task):
        # 커스텀 로직
        return developer.attrs.ai_usage_rate > 0.5
```

2. 팩토리 함수에 등록:

```python
def get_ai_usage_policy(policy_name, model):
    policies = {
        "conservative": ConservativeAIPolicy,
        "aggressive": AggressiveAIPolicy,
        "adaptive": AdaptiveAIPolicy,
        "my_custom": MyCustomAIPolicy,  # 추가
    }
    # ...
```

3. 설정 파일에서 사용:

```yaml
policies:
  ai_usage: "my_custom"
```

### 새 개발자 속성 추가

1. `sim/agents.py`의 `DeveloperAttributes`에 속성 추가
2. `sim/config.py`의 `DeveloperAttributesConfig`에 분포 설정 추가
3. 관련 행동 규칙에서 속성 활용

## 테스트

```bash
# 전체 테스트 실행
pytest tests/

# 특정 테스트 실행
pytest tests/test_model.py -v

# 커버리지 리포트
pytest tests/ --cov=sim --cov-report=html
```

## API 사용 예시

```python
from sim.model import ProjectModel
from sim.config import load_config
from sim.metrics import calculate_metrics, generate_report

# 설정 로드
config = load_config("configs/base.yaml")
config.num_steps = 100  # Override

# 모델 생성 및 실행
model = ProjectModel(config)
model.run()

# 결과 분석
metrics = calculate_metrics(model, "my_experiment")
print(generate_report(metrics))

# 데이터프레임 접근
df = model.get_model_vars_dataframe()
```

## 라이선스

MIT License

## 기여

이슈 및 Pull Request 환영합니다!

