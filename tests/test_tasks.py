"""
태스크 시스템 테스트
"""

import pytest
import numpy as np

from sim.tasks import Task, TaskState, Backlog, DependencyGraph
from sim.config import get_default_config


class TestTask:
    """태스크 테스트"""
    
    def test_task_creation(self):
        """태스크 생성"""
        task = Task(
            task_id=0,
            complexity=5.0,
            uncertainty=0.3,
            module=0,
            bug_base_prob=0.1,
            rework_multiplier=2.0,
            review_required=True,
            test_required=True,
        )
        
        assert task.task_id == 0
        assert task.state == TaskState.TODO
        assert task.remaining_work > 0
        assert task.initial_work == task.remaining_work
    
    def test_task_progress(self):
        """태스크 진행"""
        task = Task(
            task_id=0,
            complexity=2.0,
            uncertainty=0.0,
            module=0,
            bug_base_prob=0.1,
            rework_multiplier=1.0,
            review_required=False,
            test_required=False,
        )
        
        initial_work = task.remaining_work
        
        # 일부 진행
        completed = task.progress(1.0)
        assert not completed
        assert task.remaining_work < initial_work
        
        # 완료까지 진행
        completed = task.progress(task.remaining_work + 1)
        assert completed
        assert task.remaining_work == 0
    
    def test_task_state_transitions(self):
        """태스크 상태 전이"""
        task = Task(
            task_id=0,
            complexity=2.0,
            uncertainty=0.0,
            module=0,
            bug_base_prob=0.1,
            rework_multiplier=1.0,
            review_required=True,
            test_required=False,
        )
        
        # 시작
        task.start(developer_id=1, current_step=0)
        assert task.state == TaskState.IN_PROGRESS
        assert task.assigned_to == 1
        
        # 리뷰 제출
        task.submit_for_review(current_step=5)
        assert task.state == TaskState.IN_REVIEW
        
        # 리뷰 승인
        task.approve_review(current_step=6)
        assert task.state == TaskState.MERGED
    
    def test_task_rework(self):
        """리워크 테스트"""
        task = Task(
            task_id=0,
            complexity=2.0,
            uncertainty=0.0,
            module=0,
            bug_base_prob=0.1,
            rework_multiplier=2.0,
            review_required=True,
            test_required=False,
        )
        
        task.start(developer_id=1, current_step=0)
        task.remaining_work = 0
        task.submit_for_review(current_step=1)
        
        # 리뷰 반려
        task.reject_review(comments=1)
        
        assert task.state == TaskState.REWORK
        assert task.rework_count == 1
        assert task.remaining_work > 0


class TestDependencyGraph:
    """의존성 그래프 테스트"""
    
    def test_dag_generation(self):
        """DAG 생성"""
        rng = np.random.default_rng(42)
        
        graph = DependencyGraph(
            num_tasks=20,
            avg_dependencies=1.5,
            max_depth=4,
            rng=rng
        )
        
        # 모든 태스크가 레벨 할당됨
        assert len(graph.levels) == 20
        
        # 첫 레벨은 의존성 없음
        for task_id, level in graph.levels.items():
            if level == 0:
                assert len(graph.get_dependencies(task_id)) == 0
    
    def test_no_cycles(self):
        """사이클 없음 확인"""
        rng = np.random.default_rng(42)
        
        graph = DependencyGraph(
            num_tasks=50,
            avg_dependencies=2.0,
            max_depth=6,
            rng=rng
        )
        
        # 모든 의존성이 더 낮은 레벨로만 향함
        for task_id in range(50):
            task_level = graph.get_level(task_id)
            for dep in graph.get_dependencies(task_id):
                assert graph.get_level(dep) < task_level


class TestBacklog:
    """백로그 테스트"""
    
    def test_backlog_creation(self):
        """백로그 생성"""
        config = get_default_config()
        config.num_tasks = 20
        rng = np.random.default_rng(42)
        
        backlog = Backlog(config, rng)
        
        assert len(backlog.tasks) == 20
    
    def test_available_tasks(self):
        """가용 태스크 조회"""
        config = get_default_config()
        config.num_tasks = 20
        rng = np.random.default_rng(42)
        
        backlog = Backlog(config, rng)
        
        available = backlog.get_available_tasks()
        
        # 첫 레벨 태스크들은 가용
        assert len(available) > 0
        
        for task in available:
            assert task.state == TaskState.TODO
            assert not task.is_blocked(backlog.completed_task_ids)
    
    def test_wip_count(self):
        """WIP 카운트"""
        config = get_default_config()
        config.num_tasks = 10
        rng = np.random.default_rng(42)
        
        backlog = Backlog(config, rng)
        
        assert backlog.get_wip_count() == 0
        
        # 태스크 시작
        task = backlog.get_available_tasks()[0]
        task.start(developer_id=0, current_step=0)
        
        assert backlog.get_wip_count() == 1

