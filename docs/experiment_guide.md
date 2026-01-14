# 실험 가이드 (Experiment Guide)

이 문서는 시뮬레이션 실험을 설계하고 수행하는 방법을 설명합니다.

## 1. 실험 설계 원칙

### 1.1 연구 질문 정의

실험을 시작하기 전에 명확한 연구 질문을 정의합니다:

- "AI 사용률이 증가하면 생산성은 어떻게 변하는가?"
- "검증 강도가 결함률에 미치는 영향은?"
- "협업 네트워크 밀도가 리드타임에 미치는 영향은?"

### 1.2 독립 변수와 종속 변수

| 유형 | 예시 |
|------|------|
| **독립 변수** | AI 사용률, 검증 강도, 네트워크 유형, 팀 규모 |
| **종속 변수** | 처리량, 리드타임, 결함률, 리워크 비율 |
| **통제 변수** | 시드, 태스크 수, 스텝 수 |

## 2. 실험 유형

### 2.1 단일 요인 실험

하나의 파라미터만 변화시키고 나머지는 고정:

```bash
python -m sim batch \
    --config configs/base.yaml \
    --runs 20 \
    -p ai_effects.speed_gain=0.1,0.2,0.3,0.4,0.5
```

### 2.2 다중 요인 실험

여러 파라미터를 동시에 변화 (전체 조합):

```bash
python -m sim batch \
    --config configs/base.yaml \
    --runs 10 \
    -p ai_effects.speed_gain=0.15,0.25,0.35 \
    -p ai_effects.bug_risk_multiplier=1.1,1.2,1.3
```

### 2.3 시나리오 비교

사전 정의된 시나리오들 비교:

```bash
# 각 시나리오 실행
for scenario in base high_ai_low_verify high_ai_high_verify dense_network sparse_network high_dependency; do
    python -m sim run --config configs/scenario_${scenario}.yaml -o results/scenarios
done

# 결과 비교
python -m sim compare results/scenarios
```

## 3. 재현성 보장

### 3.1 시드 관리

```yaml
# 설정 파일에서 시드 고정
seed: 42
```

```bash
# CLI에서 시드 지정
python -m sim run --config configs/base.yaml --seed 12345
```

### 3.2 환경 기록

```bash
# 의존성 버전 기록
pip freeze > experiment_requirements.txt
```

### 3.3 결과 저장

모든 실행은 자동으로 다음을 저장합니다:
- `config.yaml`: 사용된 설정
- `metadata.json`: 실행 메타데이터
- `summary.json`: 요약 지표
- `model_data.csv`: 스텝별 데이터
- `tasks_data.csv`: 태스크 데이터

## 4. 통계적 분석

### 4.1 반복 실행

결과의 안정성을 위해 충분한 반복이 필요합니다:

```bash
# 최소 20회 반복 권장
python -m sim batch --config configs/base.yaml --runs 20
```

### 4.2 결과 분석

```python
import pandas as pd
import scipy.stats as stats

# 결과 로드
df = pd.read_csv("batch_results/batch_xxx/all_results.csv")

# 기술 통계
print(df.groupby("param_ai_effects.speed_gain")["throughput"].describe())

# t-검정 (두 그룹 비교)
group1 = df[df["param_speed_gain"] == 0.1]["throughput"]
group2 = df[df["param_speed_gain"] == 0.4]["throughput"]
t_stat, p_value = stats.ttest_ind(group1, group2)
print(f"t-statistic: {t_stat:.4f}, p-value: {p_value:.4f}")

# ANOVA (세 그룹 이상)
groups = [
    df[df["param_speed_gain"] == val]["throughput"]
    for val in [0.1, 0.25, 0.4]
]
f_stat, p_value = stats.f_oneway(*groups)
print(f"F-statistic: {f_stat:.4f}, p-value: {p_value:.4f}")
```

## 5. 시각화

### 5.1 기본 플롯

```python
import matplotlib.pyplot as plt
import seaborn as sns

# 박스플롯
fig, axes = plt.subplots(2, 2, figsize=(12, 10))

metrics = ["throughput", "avg_lead_time", "rework_rate", "defect_rate"]
for ax, metric in zip(axes.flatten(), metrics):
    sns.boxplot(data=df, x="param_speed_gain", y=metric, ax=ax)
    ax.set_title(metric)

plt.tight_layout()
plt.savefig("comparison.png", dpi=150)
```

### 5.2 시계열 분석

```python
# 스텝별 데이터 로드
step_df = pd.read_csv("results/run_xxx/model_data.csv")

fig, axes = plt.subplots(2, 2, figsize=(12, 8))

metrics = ["throughput", "wip", "ai_usage_count", "defect_rate"]
for ax, metric in zip(axes.flatten(), metrics):
    ax.plot(step_df.index, step_df[metric])
    ax.set_xlabel("Step")
    ax.set_ylabel(metric)
    ax.set_title(metric)

plt.tight_layout()
plt.savefig("timeseries.png", dpi=150)
```

### 5.3 상관관계 분석

```python
# 상관관계 히트맵
corr_cols = ["throughput", "avg_lead_time", "rework_rate", 
             "defect_rate", "ai_usage_rate"]
correlation = df[corr_cols].corr()

plt.figure(figsize=(10, 8))
sns.heatmap(correlation, annot=True, cmap="coolwarm", center=0)
plt.title("KPI Correlation Matrix")
plt.savefig("correlation.png", dpi=150)
```

## 6. 실험 예제

### 6.1 AI 효과 분석 실험

**연구 질문**: AI 사용 증가가 생산성과 품질에 미치는 트레이드오프는?

```bash
# 1. 배치 실행
python scripts/run_batch.py \
    --config configs/base.yaml \
    --runs 30 \
    -p developer_attributes.ai_usage_rate.params.a=1,2,3,4,5 \
    --output experiments/ai_effect

# 2. 결과 분석
python scripts/summarize_results.py \
    experiments/ai_effect/<batch_id> \
    --plot \
    --report experiments/ai_effect/analysis_report.md
```

### 6.2 검증 비용-효과 분석

**연구 질문**: 검증 강도를 높이면 어느 수준에서 비용 대비 효과가 감소하는가?

```yaml
# configs/experiment_verification.yaml
developer_attributes:
  verification_rigor:
    type: "constant"
    params:
      value: 0.0  # 이 값을 0.0, 0.25, 0.5, 0.75, 1.0으로 변경하며 실험
```

```bash
for rigor in 0.0 0.25 0.5 0.75 1.0; do
    python -m sim run \
        --config configs/base.yaml \
        --output experiments/verification \
        # 설정 override 방법 필요
done
```

### 6.3 네트워크 구조 영향 분석

**연구 질문**: 협업 네트워크 구조가 지식 공유와 생산성에 미치는 영향은?

```bash
# 각 네트워크 유형별 실험
for config in sparse_network dense_network; do
    python -m sim run \
        --config configs/scenario_${config}.yaml \
        --output experiments/network \
        --seed 42
done

# 비교 분석
python -m sim compare experiments/network
```

## 7. 결과 보고

### 7.1 자동 보고서 생성

```bash
python scripts/summarize_results.py \
    batch_results/<batch_id> \
    --report results_report.md
```

### 7.2 보고서 구조

```markdown
# 실험 결과 보고서

## 1. 실험 개요
- 목적
- 파라미터 설정
- 실행 횟수

## 2. 주요 발견
- 통계적으로 유의미한 결과
- 트레이드오프 분석

## 3. 상세 결과
- 파라미터별 통계표
- 시각화

## 4. 결론 및 제언
```

## 8. 체크리스트

### 8.1 실험 전
- [ ] 연구 질문 명확히 정의
- [ ] 파라미터 범위 결정
- [ ] 반복 횟수 결정 (최소 20회)
- [ ] 시드 설정

### 8.2 실험 중
- [ ] 모든 설정 파일 저장
- [ ] 중간 결과 백업
- [ ] 로그 확인

### 8.3 실험 후
- [ ] 결과 검증 (재현성 확인)
- [ ] 통계적 분석
- [ ] 시각화
- [ ] 보고서 작성

