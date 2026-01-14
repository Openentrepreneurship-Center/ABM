# 개발자 가이드 (Developer Guide)

이 문서는 시뮬레이션 코드를 확장하거나 수정하려는 개발자를 위한 가이드입니다.

## 1. 개발 환경 설정

### 1.1 의존성 설치

```bash
# 개발용 의존성 포함 설치
pip install -r requirements.txt
pip install pytest pytest-cov black isort mypy
```

### 1.2 테스트 실행

```bash
# 전체 테스트
pytest tests/ -v

# 커버리지 포함
pytest tests/ --cov=sim --cov-report=html
```

## 2. 새 정책 추가하기

### 2.1 AI 사용 정책 추가 예시

```python
# sim/policies/ai_usage.py

class TaskComplexityAIPolicy(AIUsagePolicy):
    """
    태스크 복잡도 기반 AI 사용 정책
    - 복잡도가 높은 태스크에서만 AI 사용
    """
    
    def __init__(self, model: "ProjectModel", complexity_threshold: float = 6.0):
        super().__init__(model)
        self.threshold = complexity_threshold
    
    def should_use_ai(self, developer: "DeveloperAgent", 
                      task: "Task") -> bool:
        # 복잡도가 임계값 이상인 경우에만 AI 사용
        if task.complexity < self.threshold:
            return False
        
        # 개발자 성향도 고려
        base_prob = developer.attrs.ai_usage_rate
        proficiency_bonus = developer.attrs.ai_proficiency * 0.3
        
        final_prob = base_prob + proficiency_bonus
        
        return self.model.rng.random() < final_prob
```

### 2.2 팩토리 함수에 등록

```python
# sim/policies/ai_usage.py

def get_ai_usage_policy(policy_name: str, 
                        model: "ProjectModel") -> AIUsagePolicy:
    policies = {
        "conservative": ConservativeAIPolicy,
        "aggressive": AggressiveAIPolicy,
        "adaptive": AdaptiveAIPolicy,
        "complexity_based": TaskComplexityAIPolicy,  # 추가
    }
    
    policy_class = policies.get(policy_name)
    if policy_class is None:
        raise ValueError(f"Unknown AI usage policy: {policy_name}")
    
    return policy_class(model)
```

### 2.3 설정 파일에서 사용

```yaml
policies:
  ai_usage: "complexity_based"
```

## 3. 새 개발자 속성 추가하기

### 3.1 속성 정의

```python
# sim/agents.py

@dataclass
class DeveloperAttributes:
    # 기존 속성들...
    
    # 새 속성 추가
    documentation_skill: float = 0.5  # 문서화 능력
```

### 3.2 설정에 분포 추가

```python
# sim/config.py

class DeveloperAttributesConfig(BaseModel):
    # 기존 분포들...
    
    # 새 속성 분포
    documentation_skill: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal",
            params={"mean": 0.50, "std": 0.15},
            clip_min=0, clip_max=1
        )
    )
```

### 3.3 모델에서 샘플링

```python
# sim/model.py - _create_developers 메서드

attrs = DeveloperAttributes(
    # 기존 속성들...
    documentation_skill=dev_config.documentation_skill.sample(self.rng),
)
```

### 3.4 행동 규칙에서 활용

```python
# 예: 리뷰 정책에서 문서화 능력 활용
class DocumentationAwareReviewPolicy(ReviewPolicy):
    def perform_review(self, reviewer, task):
        # 문서화 능력이 높으면 더 빠른 리뷰
        speed_bonus = reviewer.attrs.documentation_skill * 0.2
        # ...
```

## 4. 새 네트워크 유형 추가하기

### 4.1 네트워크 생성 메서드 추가

```python
# sim/network.py

class CollaborationNetwork:
    def _create_network(self) -> nx.Graph:
        network_type = self.config.type
        n = self.num_developers
        
        if network_type == "erdos_renyi":
            return self._create_erdos_renyi(n)
        # ...
        elif network_type == "my_custom":
            return self._create_my_custom(n)
        else:
            raise ValueError(f"Unknown network type: {network_type}")
    
    def _create_my_custom(self, n: int) -> nx.Graph:
        """커스텀 네트워크 생성"""
        G = nx.Graph()
        G.add_nodes_from(range(n))
        
        # 커스텀 연결 로직
        for i in range(n):
            for j in range(i + 1, n):
                if self.rng.random() < 0.3:
                    G.add_edge(i, j)
        
        return G
```

### 4.2 설정 옵션 추가

```python
# sim/config.py

class NetworkConfig(BaseModel):
    type: Literal[
        "erdos_renyi", 
        "watts_strogatz", 
        "barabasi_albert", 
        "org_hierarchy",
        "my_custom"  # 추가
    ] = "watts_strogatz"
    
    # 커스텀 네트워크 파라미터
    my_custom_param: float = 0.3
```

## 5. 새 KPI 추가하기

### 5.1 metrics.py에 추가

```python
# sim/metrics.py

@dataclass
class SimulationMetrics:
    # 기존 필드들...
    
    # 새 KPI
    documentation_quality: float = 0.0
    pair_programming_rate: float = 0.0
```

### 5.2 계산 로직 추가

```python
# sim/metrics.py - calculate_metrics 함수

def calculate_metrics(model: "ProjectModel", run_id: str = "default") -> SimulationMetrics:
    # 기존 계산...
    
    # 새 KPI 계산
    pair_events = sum(
        1 for dev in model.developers 
        if dev.pair_partner_id is not None
    )
    metrics.pair_programming_rate = pair_events / model.current_step
    
    return metrics
```

### 5.3 DataCollector에 추가

```python
# sim/model.py - _init_data_collector

self.datacollector = DataCollector(
    model_reporters={
        # 기존 리포터들...
        
        # 새 리포터
        "pair_programming_active": lambda m: sum(
            1 for d in m.developers if d.pair_partner_id is not None
        ),
    },
)
```

## 6. 테스트 작성 가이드

### 6.1 단위 테스트 예시

```python
# tests/test_my_feature.py

import pytest
from sim.model import ProjectModel
from sim.config import get_default_config

class TestMyFeature:
    def test_new_policy_works(self):
        """새 정책이 올바르게 동작하는지 테스트"""
        config = get_default_config()
        config.policies.ai_usage = "complexity_based"
        config.num_steps = 20
        
        model = ProjectModel(config)
        model.run()
        
        # 어설션
        assert model.current_step == 20
    
    def test_new_attribute_effect(self):
        """새 속성이 행동에 영향을 주는지 테스트"""
        # 테스트 로직
        pass
```

### 6.2 통합 테스트 예시

```python
def test_full_simulation_with_new_features():
    """새 기능들이 통합된 전체 시뮬레이션 테스트"""
    config = get_default_config()
    config.num_developers = 10
    config.num_tasks = 30
    config.num_steps = 50
    
    model = ProjectModel(config)
    model.run()
    
    stats = model.get_summary_stats()
    
    assert stats["tasks"]["deployed"] > 0
    assert stats["kpis"]["throughput"] > 0
```

## 7. 코드 스타일 가이드

### 7.1 포맷팅

```bash
# Black으로 포맷팅
black sim/ tests/

# isort로 import 정렬
isort sim/ tests/
```

### 7.2 타입 힌트

```python
# 타입 힌트 사용 권장
def calculate_velocity(
    developer: "DeveloperAgent",
    task: "Task",
    using_ai: bool = False
) -> float:
    """작업 속도 계산"""
    ...
```

### 7.3 문서화

```python
class MyPolicy(BasePolicy):
    """
    정책 설명
    
    Args:
        model: ProjectModel 인스턴스
        param1: 파라미터 1 설명
    
    Example:
        >>> policy = MyPolicy(model, param1=0.5)
        >>> result = policy.execute(agent, task)
    """
```

## 8. 디버깅 팁

### 8.1 로깅 활성화

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 8.2 시뮬레이션 중간 상태 확인

```python
model = ProjectModel(config)

for step in range(10):
    model.step()
    
    # 상태 확인
    print(f"Step {step}:")
    print(f"  WIP: {model.backlog.get_wip_count()}")
    print(f"  Deployed: {len(model.backlog.deployed_task_ids)}")
    
    for dev in model.developers[:3]:
        print(f"  Dev {dev.developer_id}: {dev.state.value}")
```

### 8.3 특정 에이전트 추적

```python
target_dev = model.get_developer(0)
print(target_dev.get_stats())
```

## 9. 성능 최적화

### 9.1 프로파일링

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

model = ProjectModel(config)
model.run()

profiler.disable()
stats = pstats.Stats(profiler).sort_stats('cumtime')
stats.print_stats(20)
```

### 9.2 최적화 팁

1. **불필요한 루프 피하기**: O(N²) 연산 주의
2. **캐싱 활용**: 자주 조회하는 값은 캐싱
3. **NumPy 활용**: 벡터 연산으로 대체 가능한 부분

```python
# 비효율적
for dev in developers:
    for other in developers:
        distance = calculate_distance(dev, other)

# 효율적
import numpy as np
positions = np.array([dev.position for dev in developers])
distances = np.linalg.norm(positions[:, None] - positions, axis=2)
```

## 10. 기여 가이드

1. **이슈 생성**: 버그 리포트 또는 기능 제안
2. **브랜치 생성**: `feature/my-feature` 또는 `fix/bug-description`
3. **코드 작성**: 스타일 가이드 준수
4. **테스트 추가**: 새 기능에 대한 테스트
5. **PR 생성**: 상세한 설명 포함

