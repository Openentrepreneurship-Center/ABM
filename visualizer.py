"""
ABM 스타일 시각화
PyGame 기반 실시간 시뮬레이션 뷰어
"""

import pygame
import pygame.gfxdraw
import math
import random
import sys
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict
from enum import Enum

from sim.model import ProjectModel
from sim.config import get_default_config, load_config
from sim.tasks import TaskState
from sim.agents import DeveloperState

# 색상 정의
class Colors:
    BACKGROUND = (18, 18, 28)
    GRID = (30, 30, 45)
    FLOOR = (25, 25, 40)
    DESK = (60, 60, 80)
    DESK_TOP = (80, 80, 100)
    WALL = (45, 45, 65)
    
    # 개발자 상태별 색상
    DEV_IDLE = (100, 149, 237)       # 파란색 - 유휴
    DEV_WORKING = (50, 205, 50)      # 녹색 - 작업중
    DEV_REVIEWING = (255, 165, 0)    # 주황 - 리뷰중
    DEV_HELPING = (255, 105, 180)    # 핑크 - 도움 제공
    DEV_BLOCKED = (220, 20, 60)      # 빨강 - 블로킹
    DEV_WAITING = (148, 0, 211)      # 보라 - 대기중
    
    # 태스크 색상
    TASK_TODO = (128, 128, 128)
    TASK_PROGRESS = (65, 105, 225)
    TASK_REVIEW = (255, 165, 0)
    TASK_DONE = (50, 205, 50)
    TASK_DEPLOYED = (0, 255, 255)
    TASK_REWORK = (255, 69, 0)
    
    # UI 색상
    TEXT = (220, 220, 230)
    TEXT_DIM = (120, 120, 140)
    PANEL_BG = (25, 25, 38)
    PANEL_BORDER = (60, 60, 85)
    ACCENT = (102, 126, 234)
    SUCCESS = (46, 204, 113)
    WARNING = (241, 196, 15)
    DANGER = (231, 76, 60)
    
    # AI 관련
    AI_GLOW = (138, 43, 226)
    AI_PARTICLE = (186, 85, 211)


@dataclass
class VisualDeveloper:
    """시각화용 개발자 상태"""
    id: int
    x: float
    y: float
    target_x: float
    target_y: float
    state: str
    desk_x: int
    desk_y: int
    using_ai: bool = False
    ai_particles: List[Tuple[float, float, float]] = None
    animation_frame: int = 0
    
    def __post_init__(self):
        if self.ai_particles is None:
            self.ai_particles = []


@dataclass
class VisualTask:
    """시각화용 태스크"""
    id: int
    x: float
    y: float
    state: str
    progress: float
    module: int
    complexity: float


class ABMVisualizer:
    """ABM 시뮬레이션 시각화 클래스"""
    
    def __init__(self, config=None, width=1400, height=900):
        pygame.init()
        pygame.display.set_caption("🤖 Developer-AI ABM Simulator")
        
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.font_small = pygame.font.Font(None, 18)
        self.font_large = pygame.font.Font(None, 36)
        self.font_title = pygame.font.Font(None, 48)
        
        # 설정
        if config is None:
            self.config = get_default_config()
            self.config.num_developers = 20
            self.config.num_tasks = 100
            self.config.num_steps = 500
        else:
            self.config = config
        
        # 모델 초기화
        self.model = ProjectModel(self.config)
        
        # 시각화 영역
        self.office_rect = pygame.Rect(50, 100, 900, 650)
        self.panel_rect = pygame.Rect(970, 50, 400, 800)
        
        # 시각 개발자 초기화
        self.visual_developers: List[VisualDeveloper] = []
        self._init_visual_developers()
        
        # 시뮬레이션 상태
        self.running = True
        self.paused = False
        self.step = 0
        self.speed = 1  # 1-10
        self.selected_dev = None
        
        # 통계 히스토리
        self.throughput_history: List[float] = []
        self.wip_history: List[int] = []
        self.ai_usage_history: List[int] = []
        
        # 파티클 시스템
        self.particles: List[Dict] = []
        
        # 메시지 로그
        self.messages: List[Tuple[str, int, Tuple[int, int, int]]] = []
    
    def _init_visual_developers(self):
        """개발자 시각 요소 초기화"""
        # 사무실 레이아웃 계산
        cols = 5
        rows = (self.config.num_developers + cols - 1) // cols
        
        desk_width = 140
        desk_height = 100
        margin_x = 30
        margin_y = 40
        
        start_x = self.office_rect.x + margin_x
        start_y = self.office_rect.y + margin_y
        
        for i, dev in enumerate(self.model.developers):
            col = i % cols
            row = i // cols
            
            desk_x = start_x + col * (desk_width + margin_x)
            desk_y = start_y + row * (desk_height + margin_y)
            
            self.visual_developers.append(VisualDeveloper(
                id=dev.developer_id,
                x=desk_x + desk_width // 2,
                y=desk_y + desk_height // 2,
                target_x=desk_x + desk_width // 2,
                target_y=desk_y + desk_height // 2,
                state=dev.state.value,
                desk_x=desk_x,
                desk_y=desk_y
            ))
    
    def _update_visual_state(self):
        """시각 상태 업데이트"""
        for i, dev in enumerate(self.model.developers):
            vis_dev = self.visual_developers[i]
            vis_dev.state = dev.state.value
            vis_dev.using_ai = dev.ai_usage_count > 0 and dev.state == DeveloperState.WORKING
            vis_dev.animation_frame += 1
            
            # AI 파티클 업데이트
            if vis_dev.using_ai and random.random() < 0.3:
                vis_dev.ai_particles.append((
                    random.uniform(-20, 20),
                    random.uniform(-30, -10),
                    random.uniform(0.5, 1.5)
                ))
            
            # 파티클 제거
            vis_dev.ai_particles = [
                (px, py - 1.5, life - 0.05) 
                for px, py, life in vis_dev.ai_particles 
                if life > 0
            ]
            
            # 상호작용 중이면 이동
            if dev.state == DeveloperState.HELPING and dev.pending_help_requests:
                # 도움 요청한 개발자에게 이동
                target_dev = self.visual_developers[dev.pending_help_requests[0][0] % len(self.visual_developers)]
                vis_dev.target_x = target_dev.x
                vis_dev.target_y = target_dev.y - 30
            elif dev.state == DeveloperState.REVIEWING:
                # 리뷰 영역으로 이동
                vis_dev.target_x = vis_dev.desk_x + 70
                vis_dev.target_y = vis_dev.desk_y + 20
            else:
                # 책상으로 복귀
                vis_dev.target_x = vis_dev.desk_x + 70
                vis_dev.target_y = vis_dev.desk_y + 50
            
            # 부드러운 이동
            dx = vis_dev.target_x - vis_dev.x
            dy = vis_dev.target_y - vis_dev.y
            vis_dev.x += dx * 0.1
            vis_dev.y += dy * 0.1
    
    def _get_dev_color(self, state: str) -> Tuple[int, int, int]:
        """개발자 상태에 따른 색상"""
        colors = {
            'idle': Colors.DEV_IDLE,
            'working': Colors.DEV_WORKING,
            'reviewing': Colors.DEV_REVIEWING,
            'helping': Colors.DEV_HELPING,
            'blocked': Colors.DEV_BLOCKED,
            'waiting_review': Colors.DEV_WAITING,
            'resolving_conflict': Colors.DANGER,
        }
        return colors.get(state, Colors.DEV_IDLE)
    
    def _get_task_color(self, state: str) -> Tuple[int, int, int]:
        """태스크 상태에 따른 색상"""
        colors = {
            'todo': Colors.TASK_TODO,
            'in_progress': Colors.TASK_PROGRESS,
            'in_review': Colors.TASK_REVIEW,
            'done': Colors.TASK_DONE,
            'deployed': Colors.TASK_DEPLOYED,
            'rework': Colors.TASK_REWORK,
            'merged': Colors.SUCCESS,
        }
        return colors.get(state, Colors.TASK_TODO)
    
    def _draw_office(self):
        """사무실 배경 그리기"""
        # 바닥
        pygame.draw.rect(self.screen, Colors.FLOOR, self.office_rect)
        pygame.draw.rect(self.screen, Colors.WALL, self.office_rect, 3)
        
        # 그리드 라인
        for x in range(self.office_rect.x, self.office_rect.right, 50):
            pygame.draw.line(self.screen, Colors.GRID, 
                           (x, self.office_rect.y), 
                           (x, self.office_rect.bottom), 1)
        for y in range(self.office_rect.y, self.office_rect.bottom, 50):
            pygame.draw.line(self.screen, Colors.GRID,
                           (self.office_rect.x, y),
                           (self.office_rect.right, y), 1)
    
    def _draw_desk(self, x: int, y: int, dev_id: int, state: str, using_ai: bool):
        """책상 그리기"""
        desk_w, desk_h = 130, 90
        
        # 책상 그림자
        pygame.draw.rect(self.screen, (15, 15, 25), 
                        (x + 4, y + 4, desk_w, desk_h), border_radius=5)
        
        # 책상 본체
        pygame.draw.rect(self.screen, Colors.DESK,
                        (x, y, desk_w, desk_h), border_radius=5)
        
        # 책상 상판
        pygame.draw.rect(self.screen, Colors.DESK_TOP,
                        (x + 5, y + 5, desk_w - 10, 35), border_radius=3)
        
        # 모니터
        monitor_x = x + 10
        monitor_y = y + 10
        pygame.draw.rect(self.screen, (20, 20, 30),
                        (monitor_x, monitor_y, 50, 30), border_radius=2)
        
        # 모니터 화면 (상태에 따른 색상)
        screen_color = self._get_dev_color(state)
        if state == 'working':
            # 작업 중이면 화면 애니메이션
            pygame.draw.rect(self.screen, screen_color,
                            (monitor_x + 3, monitor_y + 3, 44, 24), border_radius=1)
        else:
            pygame.draw.rect(self.screen, (40, 40, 50),
                            (monitor_x + 3, monitor_y + 3, 44, 24), border_radius=1)
        
        # AI 사용 중 표시
        if using_ai:
            glow_surf = pygame.Surface((60, 40), pygame.SRCALPHA)
            for r in range(20, 0, -2):
                alpha = int(100 * (1 - r/20))
                pygame.draw.circle(glow_surf, (*Colors.AI_GLOW, alpha), (30, 20), r)
            self.screen.blit(glow_surf, (monitor_x - 5, monitor_y - 5))
            
            # AI 아이콘
            ai_text = self.font_small.render("AI", True, Colors.AI_PARTICLE)
            self.screen.blit(ai_text, (monitor_x + 18, monitor_y + 8))
        
        # 개발자 ID
        id_text = self.font_small.render(f"Dev {dev_id}", True, Colors.TEXT_DIM)
        self.screen.blit(id_text, (x + desk_w - 45, y + desk_h - 20))
    
    def _draw_developer(self, vis_dev: VisualDeveloper):
        """개발자 캐릭터 그리기"""
        x, y = int(vis_dev.x), int(vis_dev.y)
        color = self._get_dev_color(vis_dev.state)
        
        # 그림자
        pygame.draw.ellipse(self.screen, (10, 10, 15), (x - 12, y + 15, 24, 8))
        
        # 몸통
        body_points = [
            (x, y - 5),
            (x - 10, y + 15),
            (x + 10, y + 15)
        ]
        pygame.draw.polygon(self.screen, color, body_points)
        
        # 머리
        pygame.draw.circle(self.screen, (255, 220, 185), (x, y - 12), 8)
        
        # 상태 표시 아이콘
        if vis_dev.state == 'working':
            # 작업 중 - 키보드 타이핑 애니메이션
            offset = math.sin(vis_dev.animation_frame * 0.3) * 2
            pygame.draw.circle(self.screen, Colors.SUCCESS, (x, int(y - 25 + offset)), 4)
        elif vis_dev.state == 'reviewing':
            # 리뷰 중 - 돋보기 아이콘
            pygame.draw.circle(self.screen, Colors.WARNING, (x, y - 25), 5, 2)
            pygame.draw.line(self.screen, Colors.WARNING, (x + 3, y - 22), (x + 7, y - 18), 2)
        elif vis_dev.state == 'helping':
            # 도움 - 말풍선
            pygame.draw.circle(self.screen, Colors.DEV_HELPING, (x + 12, y - 20), 6)
            pygame.draw.polygon(self.screen, Colors.DEV_HELPING, 
                              [(x + 8, y - 15), (x + 5, y - 10), (x + 11, y - 14)])
        
        # AI 파티클
        for px, py, life in vis_dev.ai_particles:
            if life > 0:
                alpha = max(0, min(255, int(255 * life)))
                radius = max(1, int(3 * life))
                surf = pygame.Surface((6, 6), pygame.SRCALPHA)
                pygame.draw.circle(surf, (Colors.AI_PARTICLE[0], Colors.AI_PARTICLE[1], 
                                         Colors.AI_PARTICLE[2], alpha), (3, 3), radius)
                self.screen.blit(surf, (int(x + px - 3), int(y + py - 3)))
        
        # 선택된 개발자 표시
        if self.selected_dev == vis_dev.id:
            pygame.draw.circle(self.screen, Colors.ACCENT, (x, y), 25, 2)
    
    def _draw_task_board(self):
        """태스크 보드 그리기 (사무실 오른쪽)"""
        board_x = self.office_rect.right - 150
        board_y = self.office_rect.y + 20
        board_w = 130
        board_h = 200
        
        # 보드 배경
        pygame.draw.rect(self.screen, (35, 35, 50), 
                        (board_x, board_y, board_w, board_h), border_radius=5)
        pygame.draw.rect(self.screen, Colors.ACCENT,
                        (board_x, board_y, board_w, board_h), 2, border_radius=5)
        
        # 타이틀
        title = self.font_small.render("TASK BOARD", True, Colors.ACCENT)
        self.screen.blit(title, (board_x + 25, board_y + 5))
        
        # 태스크 상태별 개수
        states = {}
        for task in self.model.backlog.tasks.values():
            state = task.state.value
            states[state] = states.get(state, 0) + 1
        
        y_offset = board_y + 30
        for state, count in sorted(states.items()):
            color = self._get_task_color(state)
            
            # 상태 바
            bar_width = min(100, count * 2)
            pygame.draw.rect(self.screen, color,
                           (board_x + 10, y_offset, bar_width, 12), border_radius=2)
            
            # 라벨
            label = self.font_small.render(f"{state[:8]}: {count}", True, Colors.TEXT_DIM)
            self.screen.blit(label, (board_x + 10, y_offset + 14))
            
            y_offset += 30
    
    def _draw_panel(self):
        """정보 패널 그리기"""
        # 패널 배경
        pygame.draw.rect(self.screen, Colors.PANEL_BG, self.panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, Colors.PANEL_BORDER, self.panel_rect, 2, border_radius=10)
        
        x = self.panel_rect.x + 20
        y = self.panel_rect.y + 20
        
        # 타이틀
        title = self.font_title.render("Simulation Dashboard", True, Colors.ACCENT)
        self.screen.blit(title, (x, y))
        y += 50
        
        # 시뮬레이션 상태
        status_text = "▶ RUNNING" if not self.paused else "⏸ PAUSED"
        status_color = Colors.SUCCESS if not self.paused else Colors.WARNING
        status = self.font_large.render(status_text, True, status_color)
        self.screen.blit(status, (x, y))
        y += 40
        
        # 스텝 정보
        step_text = f"Step: {self.model.current_step} / {self.config.num_steps}"
        self.screen.blit(self.font.render(step_text, True, Colors.TEXT), (x, y))
        y += 30
        
        # 진행 바
        progress = self.model.current_step / self.config.num_steps
        bar_w = 360
        pygame.draw.rect(self.screen, Colors.GRID, (x, y, bar_w, 20), border_radius=5)
        pygame.draw.rect(self.screen, Colors.ACCENT, (x, y, int(bar_w * progress), 20), border_radius=5)
        y += 40
        
        pygame.draw.line(self.screen, Colors.PANEL_BORDER, (x, y), (x + 360, y))
        y += 20
        
        # KPI 섹션
        kpi_title = self.font.render("📊 Key Metrics", True, Colors.TEXT)
        self.screen.blit(kpi_title, (x, y))
        y += 30
        
        # 배포된 태스크
        deployed = len([t for t in self.model.backlog.tasks.values() 
                       if t.state == TaskState.DEPLOYED])
        self._draw_metric(x, y, "Deployed", f"{deployed}/{self.config.num_tasks}", Colors.SUCCESS)
        y += 35
        
        # 처리량
        throughput = self.model.backlog.get_throughput(self.model.current_step)
        self._draw_metric(x, y, "Throughput", f"{throughput:.3f}", Colors.ACCENT)
        y += 35
        
        # WIP
        wip = self.model.backlog.get_wip_count()
        self._draw_metric(x, y, "WIP", str(wip), Colors.WARNING)
        y += 35
        
        # 리워크율
        rework_rate = self.model.backlog.get_rework_rate()
        self._draw_metric(x, y, "Rework Rate", f"{rework_rate:.1%}", 
                         Colors.DANGER if rework_rate > 0.15 else Colors.TEXT)
        y += 50
        
        pygame.draw.line(self.screen, Colors.PANEL_BORDER, (x, y), (x + 360, y))
        y += 20
        
        # AI 통계
        ai_title = self.font.render("🤖 AI Usage", True, Colors.TEXT)
        self.screen.blit(ai_title, (x, y))
        y += 30
        
        total_ai = sum(d.ai_usage_count for d in self.model.developers)
        self._draw_metric(x, y, "Total AI Events", str(total_ai), Colors.AI_GLOW)
        y += 35
        
        ai_users = sum(1 for d in self.model.developers if d.ai_usage_count > 0)
        self._draw_metric(x, y, "AI Users", f"{ai_users}/{len(self.model.developers)}", Colors.AI_PARTICLE)
        y += 50
        
        pygame.draw.line(self.screen, Colors.PANEL_BORDER, (x, y), (x + 360, y))
        y += 20
        
        # 개발자 상태
        dev_title = self.font.render("👥 Developer States", True, Colors.TEXT)
        self.screen.blit(dev_title, (x, y))
        y += 30
        
        dev_states = {}
        for dev in self.model.developers:
            state = dev.state.value
            dev_states[state] = dev_states.get(state, 0) + 1
        
        for state, count in sorted(dev_states.items()):
            color = self._get_dev_color(state)
            pygame.draw.circle(self.screen, color, (x + 8, y + 8), 6)
            state_text = self.font_small.render(f"{state}: {count}", True, Colors.TEXT_DIM)
            self.screen.blit(state_text, (x + 20, y))
            y += 22
        
        y += 30
        
        # 컨트롤 안내
        controls = [
            "SPACE - Pause/Resume",
            "↑/↓ - Speed +/-",
            "R - Reset",
            "Q - Quit"
        ]
        
        pygame.draw.line(self.screen, Colors.PANEL_BORDER, (x, y), (x + 360, y))
        y += 15
        
        ctrl_title = self.font_small.render("⌨ Controls", True, Colors.TEXT_DIM)
        self.screen.blit(ctrl_title, (x, y))
        y += 20
        
        for ctrl in controls:
            ctrl_text = self.font_small.render(ctrl, True, Colors.TEXT_DIM)
            self.screen.blit(ctrl_text, (x + 10, y))
            y += 18
    
    def _draw_metric(self, x: int, y: int, label: str, value: str, color: Tuple):
        """메트릭 표시"""
        label_surf = self.font_small.render(label, True, Colors.TEXT_DIM)
        self.screen.blit(label_surf, (x, y))
        
        value_surf = self.font.render(value, True, color)
        self.screen.blit(value_surf, (x + 150, y - 3))
    
    def _draw_mini_chart(self, x: int, y: int, w: int, h: int, 
                        data: List[float], color: Tuple):
        """미니 차트 그리기"""
        if len(data) < 2:
            return
        
        pygame.draw.rect(self.screen, Colors.GRID, (x, y, w, h), border_radius=3)
        
        max_val = max(data) if max(data) > 0 else 1
        points = []
        
        for i, val in enumerate(data[-50:]):  # 최근 50개만
            px = x + (i / 50) * w
            py = y + h - (val / max_val) * h
            points.append((px, py))
        
        if len(points) > 1:
            pygame.draw.lines(self.screen, color, False, points, 2)
    
    def _draw_header(self):
        """헤더 그리기"""
        # 배경
        pygame.draw.rect(self.screen, Colors.PANEL_BG, (0, 0, self.width, 80))
        pygame.draw.line(self.screen, Colors.PANEL_BORDER, (0, 80), (self.width, 80), 2)
        
        # 타이틀
        title = self.font_title.render("🤖 Developer-AI Interaction ABM", True, Colors.TEXT)
        self.screen.blit(title, (50, 25))
        
        # 스피드 표시
        speed_text = f"Speed: {'▶' * self.speed}"
        speed_surf = self.font.render(speed_text, True, Colors.ACCENT)
        self.screen.blit(speed_surf, (self.width - 200, 30))
    
    def _draw_connections(self):
        """개발자 간 연결 그리기 (상호작용 중인 경우)"""
        for dev in self.model.developers:
            if dev.state == DeveloperState.HELPING and dev.pending_help_requests:
                vis_dev = self.visual_developers[dev.developer_id]
                requester_id = dev.pending_help_requests[0][0]
                if requester_id < len(self.visual_developers):
                    target_dev = self.visual_developers[requester_id]
                    
                    # 점선 연결
                    start = (int(vis_dev.x), int(vis_dev.y))
                    end = (int(target_dev.x), int(target_dev.y))
                    
                    # 애니메이션 점선
                    dash_length = 10
                    dx = end[0] - start[0]
                    dy = end[1] - start[1]
                    dist = math.sqrt(dx*dx + dy*dy)
                    if dist > 0:
                        dx, dy = dx/dist, dy/dist
                        offset = (pygame.time.get_ticks() // 50) % dash_length
                        
                        for i in range(int(dist // dash_length)):
                            if i % 2 == 0:
                                x1 = start[0] + (i * dash_length + offset) * dx
                                y1 = start[1] + (i * dash_length + offset) * dy
                                x2 = start[0] + ((i+1) * dash_length + offset) * dx
                                y2 = start[1] + ((i+1) * dash_length + offset) * dy
                                pygame.draw.line(self.screen, Colors.DEV_HELPING,
                                               (int(x1), int(y1)), (int(x2), int(y2)), 2)
    
    def handle_events(self):
        """이벤트 처리"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_UP:
                    self.speed = min(10, self.speed + 1)
                elif event.key == pygame.K_DOWN:
                    self.speed = max(1, self.speed - 1)
                elif event.key == pygame.K_r:
                    self._reset()
                elif event.key == pygame.K_q:
                    self.running = False
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                # 개발자 클릭 감지
                mouse_pos = pygame.mouse.get_pos()
                for vis_dev in self.visual_developers:
                    dx = mouse_pos[0] - vis_dev.x
                    dy = mouse_pos[1] - vis_dev.y
                    if dx*dx + dy*dy < 400:  # 20px 반경
                        self.selected_dev = vis_dev.id
                        break
                else:
                    self.selected_dev = None
    
    def _reset(self):
        """시뮬레이션 리셋"""
        self.model = ProjectModel(self.config)
        self._init_visual_developers()
        self.step = 0
        self.throughput_history = []
        self.wip_history = []
        self.paused = False
    
    def update(self):
        """시뮬레이션 업데이트"""
        if not self.paused and self.model.running:
            for _ in range(self.speed):
                if self.model.running:
                    self.model.step()
                    
                    # 히스토리 업데이트
                    self.throughput_history.append(
                        self.model.backlog.get_throughput(self.model.current_step)
                    )
                    self.wip_history.append(self.model.backlog.get_wip_count())
            
            self._update_visual_state()
    
    def draw(self):
        """화면 그리기"""
        self.screen.fill(Colors.BACKGROUND)
        
        # 헤더
        self._draw_header()
        
        # 사무실
        self._draw_office()
        
        # 연결선
        self._draw_connections()
        
        # 책상과 개발자
        for vis_dev in self.visual_developers:
            dev = self.model.developers[vis_dev.id]
            self._draw_desk(vis_dev.desk_x, vis_dev.desk_y, 
                          vis_dev.id, vis_dev.state, vis_dev.using_ai)
            self._draw_developer(vis_dev)
        
        # 태스크 보드
        self._draw_task_board()
        
        # 정보 패널
        self._draw_panel()
        
        # 시뮬레이션 완료 메시지
        if not self.model.running:
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            self.screen.blit(overlay, (0, 0))
            
            complete_text = self.font_title.render("✅ SIMULATION COMPLETE", True, Colors.SUCCESS)
            text_rect = complete_text.get_rect(center=(self.width//2, self.height//2))
            self.screen.blit(complete_text, text_rect)
            
            restart_text = self.font.render("Press R to restart or Q to quit", True, Colors.TEXT)
            restart_rect = restart_text.get_rect(center=(self.width//2, self.height//2 + 50))
            self.screen.blit(restart_text, restart_rect)
        
        pygame.display.flip()
    
    def run(self):
        """메인 루프"""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()


def main():
    """메인 함수"""
    import argparse
    
    parser = argparse.ArgumentParser(description="ABM Visualizer")
    parser.add_argument("--config", "-c", help="Config file path")
    parser.add_argument("--developers", "-d", type=int, default=20, help="Number of developers")
    parser.add_argument("--tasks", "-t", type=int, default=100, help="Number of tasks")
    parser.add_argument("--steps", "-s", type=int, default=500, help="Number of steps")
    
    args = parser.parse_args()
    
    if args.config:
        config = load_config(args.config)
    else:
        config = get_default_config()
        config.num_developers = args.developers
        config.num_tasks = args.tasks
        config.num_steps = args.steps
    
    visualizer = ABMVisualizer(config)
    visualizer.run()


if __name__ == "__main__":
    main()

