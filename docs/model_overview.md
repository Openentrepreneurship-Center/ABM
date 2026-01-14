# 모델 개요 (Model Overview)

## 1. 모델 목적

본 모델은 **AI 도구를 사용하는 소프트웨어 개발팀**의 프로젝트 수행 과정을 시뮬레이션합니다. 개발자들의 협업, AI 도구 활용, 품질 관리 등의 상호작용이 프로젝트 성과에 미치는 영향을 분석할 수 있습니다.

## 2. 에이전트: DeveloperAgent

### 2.1 개발자 속성 (State Variables)

#### (A) 역량/도메인
| 속성 | 범위 | 설명 |
|------|------|------|
| skill_general | 0~1 | 일반 개발 역량 (작업 속도/문제 해결) |
| skill_domain | 0~1 | 도메인 지식 (불확실성 대응/결함 감소) |
| skill_testing | 0~1 | 테스트/품질 역량 (결함 탐지/검증) |
| experience_years | 0~10 | 경력 (여러 파라미터에 보조적 반영) |

#### (B) 커뮤니케이션/협업
| 속성 | 범위 | 설명 |
|------|------|------|
| comm_efficiency | 0~1 | 커뮤니케이션 효율 |
| help_seeking | 0~1 | 질문하는 성향 |
| help_giving | 0~1 | 도움 제공 성향 |
| review_strictness | 0~1 | 리뷰 엄격도 |
| pairing_tendency | 0~1 | 페어 프로그래밍 선호 |

#### (C) AI 사용 관련
| 속성 | 범위 | 설명 |
|------|------|------|
| ai_usage_rate | 0~1 | AI 사용 빈도/의존도 |
| ai_proficiency | 0~1 | AI 활용 숙련도 |
| verification_rigor | 0~1 | AI 산출물 검증 강도 |
| prompt_quality | 0~1 | 프롬프트 품질 |
| ai_risk_tolerance | 0~1 | 위험 감수 성향 |

#### (D) 작업 방식/인지
| 속성 | 범위 | 설명 |
|------|------|------|
| context_switch_cost | 0~1 | 컨텍스트 스위칭 비용 |
| fatigue | 0~1 | 피로도 (동적으로 변화) |
| learning_rate | 0~1 | 학습률 |

### 2.2 개발자 상태
- **IDLE**: 유휴 상태
- **WORKING**: 작업 중
- **BLOCKED**: 블로킹됨
- **REVIEWING**: 리뷰 수행 중
- **HELPING**: 도움 제공 중
- **WAITING_REVIEW**: 리뷰 대기 중
- **RESOLVING_CONFLICT**: 충돌 해결 중

## 3. 태스크 시스템

### 3.1 태스크 속성
| 속성 | 범위 | 설명 |
|------|------|------|
| complexity | 1~10 | 난이도 |
| uncertainty | 0~1 | 요구사항 모호성 |
| module | categorical | 모듈/컴포넌트 |
| bug_base_prob | 0~1 | 기본 결함 발생 확률 |
| rework_multiplier | 1~5 | 리워크 비용 배수 |
| review_required | bool | 코드리뷰 필요 여부 |
| test_required | bool | 테스트 필요 여부 |

### 3.2 태스크 상태
```
TODO → IN_PROGRESS → DONE → IN_REVIEW → MERGED → DEPLOYED
                       ↓         ↓
                    REWORK ←────┘
```

### 3.3 의존성 그래프
- **DAG (Directed Acyclic Graph)** 구조
- 레벨 기반 생성 알고리즘
- `avg_dependencies`, `max_depth` 파라미터로 제어

## 4. 협업 네트워크

### 4.1 네트워크 유형
| 유형 | 설명 | 주요 파라미터 |
|------|------|--------------|
| erdos_renyi | 랜덤 그래프 | p (연결 확률) |
| watts_strogatz | 소규모 세계 | k (이웃 수), beta (재연결 확률) |
| barabasi_albert | 척도 없는 | m (새 노드당 엣지 수) |
| org_hierarchy | 조직 계층 | teams, team_size, inter_team_prob |

### 4.2 엣지 속성
- **trust_weight**: 신뢰도 (0~1)
- **latency**: 통신 지연 (0~1)
- **comm_frequency**: 통신 빈도

## 5. 시뮬레이션 업데이트 순서 (Staged Activation)

매 스텝마다 다음 단계가 순차 실행됩니다:

1. **Task Selection Stage**: 태스크 할당/선택
2. **Work Stage**: 작업 진행, AI 사용 결정
3. **Interaction Stage**: 질문/도움/페어링/리뷰 요청
4. **Quality Stage**: 결함 발생/탐지, 테스트
5. **Integration Stage**: 머지/충돌/해결
6. **Metrics Stage**: 지표 수집

## 6. 핵심 행동 규칙

### 6.1 작업 속도 계산
```
velocity = base_velocity 
         × context_penalty 
         × ai_speed_factor 
         × complexity_factor 
         × expertise_factor
```

### 6.2 AI 사용 결정 (Adaptive 정책)
```
logit = 2.0 × (ai_usage_rate - 0.5)
      + 1.5 × (ai_proficiency - 0.5)
      + 0.3 × (complexity - 5)
      - 1.0 × uncertainty
      + 0.5 × verification_rigor
      + 1.0 × (ai_risk_tolerance - 0.5)
      + 0.5 × fatigue
      - 0.5 × expertise

P(use_ai) = sigmoid(logit)
```

### 6.3 결함 발생 확률
```
bug_prob = bug_base_prob 
         × ai_risk_factor 
         × (1 - verification_effect)
         × complexity_factor 
         × uncertainty_factor
```

## 7. 지표 정의

### 7.1 생산성 KPI
- **Throughput**: `completed_tasks / steps`
- **Lead Time**: `deploy_step - create_step` (평균)
- **Cycle Time**: `complete_step - start_step` (평균)
- **WIP**: 진행 중 태스크 수

### 7.2 품질 KPI
- **Rework Rate**: `reworked_tasks / total_tasks`
- **Defect Rate**: `undetected_bugs / deployed_tasks`
- **Detection Rate**: `detected_bugs / introduced_bugs`

### 7.3 AI 관련 KPI
- **AI Usage Rate**: `ai_events / tasks_completed`
- **AI Induced Risk**: `ai_bug_rate / non_ai_bug_rate`
- **Verification Cost**: 검증으로 인한 추가 시간

## 8. 가정 및 제약

1. **동일 시간 단위**: 모든 개발자는 동일한 시간 단위(step)로 작업
2. **단일 태스크**: 개발자는 한 번에 하나의 태스크만 수행
3. **즉시 시작**: 가용 태스크가 있으면 즉시 시작 가능
4. **AI 효과 단순화**: AI의 효과는 속도 증가 + 결함 리스크로 단순화
5. **네트워크 고정**: 시뮬레이션 중 네트워크 구조는 변하지 않음

## 9. 확장 포인트

- 새로운 개발자 속성 추가
- 커스텀 정책 플러그인
- 추가 네트워크 유형
- 새로운 KPI 정의
- 시각화 컴포넌트

