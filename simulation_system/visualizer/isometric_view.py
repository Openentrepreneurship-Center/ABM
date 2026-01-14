"""
이소메트릭 2.5D 시각화 v3
- 완전한 GUI 설정
- 실시간 애니메이션
- 상호작용 시각화
"""

import pygame
import pygame.gfxdraw
import math
import random
import sys
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

sys.path.insert(0, '..')
from simulation_system.core.agent_base import AgentBase, AgentState, AgentType
from simulation_system.core.environment import Environment, Workspace
from simulation_system.core.simulation import Simulation, SimulationConfig
from simulation_system.core.environment import EnvironmentConfig, LayoutType


class Theme:
    """색상 테마"""
    BG = (15, 17, 23)
    BG_PANEL = (22, 25, 35)
    BG_CARD = (30, 34, 48)
    BG_INPUT = (38, 42, 58)
    BG_HOVER = (48, 54, 72)
    
    BORDER = (55, 62, 82)
    BORDER_FOCUS = (99, 120, 255)
    
    TEXT = (235, 238, 245)
    TEXT_SEC = (155, 162, 180)
    TEXT_DIM = (95, 102, 120)
    
    ACCENT = (99, 120, 255)
    SUCCESS = (52, 211, 153)
    WARNING = (251, 191, 36)
    DANGER = (248, 113, 113)
    PURPLE = (167, 139, 250)
    CYAN = (34, 211, 238)
    PINK = (244, 114, 182)
    
    # 상태
    STATE = {
        'IDLE': (100, 149, 237),
        'WORKING': (52, 211, 153),
        'MOVING': (251, 191, 36),
        'INTERACTING': (167, 139, 250),
        'HELPING': (244, 114, 182),
        'WAITING': (148, 163, 184),
        'BLOCKED': (248, 113, 113),
        'RESTING': (34, 211, 238),
    }
    
    FLOOR = [(25, 28, 38), (30, 34, 45)]


class AnimState(Enum):
    """애니메이션 상태"""
    IDLE = "idle"
    WALK = "walk"
    WORK = "work"
    TALK = "talk"
    HELP = "help"
    THINK = "think"


@dataclass
class VisualAgent:
    """시각적 에이전트 상태"""
    id: int
    x: float
    y: float
    target_x: float
    target_y: float
    desk_x: float
    desk_y: float
    
    anim_state: AnimState = AnimState.IDLE
    anim_frame: int = 0
    anim_timer: float = 0
    
    body_bob: float = 0
    arm_angle: float = 0
    head_turn: float = 0
    
    # 상호작용
    talking_to: Optional[int] = None
    speech_bubble: str = ""
    speech_timer: float = 0
    
    # 이동 경로
    path: List[Tuple[float, float]] = field(default_factory=list)
    
    # 이펙트
    particles: List[Dict] = field(default_factory=list)


@dataclass 
class Interaction:
    """상호작용 이벤트"""
    from_id: int
    to_id: int
    type: str  # "help", "talk", "review", "pair"
    progress: float = 0
    duration: float = 60


class IsometricVisualizer:
    """완전한 시뮬레이션 시각화"""
    
    def __init__(self, width: int = 1600, height: int = 900):
        pygame.init()
        pygame.display.set_caption("ABM Simulation System")
        
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        
        # 폰트
        self.fonts = {
            'xs': pygame.font.Font(None, 16),
            'sm': pygame.font.Font(None, 20),
            'md': pygame.font.Font(None, 24),
            'lg': pygame.font.Font(None, 30),
            'xl': pygame.font.Font(None, 38),
            'xxl': pygame.font.Font(None, 48),
        }
        
        # 이소메트릭
        self.iso_scale = 1.2
        self.iso_offset = [width // 2, 180]
        self.tile_size = (80, 40)
        
        # 상태
        self.running = True
        self.simulation: Optional[Simulation] = None
        self.visual_agents: Dict[int, VisualAgent] = {}
        self.interactions: List[Interaction] = []
        
        # UI 상태
        self.active_panel = None  # 'settings'
        self.settings_tab = 0  # 0=General, 1=Agents, 2=Rules, 3=Environment
        self.selected_agent = None
        self.dragging = False
        self.drag_start = (0, 0)
        
        # 설정 상태
        self.config_state = {
            'num_developers': 8,
            'num_senior': 3,
            'num_junior': 4,
            'num_lead': 1,
            'num_qa': 2,
            'num_devops': 1,
            'seed': 42,
            'max_steps': 10000,
            'layout': 'grid',
            'task_rate': 0.1,
            'ai_speed_gain': 0.3,
            'ai_bug_risk': 0.1,
        }
        
        # 입력 필드 포커스
        self.focused_input = None
        self.input_text = ""
        
        # 시간
        self.time = 0
        self.dt = 0
        
        # 초기 시뮬레이션 생성
        self._create_simulation()
    
    def _create_simulation(self):
        """설정에 따라 시뮬레이션 생성"""
        from simulation_system.core.simulation import Simulation, SimulationConfig
        from simulation_system.core.environment import EnvironmentConfig, LayoutType
        
        sim_config = SimulationConfig(
            seed=self.config_state['seed'],
            max_steps=self.config_state['max_steps'],
            agent_counts={
                'developer': self.config_state['num_developers'],
                'senior_developer': self.config_state['num_senior'],
                'junior_developer': self.config_state['num_junior'],
                'team_lead': self.config_state['num_lead'],
                'qa_engineer': self.config_state['num_qa'],
                'devops': self.config_state['num_devops'],
            }
        )
        
        total = sum(sim_config.agent_counts.values())
        env_config = EnvironmentConfig(
            layout=LayoutType.GRID,
            num_desks=max(20, total + 5),
        )
        
        self.simulation = Simulation(sim_config, env_config)
        self._init_visual_agents()
        
        # 초기 태스크
        for _ in range(20):
            self.simulation.environment.create_task()
        
        self.simulation.running = True
        self.simulation.paused = True
    
    def _init_visual_agents(self):
        """시각적 에이전트 초기화"""
        self.visual_agents.clear()
        
        if not self.simulation:
            return
        
        for agent in self.simulation.environment.agents:
            # 책상 위치 계산
            desk_id = agent.id
            desk_x = (desk_id % 5) * 1.2 + 0.5
            desk_y = (desk_id // 5) * 1.2 + 0.5
            
            self.visual_agents[agent.id] = VisualAgent(
                id=agent.id,
                x=desk_x + 0.4,
                y=desk_y + 0.6,
                target_x=desk_x + 0.4,
                target_y=desk_y + 0.6,
                desk_x=desk_x,
                desk_y=desk_y,
            )
    
    def cart_to_iso(self, x: float, y: float, z: float = 0) -> Tuple[int, int]:
        """좌표 변환"""
        iso_x = (x - y) * (self.tile_size[0] / 2) * self.iso_scale
        iso_y = (x + y) * (self.tile_size[1] / 2) * self.iso_scale - z * self.iso_scale
        return (
            int(iso_x + self.iso_offset[0]),
            int(iso_y + self.iso_offset[1])
        )
    
    def update_animations(self):
        """애니메이션 업데이트"""
        if not self.simulation:
            return
        
        for agent in self.simulation.environment.agents:
            if agent.id not in self.visual_agents:
                continue
            
            va = self.visual_agents[agent.id]
            va.anim_timer += self.dt
            
            # 상태에 따른 애니메이션 상태 결정
            if agent.state == AgentState.MOVING:
                va.anim_state = AnimState.WALK
            elif agent.state == AgentState.WORKING:
                va.anim_state = AnimState.WORK
            elif agent.state == AgentState.HELPING:
                va.anim_state = AnimState.HELP
            elif agent.state == AgentState.INTERACTING:
                va.anim_state = AnimState.TALK
            elif agent.state == AgentState.WAITING:
                va.anim_state = AnimState.THINK
            else:
                va.anim_state = AnimState.IDLE
            
            # 애니메이션 적용
            if va.anim_state == AnimState.WALK:
                va.body_bob = math.sin(va.anim_timer * 12) * 3
                va.arm_angle = math.sin(va.anim_timer * 12) * 30
                
            elif va.anim_state == AnimState.WORK:
                # 타이핑 모션
                va.body_bob = math.sin(va.anim_timer * 8) * 1
                va.arm_angle = math.sin(va.anim_timer * 15) * 10
                va.head_turn = math.sin(va.anim_timer * 2) * 5
                
                # 타이핑 파티클
                if random.random() < 0.1:
                    va.particles.append({
                        'x': random.uniform(-15, 15),
                        'y': random.uniform(-40, -30),
                        'vx': random.uniform(-1, 1),
                        'vy': random.uniform(-2, -1),
                        'life': 1.0,
                        'color': Theme.SUCCESS if random.random() > 0.3 else Theme.ACCENT
                    })
                    
            elif va.anim_state == AnimState.TALK:
                va.body_bob = math.sin(va.anim_timer * 6) * 2
                va.head_turn = math.sin(va.anim_timer * 4) * 10
                
                # 말풍선
                if va.speech_timer <= 0 and random.random() < 0.02:
                    bubbles = ["...", "?", "!", "OK", "Hmm", "Yes", "No", "Help?"]
                    va.speech_bubble = random.choice(bubbles)
                    va.speech_timer = 60
                    
            elif va.anim_state == AnimState.HELP:
                va.body_bob = 0
                va.arm_angle = math.sin(va.anim_timer * 3) * 20 + 45
                
            elif va.anim_state == AnimState.THINK:
                va.body_bob = 0
                va.head_turn = math.sin(va.anim_timer * 1.5) * 8
                
                # 생각 파티클 (물음표)
                if random.random() < 0.03:
                    va.particles.append({
                        'x': 0,
                        'y': -50,
                        'vx': 0,
                        'vy': -0.5,
                        'life': 1.0,
                        'type': 'think'
                    })
            else:
                # IDLE - 숨쉬기
                va.body_bob = math.sin(va.anim_timer * 2) * 1
                va.arm_angle *= 0.95
                va.head_turn *= 0.95
            
            # 말풍선 타이머
            if va.speech_timer > 0:
                va.speech_timer -= 1
            
            # 파티클 업데이트
            for p in va.particles[:]:
                p['x'] += p.get('vx', 0)
                p['y'] += p.get('vy', 0)
                p['life'] -= 0.02
                if p['life'] <= 0:
                    va.particles.remove(p)
            
            # 이동
            if va.target_x != va.x or va.target_y != va.y:
                dx = va.target_x - va.x
                dy = va.target_y - va.y
                dist = math.sqrt(dx*dx + dy*dy)
                
                if dist > 0.02:
                    speed = 0.03
                    va.x += (dx / dist) * speed
                    va.y += (dy / dist) * speed
                else:
                    va.x = va.target_x
                    va.y = va.target_y
            
            # 상호작용 시 이동
            if agent.state == AgentState.HELPING and agent.interaction_queue:
                partner_id = agent.interaction_queue[0].get('partner')
                if partner_id in self.visual_agents:
                    partner = self.visual_agents[partner_id]
                    va.target_x = partner.x + 0.3
                    va.target_y = partner.y
            elif agent.state in [AgentState.WORKING, AgentState.IDLE]:
                va.target_x = va.desk_x + 0.4
                va.target_y = va.desk_y + 0.6
    
    def update_interactions(self):
        """상호작용 업데이트"""
        if not self.simulation:
            return
        
        # 새 상호작용 감지
        for agent in self.simulation.environment.agents:
            if agent.state == AgentState.HELPING and agent.interaction_queue:
                partner_id = agent.interaction_queue[0].get('partner')
                
                # 이미 있는지 확인
                exists = any(i.from_id == agent.id and i.to_id == partner_id 
                           for i in self.interactions)
                
                if not exists and partner_id:
                    self.interactions.append(Interaction(
                        from_id=agent.id,
                        to_id=partner_id,
                        type="help"
                    ))
        
        # 상호작용 진행
        for inter in self.interactions[:]:
            inter.progress += 1
            if inter.progress >= inter.duration:
                self.interactions.remove(inter)
    
    def draw_floor(self):
        """바닥 그리기"""
        grid = 8
        for y in range(grid):
            for x in range(grid):
                pts = [
                    self.cart_to_iso(x, y),
                    self.cart_to_iso(x+1, y),
                    self.cart_to_iso(x+1, y+1),
                    self.cart_to_iso(x, y+1),
                ]
                color = Theme.FLOOR[(x+y) % 2]
                pygame.draw.polygon(self.screen, color, pts)
                pygame.draw.polygon(self.screen, (40, 45, 60), pts, 1)
    
    def draw_desk_3d(self, gx: float, gy: float, agent=None):
        """3D 책상"""
        # 치수
        w, d, h = 0.65, 0.35, 14
        leg_h = 10
        
        # 다리
        leg_w = 0.05
        legs = [
            (gx + 0.05, gy + 0.05),
            (gx + w - 0.05, gy + 0.05),
            (gx + 0.05, gy + d - 0.05),
            (gx + w - 0.05, gy + d - 0.05),
        ]
        
        for lx, ly in legs:
            pts = [
                self.cart_to_iso(lx, ly, leg_h),
                self.cart_to_iso(lx + leg_w, ly, leg_h),
                self.cart_to_iso(lx + leg_w, ly, 0),
                self.cart_to_iso(lx, ly, 0),
            ]
            pygame.draw.polygon(self.screen, (35, 38, 50), pts)
        
        # 상판
        top = [
            self.cart_to_iso(gx, gy, h),
            self.cart_to_iso(gx + w, gy, h),
            self.cart_to_iso(gx + w, gy + d, h),
            self.cart_to_iso(gx, gy + d, h),
        ]
        front = [
            self.cart_to_iso(gx, gy + d, h),
            self.cart_to_iso(gx + w, gy + d, h),
            self.cart_to_iso(gx + w, gy + d, h - 3),
            self.cart_to_iso(gx, gy + d, h - 3),
        ]
        side = [
            self.cart_to_iso(gx + w, gy, h),
            self.cart_to_iso(gx + w, gy + d, h),
            self.cart_to_iso(gx + w, gy + d, h - 3),
            self.cart_to_iso(gx + w, gy, h - 3),
        ]
        
        pygame.draw.polygon(self.screen, (45, 50, 65), front)
        pygame.draw.polygon(self.screen, (40, 44, 58), side)
        pygame.draw.polygon(self.screen, (55, 60, 78), top)
        
        # 모니터
        self.draw_monitor_3d(gx + 0.08, gy + 0.03, h, agent)
        
        # 의자
        self.draw_chair_3d(gx + 0.25, gy + d + 0.15)
    
    def draw_monitor_3d(self, x: float, y: float, base_h: float, agent=None):
        """3D 모니터"""
        mw, md, mh = 0.3, 0.02, 8
        
        # 받침대
        stand = [
            self.cart_to_iso(x + 0.12, y, base_h + 2),
            self.cart_to_iso(x + 0.18, y, base_h + 2),
            self.cart_to_iso(x + 0.18, y, base_h),
            self.cart_to_iso(x + 0.12, y, base_h),
        ]
        pygame.draw.polygon(self.screen, (30, 32, 42), stand)
        
        # 프레임
        frame = [
            self.cart_to_iso(x, y, base_h + mh + 2),
            self.cart_to_iso(x + mw, y, base_h + mh + 2),
            self.cart_to_iso(x + mw, y + md, base_h + 2),
            self.cart_to_iso(x, y + md, base_h + 2),
        ]
        pygame.draw.polygon(self.screen, (25, 28, 38), frame)
        
        # 화면
        if agent:
            if agent.state == AgentState.WORKING:
                scr_color = Theme.SUCCESS
            elif agent.stats.get('ai_usage', 0) > 0:
                scr_color = Theme.PURPLE
            else:
                scr_color = (50, 65, 90)
        else:
            scr_color = (35, 40, 55)
        
        screen = [
            self.cart_to_iso(x + 0.02, y, base_h + mh),
            self.cart_to_iso(x + mw - 0.02, y, base_h + mh),
            self.cart_to_iso(x + mw - 0.02, y + md, base_h + 3),
            self.cart_to_iso(x + 0.02, y + md, base_h + 3),
        ]
        pygame.draw.polygon(self.screen, scr_color, screen)
        
        # 화면 글로우
        if agent and agent.state == AgentState.WORKING:
            center = self.cart_to_iso(x + mw/2, y, base_h + mh/2 + 2)
            for r in range(20, 5, -4):
                alpha = int(40 * (1 - r/20))
                surf = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*scr_color, alpha), (r, r), r)
                self.screen.blit(surf, (center[0]-r, center[1]-r))
    
    def draw_chair_3d(self, x: float, y: float):
        """3D 의자"""
        seat_h = 8
        
        # 좌석
        seat = [
            self.cart_to_iso(x, y, seat_h),
            self.cart_to_iso(x + 0.25, y, seat_h),
            self.cart_to_iso(x + 0.25, y + 0.2, seat_h),
            self.cart_to_iso(x, y + 0.2, seat_h),
        ]
        pygame.draw.polygon(self.screen, (50, 55, 70), seat)
        
        # 등받이
        back = [
            self.cart_to_iso(x + 0.02, y + 0.18, seat_h + 12),
            self.cart_to_iso(x + 0.23, y + 0.18, seat_h + 12),
            self.cart_to_iso(x + 0.23, y + 0.2, seat_h),
            self.cart_to_iso(x + 0.02, y + 0.2, seat_h),
        ]
        pygame.draw.polygon(self.screen, (55, 60, 78), back)
    
    def draw_agent_3d(self, va: VisualAgent, agent: AgentBase):
        """3D 캐릭터"""
        pos = self.cart_to_iso(va.x, va.y, 0)
        x, y = pos[0], pos[1] + int(va.body_bob)
        
        state_name = agent.state.name
        color = Theme.STATE.get(state_name, Theme.STATE['IDLE'])
        
        size = agent.visual.size
        
        # 그림자
        shadow = pygame.Surface((30, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 60), (0, 0, 30, 12))
        self.screen.blit(shadow, (x - 15, y + 5))
        
        # 다리
        leg_h = 12 * size
        leg_w = 4 * size
        leg_spacing = 6 * size
        
        # 걷기 애니메이션 시 다리 움직임
        if va.anim_state == AnimState.WALK:
            left_leg_offset = math.sin(va.anim_timer * 12) * 3
            right_leg_offset = -left_leg_offset
        else:
            left_leg_offset = 0
            right_leg_offset = 0
        
        # 왼쪽 다리
        pygame.draw.rect(self.screen, (40, 45, 60),
                        (x - leg_spacing - leg_w/2, y - leg_h + left_leg_offset, leg_w, leg_h))
        # 오른쪽 다리
        pygame.draw.rect(self.screen, (45, 50, 65),
                        (x + leg_spacing - leg_w/2, y - leg_h + right_leg_offset, leg_w, leg_h))
        
        # 몸통
        body_h = 20 * size
        body_w = 16 * size
        body_rect = pygame.Rect(x - body_w/2, y - leg_h - body_h, body_w, body_h)
        pygame.draw.rect(self.screen, color, body_rect, border_radius=3)
        
        # 어두운 부분 (입체감)
        dark_color = tuple(max(0, c - 30) for c in color)
        pygame.draw.rect(self.screen, dark_color,
                        (body_rect.right - 4, body_rect.y, 4, body_h), border_radius=2)
        
        # 팔
        arm_len = 14 * size
        shoulder_y = y - leg_h - body_h + 5
        
        # 팔 각도
        left_arm_angle = math.radians(-va.arm_angle - 10)
        right_arm_angle = math.radians(va.arm_angle - 10)
        
        # 왼팔
        left_arm_end = (
            x - body_w/2 - 3 + math.sin(left_arm_angle) * arm_len,
            shoulder_y + math.cos(left_arm_angle) * arm_len
        )
        pygame.draw.line(self.screen, dark_color,
                        (x - body_w/2 - 2, shoulder_y),
                        left_arm_end, 4)
        
        # 오른팔
        right_arm_end = (
            x + body_w/2 + 3 + math.sin(right_arm_angle) * arm_len,
            shoulder_y + math.cos(right_arm_angle) * arm_len
        )
        pygame.draw.line(self.screen, color,
                        (x + body_w/2 + 2, shoulder_y),
                        right_arm_end, 4)
        
        # 머리
        head_y = y - leg_h - body_h - 12 * size
        head_r = int(10 * size)
        
        # 피부톤
        skin_tones = [(255, 218, 185), (238, 195, 154), (205, 155, 100), (160, 100, 60)]
        skin = skin_tones[agent.id % len(skin_tones)]
        
        # 머리 (약간 회전)
        head_offset = int(va.head_turn * 0.3)
        pygame.draw.circle(self.screen, skin, (x + head_offset, int(head_y)), head_r)
        
        # 헤어
        hair_colors = [(35, 25, 20), (70, 50, 35), (20, 18, 22), (100, 70, 40)]
        hair = hair_colors[agent.id % len(hair_colors)]
        
        hair_rect = pygame.Rect(x - head_r + head_offset, int(head_y) - head_r, head_r * 2, head_r + 2)
        pygame.draw.ellipse(self.screen, hair, hair_rect)
        
        # 눈
        eye_y = int(head_y) - 2
        eye_offset = int(va.head_turn * 0.2)
        pygame.draw.circle(self.screen, (30, 30, 40), (x - 4 + head_offset + eye_offset, eye_y), 2)
        pygame.draw.circle(self.screen, (30, 30, 40), (x + 4 + head_offset + eye_offset, eye_y), 2)
        
        # 상태 표시
        self.draw_status_effect(x, int(head_y) - head_r - 10, va, agent)
        
        # 말풍선
        if va.speech_timer > 0 and va.speech_bubble:
            self.draw_speech_bubble(x, int(head_y) - head_r - 25, va.speech_bubble)
        
        # 파티클
        for p in va.particles:
            px = x + p['x']
            py = y - 30 + p['y']
            alpha = int(255 * p['life'])
            
            if p.get('type') == 'think':
                # 물음표
                text = self.fonts['sm'].render("?", True, (*Theme.WARNING, alpha))
                self.screen.blit(text, (px - 4, py))
            else:
                color = p.get('color', Theme.ACCENT)
                surf = pygame.Surface((6, 6), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*color, alpha), (3, 3), 3)
                self.screen.blit(surf, (px - 3, py - 3))
        
        # 라벨
        label = self.fonts['xs'].render(agent.visual.label, True, Theme.TEXT_DIM)
        self.screen.blit(label, (x - label.get_width()//2, y + 12))
    
    def draw_status_effect(self, x: int, y: int, va: VisualAgent, agent: AgentBase):
        """상태 이펙트"""
        bounce = math.sin(va.anim_timer * 4) * 2
        y = int(y + bounce)
        
        if agent.state == AgentState.WORKING:
            # 회전 기어
            for i in range(4):
                angle = va.anim_timer * 3 + i * math.pi / 2
                px = x + int(math.cos(angle) * 8)
                py = y + int(math.sin(angle) * 5)
                pygame.draw.circle(self.screen, Theme.SUCCESS, (px, py), 2)
                
        elif agent.state == AgentState.HELPING:
            # 하트
            self.draw_heart(x, y, Theme.PINK)
            
        elif agent.state == AgentState.BLOCKED:
            # 느낌표
            pygame.draw.rect(self.screen, Theme.DANGER, (x-2, y-8, 4, 10))
            pygame.draw.circle(self.screen, Theme.DANGER, (x, y+5), 2)
        
        # AI 사용 중
        if agent.stats.get('ai_usage', 0) > 0 and agent.state == AgentState.WORKING:
            # AI 링
            for r in range(18, 6, -4):
                alpha = int(80 * (1 - r/18))
                angle_offset = va.anim_timer * 2
                
                surf = pygame.Surface((r*2+4, r*2+4), pygame.SRCALPHA)
                pygame.draw.arc(surf, (*Theme.PURPLE, alpha),
                              (2, 2, r*2, r*2),
                              angle_offset, angle_offset + math.pi * 1.5, 2)
                self.screen.blit(surf, (x - r - 2, y - r - 12))
    
    def draw_heart(self, x: int, y: int, color):
        """하트 그리기"""
        pts = [(x, y+5), (x-6, y-2), (x-6, y-5), (x-3, y-7),
               (x, y-4), (x+3, y-7), (x+6, y-5), (x+6, y-2)]
        pygame.draw.polygon(self.screen, color, pts)
    
    def draw_speech_bubble(self, x: int, y: int, text: str):
        """말풍선"""
        surf = self.fonts['sm'].render(text, True, Theme.TEXT)
        w, h = surf.get_width() + 12, surf.get_height() + 8
        
        # 배경
        bubble_rect = pygame.Rect(x - w//2, y - h, w, h)
        pygame.draw.rect(self.screen, Theme.BG_CARD, bubble_rect, border_radius=6)
        pygame.draw.rect(self.screen, Theme.BORDER, bubble_rect, 1, border_radius=6)
        
        # 꼬리
        pygame.draw.polygon(self.screen, Theme.BG_CARD, [
            (x - 5, y), (x + 5, y), (x, y + 6)
        ])
        
        # 텍스트
        self.screen.blit(surf, (x - surf.get_width()//2, y - h + 4))
    
    def draw_interaction_lines(self):
        """상호작용 연결선"""
        for inter in self.interactions:
            if inter.from_id not in self.visual_agents or inter.to_id not in self.visual_agents:
                continue
            
            va1 = self.visual_agents[inter.from_id]
            va2 = self.visual_agents[inter.to_id]
            
            p1 = self.cart_to_iso(va1.x, va1.y, 20)
            p2 = self.cart_to_iso(va2.x, va2.y, 20)
            
            # 점선
            progress = inter.progress / inter.duration
            color = Theme.PINK if inter.type == "help" else Theme.PURPLE
            
            # 애니메이션 점선
            dash_len = 8
            total_len = math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)
            
            if total_len > 0:
                dx, dy = (p2[0]-p1[0])/total_len, (p2[1]-p1[1])/total_len
                offset = int(self.time * 50) % (dash_len * 2)
                
                i = offset
                while i < total_len:
                    start = (int(p1[0] + dx * i), int(p1[1] + dy * i))
                    end_i = min(i + dash_len, total_len)
                    end = (int(p1[0] + dx * end_i), int(p1[1] + dy * end_i))
                    pygame.draw.line(self.screen, color, start, end, 2)
                    i += dash_len * 2
    
    def draw_panel_left(self):
        """왼쪽 대시보드"""
        panel = pygame.Rect(15, 15, 250, 400)
        pygame.draw.rect(self.screen, Theme.BG_PANEL, panel, border_radius=12)
        pygame.draw.rect(self.screen, Theme.BORDER, panel, 1, border_radius=12)
        
        x, y = 30, 30
        
        # 타이틀
        title = self.fonts['lg'].render("Dashboard", True, Theme.ACCENT)
        self.screen.blit(title, (x, y))
        y += 40
        
        if self.simulation:
            # 상태
            is_running = not self.simulation.paused
            status = "RUNNING" if is_running else "PAUSED"
            status_color = Theme.SUCCESS if is_running else Theme.WARNING
            
            pygame.draw.circle(self.screen, status_color, (x+6, y+8), 5)
            self.screen.blit(self.fonts['md'].render(status, True, status_color), (x+18, y))
            y += 35
            
            pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x+200, y))
            y += 15
            
            # 메트릭
            metrics = self.simulation.get_metrics()
            items = [
                ("Step", str(metrics.get('step', 0)), Theme.TEXT),
                ("Agents", str(metrics.get('agents', 0)), Theme.TEXT),
                ("Tasks", str(metrics.get('tasks_completed', 0)), Theme.SUCCESS),
                ("AI Usage", str(metrics.get('total_ai_usage', 0)), Theme.PURPLE),
                ("Bugs", str(metrics.get('total_bugs', 0)), Theme.DANGER),
            ]
            
            for label, value, val_color in items:
                self.screen.blit(self.fonts['sm'].render(label, True, Theme.TEXT_SEC), (x, y))
                self.screen.blit(self.fonts['md'].render(value, True, val_color), (x+120, y-2))
                y += 26
            
            y += 10
            pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x+200, y))
            y += 15
            
            # 상태 분포
            self.screen.blit(self.fonts['sm'].render("Agent States", True, Theme.TEXT_SEC), (x, y))
            y += 22
            
            for state, count in metrics.get('state_distribution', {}).items():
                color = Theme.STATE.get(state, Theme.TEXT_DIM)
                pygame.draw.circle(self.screen, color, (x+6, y+6), 5)
                self.screen.blit(self.fonts['xs'].render(f"{state}: {count}", True, Theme.TEXT_SEC), (x+18, y))
                y += 18
    
    def draw_panel_right(self):
        """오른쪽 컨트롤"""
        panel = pygame.Rect(self.width - 220, 15, 205, 280)
        pygame.draw.rect(self.screen, Theme.BG_PANEL, panel, border_radius=12)
        pygame.draw.rect(self.screen, Theme.BORDER, panel, 1, border_radius=12)
        
        x, y = self.width - 205, 30
        
        title = self.fonts['lg'].render("Controls", True, Theme.ACCENT)
        self.screen.blit(title, (x, y))
        y += 45
        
        # 버튼
        buttons = [
            ("play_pause", "Play" if (self.simulation and self.simulation.paused) else "Pause", Theme.SUCCESS),
            ("reset", "Reset", Theme.WARNING),
            ("settings", "Settings", Theme.ACCENT),
        ]
        
        for btn_id, label, color in buttons:
            btn_rect = pygame.Rect(x, y, 175, 38)
            
            mouse = pygame.mouse.get_pos()
            hovered = btn_rect.collidepoint(mouse)
            bg = Theme.BG_HOVER if hovered else Theme.BG_INPUT
            
            pygame.draw.rect(self.screen, bg, btn_rect, border_radius=8)
            pygame.draw.rect(self.screen, color, btn_rect, 2, border_radius=8)
            
            text = self.fonts['sm'].render(label, True, color)
            self.screen.blit(text, (btn_rect.centerx - text.get_width()//2,
                                   btn_rect.centery - text.get_height()//2))
            
            if not hasattr(self, '_buttons'):
                self._buttons = {}
            self._buttons[btn_id] = btn_rect
            
            y += 48
        
        # 단축키
        y += 15
        pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x+175, y))
        y += 12
        
        shortcuts = ["SPACE: Play/Pause", "R: Reset", "S: Settings", "ESC: Close/Exit"]
        for s in shortcuts:
            self.screen.blit(self.fonts['xs'].render(s, True, Theme.TEXT_DIM), (x, y))
            y += 16
    
    def draw_settings_panel(self):
        """통합 설정 패널"""
        if self.active_panel != 'settings':
            return
        
        # 오버레이
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        # 패널
        pw, ph = 700, 600
        px, py = (self.width - pw)//2, (self.height - ph)//2
        panel = pygame.Rect(px, py, pw, ph)
        
        pygame.draw.rect(self.screen, Theme.BG_PANEL, panel, border_radius=16)
        pygame.draw.rect(self.screen, Theme.ACCENT, panel, 2, border_radius=16)
        
        # 헤더
        pygame.draw.rect(self.screen, Theme.BG_CARD, (px, py, pw, 50),
                        border_top_left_radius=16, border_top_right_radius=16)
        self.screen.blit(self.fonts['xl'].render("Settings", True, Theme.ACCENT),
                        (px + 25, py + 10))
        
        # 닫기
        close_btn = pygame.Rect(px + pw - 45, py + 10, 35, 35)
        pygame.draw.rect(self.screen, Theme.BG_HOVER, close_btn, border_radius=8)
        self.screen.blit(self.fonts['lg'].render("X", True, Theme.DANGER),
                        (close_btn.centerx - 6, close_btn.centery - 10))
        self._buttons['close_settings'] = close_btn
        
        # 탭
        tabs = ["General", "Agents", "Rules", "Environment"]
        tab_colors = [Theme.ACCENT, Theme.PURPLE, Theme.CYAN, Theme.SUCCESS]
        tab_w = 160
        tab_y = py + 60
        
        for i, (tab_name, tab_color) in enumerate(zip(tabs, tab_colors)):
            tab_rect = pygame.Rect(px + 20 + i * (tab_w + 5), tab_y, tab_w, 36)
            
            is_active = self.settings_tab == i
            bg = tab_color if is_active else Theme.BG_INPUT
            
            pygame.draw.rect(self.screen, bg, tab_rect, border_radius=8)
            if not is_active:
                pygame.draw.rect(self.screen, Theme.BORDER, tab_rect, 1, border_radius=8)
            
            text_color = Theme.BG if is_active else Theme.TEXT_SEC
            text = self.fonts['md'].render(tab_name, True, text_color)
            self.screen.blit(text, (tab_rect.centerx - text.get_width()//2,
                                   tab_rect.centery - text.get_height()//2))
            
            self._buttons[f'tab_{i}'] = tab_rect
        
        # 콘텐츠 영역
        content_y = tab_y + 50
        content_rect = pygame.Rect(px + 20, content_y, pw - 40, ph - 140)
        pygame.draw.rect(self.screen, Theme.BG_CARD, content_rect, border_radius=10)
        
        # 탭별 콘텐츠
        if self.settings_tab == 0:
            self._draw_general_tab(content_rect)
        elif self.settings_tab == 1:
            self._draw_agents_tab(content_rect)
        elif self.settings_tab == 2:
            self._draw_rules_tab(content_rect)
        elif self.settings_tab == 3:
            self._draw_env_tab(content_rect)
        
        # 하단 버튼
        btn_y = py + ph - 60
        
        apply_btn = pygame.Rect(px + pw//2 - 170, btn_y, 160, 42)
        pygame.draw.rect(self.screen, Theme.SUCCESS, apply_btn, border_radius=8)
        apply_text = self.fonts['md'].render("Apply & Restart", True, Theme.BG)
        self.screen.blit(apply_text, (apply_btn.centerx - apply_text.get_width()//2,
                                     apply_btn.centery - apply_text.get_height()//2))
        self._buttons['apply_settings'] = apply_btn
        
        cancel_btn = pygame.Rect(px + pw//2 + 10, btn_y, 160, 42)
        pygame.draw.rect(self.screen, Theme.BG_INPUT, cancel_btn, border_radius=8)
        pygame.draw.rect(self.screen, Theme.BORDER, cancel_btn, 2, border_radius=8)
        cancel_text = self.fonts['md'].render("Cancel", True, Theme.TEXT)
        self.screen.blit(cancel_text, (cancel_btn.centerx - cancel_text.get_width()//2,
                                      cancel_btn.centery - cancel_text.get_height()//2))
        self._buttons['cancel_settings'] = cancel_btn
    
    def _draw_general_tab(self, rect: pygame.Rect):
        """General 탭"""
        x, y = rect.x + 25, rect.y + 20
        
        self.screen.blit(self.fonts['md'].render("Simulation Settings", True, Theme.TEXT), (x, y))
        y += 35
        
        fields = [
            ('seed', 'Random Seed', self.config_state['seed']),
            ('max_steps', 'Max Steps', self.config_state['max_steps']),
        ]
        
        for field_id, label, value in fields:
            self.screen.blit(self.fonts['sm'].render(label, True, Theme.TEXT_SEC), (x, y + 6))
            
            input_rect = pygame.Rect(x + 180, y, 120, 32)
            focused = self.focused_input == field_id
            
            bg = Theme.BG_HOVER if focused else Theme.BG_INPUT
            border = Theme.BORDER_FOCUS if focused else Theme.BORDER
            
            pygame.draw.rect(self.screen, bg, input_rect, border_radius=6)
            pygame.draw.rect(self.screen, border, input_rect, 2, border_radius=6)
            
            display_val = self.input_text if focused else str(value)
            val_surf = self.fonts['md'].render(display_val, True, Theme.TEXT)
            self.screen.blit(val_surf, (input_rect.x + 12, input_rect.y + 6))
            
            if not hasattr(self, '_inputs'):
                self._inputs = {}
            self._inputs[field_id] = input_rect
            
            y += 45
        
        y += 20
        pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x + rect.width - 50, y))
        y += 20
        
        # 통계
        self.screen.blit(self.fonts['md'].render("Current Statistics", True, Theme.TEXT), (x, y))
        y += 30
        
        if self.simulation:
            metrics = self.simulation.get_metrics()
            stats = [
                ("Current Step", str(metrics.get('step', 0))),
                ("Total Agents", str(metrics.get('agents', 0))),
                ("Tasks Completed", str(metrics.get('tasks_completed', 0))),
                ("AI Usage", str(metrics.get('total_ai_usage', 0))),
            ]
            
            for label, val in stats:
                self.screen.blit(self.fonts['sm'].render(label, True, Theme.TEXT_SEC), (x, y))
                self.screen.blit(self.fonts['sm'].render(val, True, Theme.ACCENT), (x + 180, y))
                y += 25
    
    def _draw_agents_tab(self, rect: pygame.Rect):
        """Agents 탭"""
        x, y = rect.x + 25, rect.y + 20
        
        self.screen.blit(self.fonts['md'].render("Agent Configuration", True, Theme.TEXT), (x, y))
        y += 10
        
        self.screen.blit(self.fonts['xs'].render("Adjust counts and click Apply to restart simulation", 
                        True, Theme.TEXT_DIM), (x, y))
        y += 30
        
        fields = [
            ('num_developers', 'Developers', self.config_state['num_developers'], Theme.STATE['WORKING']),
            ('num_senior', 'Senior Developers', self.config_state['num_senior'], Theme.SUCCESS),
            ('num_junior', 'Junior Developers', self.config_state['num_junior'], Theme.WARNING),
            ('num_lead', 'Team Leads', self.config_state['num_lead'], Theme.PURPLE),
            ('num_qa', 'QA Engineers', self.config_state['num_qa'], Theme.DANGER),
            ('num_devops', 'DevOps Engineers', self.config_state['num_devops'], Theme.CYAN),
        ]
        
        for field_id, label, value, color in fields:
            # 색상 인디케이터
            pygame.draw.circle(self.screen, color, (x + 8, y + 14), 6)
            
            self.screen.blit(self.fonts['sm'].render(label, True, Theme.TEXT), (x + 25, y + 6))
            
            # 값 표시
            val_rect = pygame.Rect(x + 280, y, 60, 28)
            pygame.draw.rect(self.screen, Theme.BG_INPUT, val_rect, border_radius=4)
            val_text = self.fonts['md'].render(str(value), True, Theme.TEXT)
            self.screen.blit(val_text, (val_rect.centerx - val_text.get_width()//2, val_rect.y + 4))
            
            # +/- 버튼
            minus_btn = pygame.Rect(x + 350, y, 30, 28)
            plus_btn = pygame.Rect(x + 385, y, 30, 28)
            
            for btn, text, btn_color in [(minus_btn, "-", Theme.DANGER), (plus_btn, "+", Theme.SUCCESS)]:
                pygame.draw.rect(self.screen, btn_color, btn, border_radius=4)
                t = self.fonts['md'].render(text, True, Theme.TEXT)
                self.screen.blit(t, (btn.centerx - t.get_width()//2, btn.centery - t.get_height()//2 - 1))
            
            self._buttons[f'{field_id}_minus'] = minus_btn
            self._buttons[f'{field_id}_plus'] = plus_btn
            
            y += 40
        
        # 총계
        y += 15
        total = sum(self.config_state[f] for f in ['num_developers', 'num_senior', 'num_junior', 
                                                   'num_lead', 'num_qa', 'num_devops'])
        pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x + 420, y))
        y += 15
        self.screen.blit(self.fonts['md'].render(f"Total Agents: {total}", True, Theme.ACCENT), (x, y))
    
    def _draw_rules_tab(self, rect: pygame.Rect):
        """Rules 탭"""
        x, y = rect.x + 25, rect.y + 20
        
        self.screen.blit(self.fonts['md'].render("Rule Configuration", True, Theme.TEXT), (x, y))
        y += 10
        self.screen.blit(self.fonts['xs'].render("Toggle rules on/off - changes apply immediately", 
                        True, Theme.TEXT_DIM), (x, y))
        y += 30
        
        if self.simulation:
            rules = self.simulation.get_available_rules()
            
            for rule in rules[:8]:
                row_rect = pygame.Rect(x, y, rect.width - 50, 42)
                
                mouse = pygame.mouse.get_pos()
                hovered = row_rect.collidepoint(mouse)
                bg = Theme.BG_HOVER if hovered else Theme.BG_INPUT
                pygame.draw.rect(self.screen, bg, row_rect, border_radius=6)
                
                # 토글
                toggle_rect = pygame.Rect(row_rect.right - 55, row_rect.y + 8, 46, 26)
                enabled = rule.get('enabled', False)
                
                toggle_bg = Theme.SUCCESS if enabled else Theme.BG_CARD
                pygame.draw.rect(self.screen, toggle_bg, toggle_rect, border_radius=13)
                if not enabled:
                    pygame.draw.rect(self.screen, Theme.BORDER, toggle_rect, 2, border_radius=13)
                
                knob_x = toggle_rect.right - 14 if enabled else toggle_rect.x + 6
                pygame.draw.circle(self.screen, Theme.TEXT, (knob_x, toggle_rect.centery), 9)
                
                self._buttons[f'rule_{rule["name"]}'] = toggle_rect
                
                # 라벨
                name = rule['name'].replace('_', ' ').title()
                self.screen.blit(self.fonts['sm'].render(name, True, Theme.TEXT), (row_rect.x + 12, row_rect.y + 5))
                
                # 카테고리
                cat = f"[{rule.get('category', '')}]"
                self.screen.blit(self.fonts['xs'].render(cat, True, Theme.CYAN), (row_rect.x + 12, row_rect.y + 24))
                
                y += 48
    
    def _draw_env_tab(self, rect: pygame.Rect):
        """Environment 탭"""
        x, y = rect.x + 25, rect.y + 20
        
        self.screen.blit(self.fonts['md'].render("Environment Settings", True, Theme.TEXT), (x, y))
        y += 35
        
        # 레이아웃 선택
        self.screen.blit(self.fonts['sm'].render("Layout Type", True, Theme.TEXT_SEC), (x, y))
        y += 30
        
        layouts = [("Grid", "grid"), ("Cluster", "cluster"), ("Organic", "organic")]
        
        for label, value in layouts:
            opt_rect = pygame.Rect(x, y, 180, 32)
            selected = self.config_state.get('layout') == value
            
            bg = Theme.SUCCESS if selected else Theme.BG_INPUT
            pygame.draw.rect(self.screen, bg, opt_rect, border_radius=6)
            if not selected:
                pygame.draw.rect(self.screen, Theme.BORDER, opt_rect, 1, border_radius=6)
            
            text_color = Theme.BG if selected else Theme.TEXT
            text = self.fonts['sm'].render(label, True, text_color)
            self.screen.blit(text, (opt_rect.centerx - text.get_width()//2,
                                   opt_rect.centery - text.get_height()//2))
            
            self._buttons[f'layout_{value}'] = opt_rect
            y += 40
        
        y += 20
        pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x + rect.width - 50, y))
        y += 25
        
        # AI 설정
        self.screen.blit(self.fonts['md'].render("AI Settings", True, Theme.TEXT), (x, y))
        y += 35
        
        ai_fields = [
            ('ai_speed_gain', 'AI Speed Gain', self.config_state.get('ai_speed_gain', 0.3)),
            ('ai_bug_risk', 'AI Bug Risk', self.config_state.get('ai_bug_risk', 0.1)),
        ]
        
        for field_id, label, value in ai_fields:
            self.screen.blit(self.fonts['sm'].render(label, True, Theme.TEXT_SEC), (x, y + 4))
            
            # 슬라이더 배경
            slider_rect = pygame.Rect(x + 180, y, 200, 24)
            pygame.draw.rect(self.screen, Theme.BG_INPUT, slider_rect, border_radius=4)
            
            # 슬라이더 값
            fill_w = int(200 * value)
            pygame.draw.rect(self.screen, Theme.PURPLE, 
                           (slider_rect.x, slider_rect.y, fill_w, 24), border_radius=4)
            
            # 값 표시
            val_text = self.fonts['sm'].render(f"{value:.0%}", True, Theme.TEXT)
            self.screen.blit(val_text, (slider_rect.right + 15, y + 3))
            
            self._buttons[f'{field_id}_slider'] = slider_rect
            y += 40
    
    def draw_legend(self):
        """하단 범례"""
        legend = pygame.Rect(15, self.height - 50, self.width - 30, 40)
        pygame.draw.rect(self.screen, Theme.BG_PANEL, legend, border_radius=8)
        
        states = [
            ("Idle", Theme.STATE['IDLE']),
            ("Working", Theme.STATE['WORKING']),
            ("Moving", Theme.STATE['MOVING']),
            ("Helping", Theme.STATE['HELPING']),
            ("Waiting", Theme.STATE['WAITING']),
            ("Blocked", Theme.STATE['BLOCKED']),
        ]
        
        x = 35
        for name, color in states:
            pygame.draw.circle(self.screen, color, (x, self.height - 30), 6)
            text = self.fonts['xs'].render(name, True, Theme.TEXT_SEC)
            self.screen.blit(text, (x + 12, self.height - 36))
            x += 100
    
    def handle_events(self):
        """이벤트 처리"""
        self._buttons = getattr(self, '_buttons', {})
        self._inputs = getattr(self, '_inputs', {})
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.VIDEORESIZE:
                self.width, self.height = event.size
                self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
                self.iso_offset[0] = self.width // 2
                
            elif event.type == pygame.KEYDOWN:
                if self.focused_input:
                    if event.key == pygame.K_RETURN:
                        # 입력 확정
                        try:
                            self.config_state[self.focused_input] = int(self.input_text)
                        except:
                            pass
                        self.focused_input = None
                        self.input_text = ""
                    elif event.key == pygame.K_BACKSPACE:
                        self.input_text = self.input_text[:-1]
                    elif event.key == pygame.K_ESCAPE:
                        self.focused_input = None
                        self.input_text = ""
                    elif event.unicode.isdigit():
                        self.input_text += event.unicode
                else:
                    if event.key == pygame.K_ESCAPE:
                        if self.active_panel:
                            self.active_panel = None
                        else:
                            self.running = False
                    elif event.key == pygame.K_SPACE:
                        if self.simulation:
                            if self.simulation.paused:
                                self.simulation.resume()
                            else:
                                self.simulation.pause()
                    elif event.key == pygame.K_r:
                        if self.simulation:
                            self.simulation.reset()
                            self._init_visual_agents()
                    elif event.key == pygame.K_s:
                        self.active_panel = 'settings'
                    elif event.key == pygame.K_EQUALS:
                        self.iso_scale = min(2.0, self.iso_scale + 0.1)
                    elif event.key == pygame.K_MINUS:
                        self.iso_scale = max(0.5, self.iso_scale - 0.1)
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.handle_click(event.pos)
                elif event.button == 2:
                    self.dragging = True
                    self.drag_start = event.pos
                    
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 2:
                    self.dragging = False
                    
            elif event.type == pygame.MOUSEMOTION:
                if self.dragging:
                    dx = event.pos[0] - self.drag_start[0]
                    dy = event.pos[1] - self.drag_start[1]
                    self.iso_offset[0] += dx
                    self.iso_offset[1] += dy
                    self.drag_start = event.pos
                    
            elif event.type == pygame.MOUSEWHEEL:
                self.iso_scale = max(0.4, min(2.5, self.iso_scale + event.y * 0.1))
    
    def handle_click(self, pos):
        """클릭 처리"""
        # 입력 필드 클릭
        for field_id, rect in self._inputs.items():
            if rect.collidepoint(pos):
                self.focused_input = field_id
                self.input_text = str(self.config_state.get(field_id, ''))
                return
        
        # 버튼 클릭
        for btn_id, rect in self._buttons.items():
            if rect.collidepoint(pos):
                self.handle_button(btn_id)
                return
        
        # 입력 포커스 해제
        self.focused_input = None
    
    def handle_button(self, btn_id: str):
        """버튼 처리"""
        if btn_id == 'play_pause':
            if self.simulation:
                if self.simulation.paused:
                    self.simulation.resume()
                else:
                    self.simulation.pause()
                    
        elif btn_id == 'reset':
            if self.simulation:
                self.simulation.reset()
                self._init_visual_agents()
                
        elif btn_id == 'settings':
            self.active_panel = 'settings'
            
        elif btn_id == 'close_settings' or btn_id == 'cancel_settings':
            self.active_panel = None
            
        elif btn_id.startswith('tab_'):
            self.settings_tab = int(btn_id[4:])
            
        elif btn_id == 'apply_settings':
            self._create_simulation()
            self.active_panel = None
            
        elif btn_id.endswith('_plus') or btn_id.endswith('_minus'):
            parts = btn_id.rsplit('_', 1)
            field = parts[0]
            delta = 1 if parts[1] == 'plus' else -1
            
            if field in self.config_state:
                self.config_state[field] = max(0, self.config_state[field] + delta)
                                
        elif btn_id.startswith('rule_'):
            rule_name = btn_id[5:]
            if self.simulation:
                self.simulation.toggle_rule(rule_name)
                
        elif btn_id.startswith('layout_'):
            layout = btn_id[7:]
            self.config_state['layout'] = layout
    
    def update(self):
        """업데이트"""
        self.dt = self.clock.get_time() / 1000.0
        self.time += self.dt
        
        if self.simulation and not self.simulation.paused:
            self.simulation.step()
        
        self.update_animations()
        self.update_interactions()
    
    def draw(self):
        """그리기"""
        self.screen.fill(Theme.BG)
        
        # 바닥
        self.draw_floor()
        
        # 상호작용 라인
        self.draw_interaction_lines()
        
        # 정렬된 객체들
        if self.simulation:
            # 책상과 에이전트를 Y 좌표로 정렬
            items = []
            
            for ws in self.simulation.environment.workspaces:
                if ws.ws_type == 'desk':
                    gx = (ws.id % 5) * 1.2 + 0.5
                    gy = (ws.id // 5) * 1.2 + 0.5
                    
                    agent = None
                    if ws.occupants:
                        agent = self.simulation.environment.get_agent(ws.occupants[0])
                    
                    items.append(('desk', gy, gx, gy, agent))
            
            for agent in self.simulation.environment.agents:
                if agent.id in self.visual_agents:
                    va = self.visual_agents[agent.id]
                    items.append(('agent', va.y, va, agent, None))
            
            # Y 기준 정렬
            items.sort(key=lambda x: x[1])
            
            for item in items:
                if item[0] == 'desk':
                    self.draw_desk_3d(item[2], item[3], item[4])
                elif item[0] == 'agent':
                    self.draw_agent_3d(item[2], item[3])
        
        # UI
        self.draw_panel_left()
        self.draw_panel_right()
        self.draw_legend()
        
        # 모달
        self.draw_settings_panel()
        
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
    visualizer = IsometricVisualizer(1600, 900)
    visualizer.run()


if __name__ == "__main__":
    main()
