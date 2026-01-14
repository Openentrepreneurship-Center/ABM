"""
Mesa ABM 시뮬레이션 대시보드
Streamlit 기반 시각화 UI
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import networkx as nx
import time

from sim.model import ProjectModel
from sim.config import get_default_config, load_config, SimulationConfig
from sim.metrics import calculate_metrics
from sim.tasks import TaskState

# 페이지 설정
st.set_page_config(
    page_title="Developer-AI ABM Simulator",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 커스텀 CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 1rem 0;
    }
    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #0f3460;
    }
    .stMetric {
        background: rgba(102, 126, 234, 0.1);
        border-radius: 8px;
        padding: 0.5rem;
    }
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #1a1a2e 0%, #0f0f23 100%);
    }
</style>
""", unsafe_allow_html=True)

# 세션 상태 초기화
if 'model' not in st.session_state:
    st.session_state.model = None
if 'metrics' not in st.session_state:
    st.session_state.metrics = None
if 'history' not in st.session_state:
    st.session_state.history = []


def create_network_graph(model):
    """네트워크 그래프 생성"""
    G = model.network.graph
    pos = nx.spring_layout(G, seed=42)
    
    # 엣지
    edge_x, edge_y = [], []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
    
    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=0.5, color='#888'),
        hoverinfo='none',
        mode='lines'
    )
    
    # 노드
    node_x = [pos[node][0] for node in G.nodes()]
    node_y = [pos[node][1] for node in G.nodes()]
    
    # 노드 색상: 상태에 따라
    node_colors = []
    node_text = []
    for dev in model.developers:
        state = dev.state.value
        if state == 'working':
            node_colors.append('#4CAF50')  # 녹색
        elif state == 'reviewing':
            node_colors.append('#FF9800')  # 주황
        elif state == 'idle':
            node_colors.append('#2196F3')  # 파랑
        else:
            node_colors.append('#9E9E9E')  # 회색
        
        node_text.append(
            f"Developer {dev.developer_id}<br>"
            f"State: {state}<br>"
            f"Tasks: {dev.tasks_completed}<br>"
            f"AI Usage: {dev.ai_usage_count}"
        )
    
    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers+text',
        hoverinfo='text',
        text=[str(i) for i in range(len(node_x))],
        textposition='middle center',
        textfont=dict(size=8, color='white'),
        hovertext=node_text,
        marker=dict(
            size=25,
            color=node_colors,
            line=dict(width=2, color='white')
        )
    )
    
    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        showlegend=False,
        hovermode='closest',
        margin=dict(b=0, l=0, r=0, t=30),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=400,
        title=dict(text="Developer Network", x=0.5)
    )
    
    return fig


def create_task_status_chart(model):
    """태스크 상태 파이 차트"""
    states = {}
    for task in model.backlog.tasks.values():
        state = task.state.value
        states[state] = states.get(state, 0) + 1
    
    colors = {
        'todo': '#9E9E9E',
        'in_progress': '#2196F3',
        'in_review': '#FF9800',
        'rework': '#f44336',
        'done': '#8BC34A',
        'merged': '#4CAF50',
        'deployed': '#00BCD4',
        'blocked': '#795548'
    }
    
    fig = go.Figure(data=[go.Pie(
        labels=list(states.keys()),
        values=list(states.values()),
        hole=0.4,
        marker_colors=[colors.get(s, '#666') for s in states.keys()],
        textinfo='label+value',
        textposition='outside'
    )])
    
    fig.update_layout(
        title=dict(text="Task Status", x=0.5),
        paper_bgcolor='rgba(0,0,0,0)',
        height=350,
        margin=dict(t=50, b=0, l=0, r=0),
        showlegend=False
    )
    
    return fig


def create_kpi_timeline(model_df):
    """KPI 시계열 차트"""
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Throughput', 'WIP (Work In Progress)', 
                       'AI Usage', 'Task Completion'),
        vertical_spacing=0.15,
        horizontal_spacing=0.1
    )
    
    # Throughput
    fig.add_trace(
        go.Scatter(y=model_df['throughput'], mode='lines',
                  line=dict(color='#667eea', width=2),
                  fill='tozeroy', fillcolor='rgba(102,126,234,0.2)'),
        row=1, col=1
    )
    
    # WIP
    fig.add_trace(
        go.Scatter(y=model_df['wip'], mode='lines',
                  line=dict(color='#f093fb', width=2),
                  fill='tozeroy', fillcolor='rgba(240,147,251,0.2)'),
        row=1, col=2
    )
    
    # AI Usage
    fig.add_trace(
        go.Scatter(y=model_df['ai_usage_count'], mode='lines',
                  line=dict(color='#4facfe', width=2),
                  fill='tozeroy', fillcolor='rgba(79,172,254,0.2)'),
        row=2, col=1
    )
    
    # Tasks Deployed
    fig.add_trace(
        go.Scatter(y=model_df['tasks_deployed'], mode='lines',
                  line=dict(color='#43e97b', width=2),
                  fill='tozeroy', fillcolor='rgba(67,233,123,0.2)'),
        row=2, col=2
    )
    
    fig.update_layout(
        height=450,
        showlegend=False,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(t=40, b=20)
    )
    
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
    
    return fig


def create_developer_stats_chart(model):
    """개발자 통계 차트"""
    dev_data = []
    for dev in model.developers:
        dev_data.append({
            'ID': f"Dev {dev.developer_id}",
            'Tasks Completed': dev.tasks_completed,
            'AI Usage': dev.ai_usage_count,
            'Fatigue': dev.attrs.fatigue,
            'Skill': dev.attrs.skill_general
        })
    
    df = pd.DataFrame(dev_data)
    
    fig = px.bar(
        df.head(15),  # 상위 15명만
        x='ID',
        y=['Tasks Completed', 'AI Usage'],
        barmode='group',
        color_discrete_sequence=['#667eea', '#f093fb']
    )
    
    fig.update_layout(
        title=dict(text="Developer Performance (Top 15)", x=0.5),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=350,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        margin=dict(t=60, b=40)
    )
    
    return fig


def run_simulation(config, progress_bar, status_text):
    """시뮬레이션 실행"""
    model = ProjectModel(config)
    
    step_data = []
    
    for step in range(config.num_steps):
        model.step()
        
        # 진행률 업데이트
        progress = (step + 1) / config.num_steps
        progress_bar.progress(progress)
        status_text.text(f"Step {step + 1} / {config.num_steps}")
        
        # 스텝 데이터 수집
        step_data.append({
            'step': step + 1,
            'throughput': model.backlog.get_throughput(step + 1),
            'wip': model.backlog.get_wip_count(),
            'ai_usage_count': sum(d.ai_usage_count for d in model.developers),
            'tasks_deployed': len([t for t in model.backlog.tasks.values() 
                                  if t.state == TaskState.DEPLOYED]),
            'tasks_in_progress': len([t for t in model.backlog.tasks.values() 
                                     if t.state == TaskState.IN_PROGRESS]),
        })
        
        # UI 업데이트를 위한 짧은 지연 (선택적)
        if step % 10 == 0:
            time.sleep(0.01)
    
    return model, pd.DataFrame(step_data)


# ============ 메인 UI ============

st.markdown('<h1 class="main-header">🤖 Developer-AI Interaction Simulator</h1>', 
            unsafe_allow_html=True)

# 사이드바: 설정
with st.sidebar:
    st.header("⚙️ Simulation Settings")
    
    # 프리셋 선택
    preset = st.selectbox(
        "Scenario Preset",
        ["Custom", "Baseline", "High-AI Low-Verify", "High-AI High-Verify", 
         "Dense Network", "Sparse Network", "High Dependency"]
    )
    
    st.divider()
    
    # 기본 파라미터
    st.subheader("Basic Parameters")
    num_developers = st.slider("Number of Developers", 5, 100, 30)
    num_tasks = st.slider("Number of Tasks", 20, 500, 200)
    num_steps = st.slider("Simulation Steps", 50, 500, 150)
    seed = st.number_input("Random Seed", value=42, min_value=1)
    
    st.divider()
    
    # AI 설정
    st.subheader("AI Settings")
    ai_speed_gain = st.slider("AI Speed Gain", 0.0, 0.5, 0.25)
    ai_bug_risk = st.slider("AI Bug Risk Multiplier", 1.0, 2.0, 1.2)
    
    st.divider()
    
    # 네트워크 설정
    st.subheader("Network Settings")
    network_type = st.selectbox(
        "Network Type",
        ["watts_strogatz", "erdos_renyi", "barabasi_albert", "org_hierarchy"]
    )
    
    st.divider()
    
    # 정책 설정
    st.subheader("Policies")
    ai_policy = st.selectbox("AI Usage Policy", 
                             ["adaptive", "conservative", "aggressive"])
    review_policy = st.selectbox("Review Policy", 
                                 ["standard", "strict", "lenient"])
    
    st.divider()
    
    # 실행 버튼
    run_button = st.button("🚀 Run Simulation", type="primary", use_container_width=True)


# 메인 콘텐츠
if run_button:
    # 설정 생성
    config = get_default_config()
    
    # 프리셋 적용
    if preset == "High-AI Low-Verify":
        config = load_config("configs/scenario_high_ai_low_verify.yaml")
    elif preset == "High-AI High-Verify":
        config = load_config("configs/scenario_high_ai_high_verify.yaml")
    elif preset == "Dense Network":
        config = load_config("configs/scenario_dense_network.yaml")
    elif preset == "Sparse Network":
        config = load_config("configs/scenario_sparse_network.yaml")
    elif preset == "High Dependency":
        config = load_config("configs/scenario_high_dependency.yaml")
    
    # 커스텀 설정 적용
    config.num_developers = num_developers
    config.num_tasks = num_tasks
    config.num_steps = num_steps
    config.seed = seed
    config.ai_effects.speed_gain = ai_speed_gain
    config.ai_effects.bug_risk_multiplier = ai_bug_risk
    config.network.type = network_type
    config.policies.ai_usage = ai_policy
    config.policies.review = review_policy
    
    # 진행 표시
    st.subheader("🔄 Running Simulation...")
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # 시뮬레이션 실행
    model, step_df = run_simulation(config, progress_bar, status_text)
    
    # 결과 저장
    st.session_state.model = model
    st.session_state.step_df = step_df
    st.session_state.metrics = calculate_metrics(model, "dashboard_run")
    
    status_text.text("✅ Simulation Complete!")
    time.sleep(0.5)
    progress_bar.empty()
    status_text.empty()


# 결과 표시
if st.session_state.model is not None:
    model = st.session_state.model
    metrics = st.session_state.metrics
    step_df = st.session_state.step_df
    
    # KPI 카드
    st.subheader("📊 Key Performance Indicators")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "🎯 Throughput",
            f"{metrics.throughput:.3f}",
            help="Tasks completed per step"
        )
    
    with col2:
        lead_time = metrics.avg_lead_time if metrics.avg_lead_time else 0
        st.metric(
            "⏱️ Lead Time",
            f"{lead_time:.1f}",
            help="Average time from creation to deployment"
        )
    
    with col3:
        deployed = len([t for t in model.backlog.tasks.values() 
                       if t.state == TaskState.DEPLOYED])
        st.metric(
            "✅ Deployed",
            f"{deployed}/{len(model.backlog.tasks)}",
            help="Tasks deployed / Total tasks"
        )
    
    with col4:
        st.metric(
            "🔄 Rework Rate",
            f"{metrics.rework_rate:.1%}",
            delta=f"{(metrics.rework_rate - 0.1)*100:.1f}%" if metrics.rework_rate > 0.1 else None,
            delta_color="inverse",
            help="Percentage of tasks requiring rework"
        )
    
    with col5:
        st.metric(
            "🤖 AI Usage",
            f"{metrics.ai_usage_count}",
            help="Total AI usage events"
        )
    
    st.divider()
    
    # 시각화
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Timeline", "🔗 Network", "📋 Tasks", "👥 Developers"])
    
    with tab1:
        st.plotly_chart(create_kpi_timeline(step_df), use_container_width=True)
    
    with tab2:
        col1, col2 = st.columns([2, 1])
        with col1:
            st.plotly_chart(create_network_graph(model), use_container_width=True)
        with col2:
            st.markdown("### Network Stats")
            stats = model.network.get_network_stats()
            st.write(f"**Nodes:** {stats['num_nodes']}")
            st.write(f"**Edges:** {stats['num_edges']}")
            st.write(f"**Density:** {stats['density']:.3f}")
            st.write(f"**Avg Degree:** {stats['avg_degree']:.2f}")
            st.write(f"**Clustering:** {stats['avg_clustering']:.3f}")
            
            # 범례
            st.markdown("### Status Legend")
            st.markdown("🟢 **Working**")
            st.markdown("🟠 **Reviewing**")
            st.markdown("🔵 **Idle**")
            st.markdown("⚪ **Other**")
    
    with tab3:
        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(create_task_status_chart(model), use_container_width=True)
        with col2:
            # 태스크 테이블
            task_data = []
            for task in list(model.backlog.tasks.values())[:20]:
                task_data.append({
                    'ID': task.task_id,
                    'State': task.state.value,
                    'Complexity': task.complexity,
                    'Module': task.module,
                    'AI Used': '✓' if task.ai_used else '',
                    'Has Bug': '⚠️' if task.has_bug else ''
                })
            st.dataframe(pd.DataFrame(task_data), use_container_width=True, height=350)
    
    with tab4:
        st.plotly_chart(create_developer_stats_chart(model), use_container_width=True)
        
        # 개발자 상세 테이블
        dev_data = []
        for dev in model.developers:
            dev_data.append({
                'ID': dev.developer_id,
                'State': dev.state.value,
                'Tasks Done': dev.tasks_completed,
                'AI Usage': dev.ai_usage_count,
                'Skill': f"{dev.attrs.skill_general:.2f}",
                'Fatigue': f"{dev.attrs.fatigue:.2f}",
                'Reviews': dev.reviews_done,
                'Bugs Found': dev.bugs_detected
            })
        st.dataframe(pd.DataFrame(dev_data), use_container_width=True)
    
    st.divider()
    
    # 상세 리포트
    with st.expander("📝 Detailed Report"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Quality Metrics")
            st.write(f"- **Defect Rate:** {metrics.defect_rate:.2%}")
            st.write(f"- **Bugs Introduced:** {metrics.bugs_introduced}")
            st.write(f"- **Bugs Detected:** {metrics.bugs_detected}")
            st.write(f"- **Detection Rate:** {metrics.detection_rate:.2%}")
        
        with col2:
            st.markdown("### Collaboration Metrics")
            st.write(f"- **Help Events:** {metrics.help_events}")
            st.write(f"- **Review Events:** {metrics.review_events}")
            st.write(f"- **Conflicts:** {metrics.conflicts}")
            st.write(f"- **Avg Collab Load:** {metrics.avg_collaboration_load:.2f}")

else:
    # 초기 화면
    st.info("👈 Configure simulation parameters in the sidebar and click **Run Simulation** to start!")
    
    # 시나리오 설명
    st.subheader("📚 Available Scenarios")
    
    scenarios = {
        "Baseline": "Standard configuration with balanced AI usage and verification.",
        "High-AI Low-Verify": "Heavy AI usage with minimal verification. Fast but risky.",
        "High-AI High-Verify": "Heavy AI usage with thorough verification. Balanced approach.",
        "Dense Network": "Highly connected collaboration network. More knowledge sharing.",
        "Sparse Network": "Loosely connected network. More independent work.",
        "High Dependency": "Complex task dependencies. Longer lead times expected."
    }
    
    cols = st.columns(3)
    for i, (name, desc) in enumerate(scenarios.items()):
        with cols[i % 3]:
            st.markdown(f"**{name}**")
            st.caption(desc)
    
    st.divider()
    
    # 모델 설명
    st.subheader("🔬 About This Simulator")
    st.markdown("""
    This Agent-Based Model (ABM) simulates software development teams using AI tools.
    
    **Key Components:**
    - 👤 **Developers** with 17+ attributes (skills, AI proficiency, collaboration tendencies)
    - 📋 **Tasks** with complexity, dependencies, and quality requirements
    - 🔗 **Collaboration Network** modeling team interactions
    - 🤖 **AI Usage** with speed gains and quality trade-offs
    
    **Observe how different configurations affect:**
    - Productivity (throughput, lead time)
    - Quality (defect rate, rework)
    - Collaboration patterns
    - AI effectiveness
    """)

