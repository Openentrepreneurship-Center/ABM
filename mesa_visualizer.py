"""
Mesa 기반 ABM 시뮬레이션의 PyGame 시각화
- sim/ 폴더의 Mesa 모델 사용
- PyGame으로 이소메트릭 2.5D 시각화
"""

import pygame
import pygame.gfxdraw
import math
import random
import sys
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field

# Mesa 기반 시뮬레이션 임포트
from sim.model import ProjectModel
from sim.config import get_default_config, SimulationConfig
from sim.agents import DeveloperAgent, DeveloperState
from sim.tasks import TaskState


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
    
    # 개발자 상태별 색상
    STATE = {
        'idle': (100, 149, 237),
        'working': (52, 211, 153),
        'reviewing': (251, 191, 36),
        'helping': (244, 114, 182),
        'waiting_review': (167, 139, 250),
        'blocked': (248, 113, 113),
        'resolving_conflict': (248, 113, 113),
    }
    
    FLOOR = [(25, 28, 38), (30, 34, 45)]


@dataclass
class VisualDev:
    """시각적 개발자 상태"""
    id: int
    x: float
    y: float
    target_x: float
    target_y: float
    desk_x: float
    desk_y: float
    
    anim_timer: float = 0
    body_bob: float = 0
    arm_angle: float = 0
    
    particles: List[Dict] = field(default_factory=list)
    speech_bubble: str = ""
    speech_timer: float = 0


class MesaVisualizer:
    """Mesa 모델용 PyGame 시각화"""
    
    def __init__(self, width: int = 1600, height: int = 900):
        pygame.init()
        pygame.display.set_caption("Mesa ABM Simulation - PyGame Visualizer")
        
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
        }
        
        # 이소메트릭 설정
        self.iso_scale = 1.2
        self.iso_offset = [width // 2, 180]
        self.tile_size = (80, 40)
        
        # 상태
        self.running = True
        self.paused = True
        self.speed = 1
        
        # Mesa 모델
        self.config: SimulationConfig = None
        self.model: ProjectModel = None
        self.visual_devs: Dict[int, VisualDev] = {}
        
        # UI
        self.active_panel = None
        self.settings_tab = 0
        self._buttons = {}
        self._inputs = {}
        self.focused_input = None
        self.input_text = ""
        
        # 설정 상태
        self.config_state = {
            'num_developers': 20,
            'num_tasks': 100,
            'seed': 42,
            'ai_speed_gain': 0.25,
            'ai_bug_risk': 1.2,
        }
        
        # 카메라
        self.dragging = False
        self.drag_start = (0, 0)
        
        # 시간
        self.time = 0
        self.dt = 0
        
        # 초기화
        self._create_model()
    
    def _create_model(self):
        """Mesa 모델 생성"""
        self.config = get_default_config()
        self.config.num_developers = self.config_state['num_developers']
        self.config.num_tasks = self.config_state['num_tasks']
        self.config.seed = self.config_state['seed']
        self.config.ai_effects.speed_gain = self.config_state['ai_speed_gain']
        self.config.ai_effects.bug_risk_multiplier = self.config_state['ai_bug_risk']
        
        self.model = ProjectModel(self.config)
        self._init_visual_devs()
    
    def _init_visual_devs(self):
        """시각적 개발자 초기화"""
        self.visual_devs.clear()
        
        cols = 5
        for dev in self.model.developers:
            idx = dev.developer_id
            desk_x = (idx % cols) * 1.3 + 0.5
            desk_y = (idx // cols) * 1.3 + 0.5
            
            self.visual_devs[dev.developer_id] = VisualDev(
                id=dev.developer_id,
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
        for dev in self.model.developers:
            if dev.developer_id not in self.visual_devs:
                continue
            
            vd = self.visual_devs[dev.developer_id]
            vd.anim_timer += self.dt
            
            state = dev.state.value
            
            # 애니메이션 적용
            if state == 'working':
                vd.body_bob = math.sin(vd.anim_timer * 8) * 1
                vd.arm_angle = math.sin(vd.anim_timer * 15) * 10
                
                # 타이핑 파티클
                if random.random() < 0.08:
                    vd.particles.append({
                        'x': random.uniform(-12, 12),
                        'y': random.uniform(-35, -25),
                        'vy': random.uniform(-1.5, -0.8),
                        'life': 1.0,
                        'color': Theme.SUCCESS
                    })
                    
            elif state == 'reviewing':
                vd.body_bob = 0
                vd.arm_angle = math.sin(vd.anim_timer * 3) * 5
                
            elif state == 'helping':
                vd.body_bob = math.sin(vd.anim_timer * 4) * 2
                vd.arm_angle = 30 + math.sin(vd.anim_timer * 3) * 15
                
                # 말풍선
                if vd.speech_timer <= 0 and random.random() < 0.03:
                    vd.speech_bubble = random.choice(["Let me help!", "Try this...", "Here!"])
                    vd.speech_timer = 90
                    
            elif state == 'waiting_review':
                vd.body_bob = 0
                vd.arm_angle *= 0.95
                
                if random.random() < 0.02:
                    vd.particles.append({
                        'x': 0, 'y': -45,
                        'vy': -0.4,
                        'life': 1.0,
                        'type': 'think'
                    })
            else:
                vd.body_bob = math.sin(vd.anim_timer * 2) * 1
                vd.arm_angle *= 0.95
            
            # 말풍선 타이머
            if vd.speech_timer > 0:
                vd.speech_timer -= 1
            
            # 파티클 업데이트
            for p in vd.particles[:]:
                p['y'] += p.get('vy', 0)
                p['life'] -= 0.02
                if p['life'] <= 0:
                    vd.particles.remove(p)
            
            # 위치 업데이트
            vd.target_x = vd.desk_x + 0.4
            vd.target_y = vd.desk_y + 0.6
            
            dx = vd.target_x - vd.x
            dy = vd.target_y - vd.y
            vd.x += dx * 0.1
            vd.y += dy * 0.1
    
    def draw_floor(self):
        """바닥"""
        rows = (self.config.num_developers + 4) // 5 + 2
        cols = 7
        
        for y in range(rows):
            for x in range(cols):
                pts = [
                    self.cart_to_iso(x, y),
                    self.cart_to_iso(x+1, y),
                    self.cart_to_iso(x+1, y+1),
                    self.cart_to_iso(x, y+1),
                ]
                color = Theme.FLOOR[(x+y) % 2]
                pygame.draw.polygon(self.screen, color, pts)
                pygame.draw.polygon(self.screen, (40, 45, 60), pts, 1)
    
    def draw_desk(self, gx: float, gy: float, dev: DeveloperAgent = None):
        """책상"""
        w, d, h = 0.7, 0.4, 14
        
        # 다리
        for lx, ly in [(gx+0.05, gy+0.05), (gx+w-0.05, gy+0.05), 
                       (gx+0.05, gy+d-0.05), (gx+w-0.05, gy+d-0.05)]:
            pts = [
                self.cart_to_iso(lx, ly, 10),
                self.cart_to_iso(lx+0.05, ly, 10),
                self.cart_to_iso(lx+0.05, ly, 0),
                self.cart_to_iso(lx, ly, 0),
            ]
            pygame.draw.polygon(self.screen, (35, 38, 50), pts)
        
        # 상판
        top = [self.cart_to_iso(gx, gy, h), self.cart_to_iso(gx+w, gy, h),
               self.cart_to_iso(gx+w, gy+d, h), self.cart_to_iso(gx, gy+d, h)]
        front = [self.cart_to_iso(gx, gy+d, h), self.cart_to_iso(gx+w, gy+d, h),
                 self.cart_to_iso(gx+w, gy+d, h-3), self.cart_to_iso(gx, gy+d, h-3)]
        side = [self.cart_to_iso(gx+w, gy, h), self.cart_to_iso(gx+w, gy+d, h),
                self.cart_to_iso(gx+w, gy+d, h-3), self.cart_to_iso(gx+w, gy, h-3)]
        
        pygame.draw.polygon(self.screen, (45, 50, 65), front)
        pygame.draw.polygon(self.screen, (40, 44, 58), side)
        pygame.draw.polygon(self.screen, (55, 60, 78), top)
        
        # 모니터
        self.draw_monitor(gx + 0.1, gy + 0.05, h, dev)
    
    def draw_monitor(self, x: float, y: float, base_h: float, dev: DeveloperAgent = None):
        """모니터"""
        mw, md, mh = 0.32, 0.02, 9
        
        # 받침대
        stand = [self.cart_to_iso(x+0.13, y, base_h+2), self.cart_to_iso(x+0.19, y, base_h+2),
                 self.cart_to_iso(x+0.19, y, base_h), self.cart_to_iso(x+0.13, y, base_h)]
        pygame.draw.polygon(self.screen, (30, 32, 42), stand)
        
        # 프레임
        frame = [self.cart_to_iso(x, y, base_h+mh+2), self.cart_to_iso(x+mw, y, base_h+mh+2),
                 self.cart_to_iso(x+mw, y+md, base_h+2), self.cart_to_iso(x, y+md, base_h+2)]
        pygame.draw.polygon(self.screen, (25, 28, 38), frame)
        
        # 화면 색상
        if dev:
            state = dev.state.value
            if state == 'working':
                scr_color = Theme.SUCCESS
            elif dev.ai_usage_count > 0:
                scr_color = Theme.PURPLE
            elif state == 'reviewing':
                scr_color = Theme.WARNING
            else:
                scr_color = (50, 65, 90)
        else:
            scr_color = (35, 40, 55)
        
        screen = [self.cart_to_iso(x+0.02, y, base_h+mh), self.cart_to_iso(x+mw-0.02, y, base_h+mh),
                  self.cart_to_iso(x+mw-0.02, y+md, base_h+3), self.cart_to_iso(x+0.02, y+md, base_h+3)]
        pygame.draw.polygon(self.screen, scr_color, screen)
        
        # 글로우
        if dev and dev.state.value == 'working':
            center = self.cart_to_iso(x + mw/2, y, base_h + mh/2 + 2)
            for r in range(18, 5, -4):
                alpha = int(35 * (1 - r/18))
                surf = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*scr_color, alpha), (r, r), r)
                self.screen.blit(surf, (center[0]-r, center[1]-r))
    
    def draw_developer(self, dev: DeveloperAgent, vd: VisualDev):
        """개발자 캐릭터"""
        pos = self.cart_to_iso(vd.x, vd.y, 0)
        x, y = pos[0], pos[1] + int(vd.body_bob)
        
        state = dev.state.value
        color = Theme.STATE.get(state, Theme.STATE['idle'])
        
        # 그림자
        pygame.draw.ellipse(self.screen, (10, 10, 15), (x-12, y+6, 24, 10))
        
        # 다리
        leg_h = 12
        left_off = math.sin(vd.anim_timer * 10) * 2 if state == 'working' else 0
        pygame.draw.rect(self.screen, (40, 45, 60), (x-7, y-leg_h+left_off, 5, leg_h))
        pygame.draw.rect(self.screen, (45, 50, 65), (x+2, y-leg_h-left_off, 5, leg_h))
        
        # 몸통
        body_h = 20
        body_rect = pygame.Rect(x-8, y-leg_h-body_h, 16, body_h)
        pygame.draw.rect(self.screen, color, body_rect, border_radius=3)
        
        # 팔
        shoulder_y = y - leg_h - body_h + 5
        arm_len = 12
        
        left_angle = math.radians(-vd.arm_angle - 10)
        right_angle = math.radians(vd.arm_angle - 10)
        
        dark_color = tuple(max(0, c - 30) for c in color)
        
        left_end = (x - 10 + math.sin(left_angle) * arm_len, shoulder_y + math.cos(left_angle) * arm_len)
        pygame.draw.line(self.screen, dark_color, (x - 9, shoulder_y), left_end, 4)
        
        right_end = (x + 10 + math.sin(right_angle) * arm_len, shoulder_y + math.cos(right_angle) * arm_len)
        pygame.draw.line(self.screen, color, (x + 9, shoulder_y), right_end, 4)
        
        # 머리
        head_y = y - leg_h - body_h - 10
        head_r = 9
        
        skin_tones = [(255, 218, 185), (238, 195, 154), (205, 155, 100), (160, 100, 60)]
        skin = skin_tones[dev.developer_id % len(skin_tones)]
        pygame.draw.circle(self.screen, skin, (x, int(head_y)), head_r)
        
        # 헤어
        hair_colors = [(35, 25, 20), (70, 50, 35), (20, 18, 22), (100, 70, 40)]
        hair = hair_colors[dev.developer_id % len(hair_colors)]
        pygame.draw.ellipse(self.screen, hair, (x-head_r, int(head_y)-head_r, head_r*2, head_r+2))
        
        # 눈
        pygame.draw.circle(self.screen, (30, 30, 40), (x-4, int(head_y)-1), 2)
        pygame.draw.circle(self.screen, (30, 30, 40), (x+4, int(head_y)-1), 2)
        
        # 상태 표시
        self.draw_status_icon(x, int(head_y) - head_r - 8, dev, vd)
        
        # 말풍선
        if vd.speech_timer > 0 and vd.speech_bubble:
            self.draw_speech_bubble(x, int(head_y) - head_r - 25, vd.speech_bubble)
        
        # 파티클
        for p in vd.particles:
            px = x + p['x']
            py = y - 25 + p['y']
            alpha = int(255 * p['life'])
            
            if p.get('type') == 'think':
                text = self.fonts['sm'].render("?", True, Theme.WARNING)
                self.screen.blit(text, (px-4, py))
            else:
                color = p.get('color', Theme.ACCENT)
                surf = pygame.Surface((6, 6), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*color, alpha), (3, 3), 3)
                self.screen.blit(surf, (px-3, py-3))
        
        # 라벨
        label = self.fonts['xs'].render(f"Dev {dev.developer_id}", True, Theme.TEXT_DIM)
        self.screen.blit(label, (x - label.get_width()//2, y + 12))
    
    def draw_status_icon(self, x: int, y: int, dev: DeveloperAgent, vd: VisualDev):
        """상태 아이콘"""
        bounce = math.sin(vd.anim_timer * 4) * 2
        y = int(y + bounce)
        
        state = dev.state.value
        
        if state == 'working':
            for i in range(3):
                angle = vd.anim_timer * 3 + i * 2.09
                px = x + int(math.cos(angle) * 7)
                py = y + int(math.sin(angle) * 4)
                pygame.draw.circle(self.screen, Theme.SUCCESS, (px, py), 2)
                
        elif state == 'reviewing':
            pygame.draw.circle(self.screen, Theme.WARNING, (x, y), 6, 2)
            pygame.draw.line(self.screen, Theme.WARNING, (x+4, y+4), (x+8, y+8), 2)
            
        elif state == 'helping':
            pygame.draw.circle(self.screen, Theme.PINK, (x-3, y), 4)
            pygame.draw.circle(self.screen, Theme.PINK, (x+3, y), 4)
            pygame.draw.polygon(self.screen, Theme.PINK, [(x-6, y+2), (x, y+7), (x+6, y+2)])
            
        elif state == 'waiting_review':
            pygame.draw.circle(self.screen, Theme.PURPLE, (x, y), 5, 1)
            pygame.draw.line(self.screen, Theme.PURPLE, (x, y), 
                           (x + int(math.cos(vd.anim_timer*2)*4), y + int(math.sin(vd.anim_timer*2)*4)), 1)
        
        # AI 사용 중
        if dev.ai_usage_count > 0 and state == 'working':
            for r in range(16, 6, -4):
                alpha = int(60 * (1 - r/16))
                surf = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
                angle_off = vd.anim_timer * 2
                pygame.draw.arc(surf, (*Theme.PURPLE, alpha), (0, 0, r*2, r*2),
                              angle_off, angle_off + math.pi*1.5, 2)
                self.screen.blit(surf, (x-r, y-r-8))
    
    def draw_speech_bubble(self, x: int, y: int, text: str):
        """말풍선"""
        surf = self.fonts['sm'].render(text, True, Theme.TEXT)
        w, h = surf.get_width() + 12, surf.get_height() + 8
        
        bubble_rect = pygame.Rect(x - w//2, y - h, w, h)
        pygame.draw.rect(self.screen, Theme.BG_CARD, bubble_rect, border_radius=6)
        pygame.draw.rect(self.screen, Theme.BORDER, bubble_rect, 1, border_radius=6)
        pygame.draw.polygon(self.screen, Theme.BG_CARD, [(x-5, y), (x+5, y), (x, y+6)])
        
        self.screen.blit(surf, (x - surf.get_width()//2, y - h + 4))
    
    def draw_left_panel(self):
        """왼쪽 대시보드"""
        panel = pygame.Rect(15, 15, 260, 420)
        pygame.draw.rect(self.screen, Theme.BG_PANEL, panel, border_radius=12)
        pygame.draw.rect(self.screen, Theme.BORDER, panel, 1, border_radius=12)
        
        x, y = 30, 30
        
        # 타이틀
        self.screen.blit(self.fonts['lg'].render("Mesa ABM Dashboard", True, Theme.ACCENT), (x, y))
        y += 40
        
        # 상태
        status = "RUNNING" if not self.paused else "PAUSED"
        status_color = Theme.SUCCESS if not self.paused else Theme.WARNING
        pygame.draw.circle(self.screen, status_color, (x+6, y+8), 5)
        self.screen.blit(self.fonts['md'].render(status, True, status_color), (x+18, y))
        y += 30
        
        # 스피드
        speed_text = f"Speed: {self.speed}x"
        self.screen.blit(self.fonts['sm'].render(speed_text, True, Theme.TEXT_SEC), (x, y))
        y += 30
        
        pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x+200, y))
        y += 15
        
        # 메트릭
        metrics = [
            ("Step", str(self.model.current_step), Theme.TEXT),
            ("Developers", str(len(self.model.developers)), Theme.TEXT),
            ("Tasks", str(len(self.model.backlog.tasks)), Theme.TEXT),
            ("Deployed", str(len([t for t in self.model.backlog.tasks.values() 
                                  if t.state == TaskState.DEPLOYED])), Theme.SUCCESS),
            ("Throughput", f"{self.model.backlog.get_throughput(self.model.current_step):.3f}", Theme.ACCENT),
            ("Rework Rate", f"{self.model.backlog.get_rework_rate():.1%}", Theme.WARNING),
            ("AI Usage", str(sum(d.ai_usage_count for d in self.model.developers)), Theme.PURPLE),
        ]
        
        for label, value, val_color in metrics:
            self.screen.blit(self.fonts['sm'].render(label, True, Theme.TEXT_SEC), (x, y))
            self.screen.blit(self.fonts['md'].render(value, True, val_color), (x+130, y-2))
            y += 26
        
        y += 10
        pygame.draw.line(self.screen, Theme.BORDER, (x, y), (x+200, y))
        y += 15
        
        # 상태 분포
        self.screen.blit(self.fonts['sm'].render("Developer States", True, Theme.TEXT_SEC), (x, y))
        y += 22
        
        state_counts = {}
        for dev in self.model.developers:
            s = dev.state.value
            state_counts[s] = state_counts.get(s, 0) + 1
        
        for state, count in state_counts.items():
            color = Theme.STATE.get(state, Theme.TEXT_DIM)
            pygame.draw.circle(self.screen, color, (x+6, y+6), 5)
            self.screen.blit(self.fonts['xs'].render(f"{state}: {count}", True, Theme.TEXT_SEC), (x+18, y))
            y += 18
    
    def draw_right_panel(self):
        """오른쪽 컨트롤"""
        panel = pygame.Rect(self.width - 220, 15, 205, 320)
        pygame.draw.rect(self.screen, Theme.BG_PANEL, panel, border_radius=12)
        pygame.draw.rect(self.screen, Theme.BORDER, panel, 1, border_radius=12)
        
        x, y = self.width - 205, 30
        
        self.screen.blit(self.fonts['lg'].render("Controls", True, Theme.ACCENT), (x, y))
        y += 45
        
        buttons = [
            ("play_pause", "Play" if self.paused else "Pause", Theme.SUCCESS),
            ("speed_up", "Speed +", Theme.CYAN),
            ("speed_down", "Speed -", Theme.CYAN),
            ("reset", "Reset", Theme.WARNING),
            ("settings", "Settings", Theme.ACCENT),
        ]
        
        for btn_id, label, color in buttons:
            btn_rect = pygame.Rect(x, y, 175, 36)
            
            mouse = pygame.mouse.get_pos()
            hovered = btn_rect.collidepoint(mouse)
            bg = Theme.BG_HOVER if hovered else Theme.BG_INPUT
            
            pygame.draw.rect(self.screen, bg, btn_rect, border_radius=8)
            pygame.draw.rect(self.screen, color, btn_rect, 2, border_radius=8)
            
            text = self.fonts['sm'].render(label, True, color)
            self.screen.blit(text, (btn_rect.centerx - text.get_width()//2,
                                   btn_rect.centery - text.get_height()//2))
            
            self._buttons[btn_id] = btn_rect
            y += 44
    
    def draw_settings_panel(self):
        """설정 패널"""
        if self.active_panel != 'settings':
            return
        
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        pw, ph = 500, 400
        px, py = (self.width - pw)//2, (self.height - ph)//2
        panel = pygame.Rect(px, py, pw, ph)
        
        pygame.draw.rect(self.screen, Theme.BG_PANEL, panel, border_radius=16)
        pygame.draw.rect(self.screen, Theme.ACCENT, panel, 2, border_radius=16)
        
        # 헤더
        pygame.draw.rect(self.screen, Theme.BG_CARD, (px, py, pw, 50),
                        border_top_left_radius=16, border_top_right_radius=16)
        self.screen.blit(self.fonts['lg'].render("Mesa Simulation Settings", True, Theme.ACCENT),
                        (px + 20, py + 12))
        
        close_btn = pygame.Rect(px + pw - 40, py + 10, 30, 30)
        pygame.draw.rect(self.screen, Theme.BG_HOVER, close_btn, border_radius=6)
        self.screen.blit(self.fonts['md'].render("X", True, Theme.DANGER),
                        (close_btn.centerx - 5, close_btn.centery - 8))
        self._buttons['close_settings'] = close_btn
        
        y = py + 70
        x = px + 30
        
        fields = [
            ('num_developers', 'Number of Developers', self.config_state['num_developers']),
            ('num_tasks', 'Number of Tasks', self.config_state['num_tasks']),
            ('seed', 'Random Seed', self.config_state['seed']),
        ]
        
        for field_id, label, value in fields:
            self.screen.blit(self.fonts['sm'].render(label, True, Theme.TEXT_SEC), (x, y + 6))
            
            val_rect = pygame.Rect(x + 250, y, 80, 32)
            pygame.draw.rect(self.screen, Theme.BG_INPUT, val_rect, border_radius=6)
            pygame.draw.rect(self.screen, Theme.BORDER, val_rect, 1, border_radius=6)
            
            val_text = self.fonts['md'].render(str(value), True, Theme.TEXT)
            self.screen.blit(val_text, (val_rect.centerx - val_text.get_width()//2, val_rect.y + 6))
            
            minus_btn = pygame.Rect(x + 340, y, 32, 32)
            plus_btn = pygame.Rect(x + 380, y, 32, 32)
            
            pygame.draw.rect(self.screen, Theme.DANGER, minus_btn, border_radius=6)
            pygame.draw.rect(self.screen, Theme.SUCCESS, plus_btn, border_radius=6)
            
            self.screen.blit(self.fonts['lg'].render("-", True, Theme.TEXT),
                           (minus_btn.centerx - 4, minus_btn.centery - 10))
            self.screen.blit(self.fonts['lg'].render("+", True, Theme.TEXT),
                           (plus_btn.centerx - 5, plus_btn.centery - 10))
            
            self._buttons[f'{field_id}_minus'] = minus_btn
            self._buttons[f'{field_id}_plus'] = plus_btn
            
            y += 50
        
        # 적용 버튼
        y += 30
        apply_btn = pygame.Rect(px + pw//2 - 80, y, 160, 42)
        pygame.draw.rect(self.screen, Theme.SUCCESS, apply_btn, border_radius=8)
        apply_text = self.fonts['md'].render("Apply & Restart", True, Theme.BG)
        self.screen.blit(apply_text, (apply_btn.centerx - apply_text.get_width()//2,
                                     apply_btn.centery - apply_text.get_height()//2))
        self._buttons['apply_settings'] = apply_btn
    
    def draw_legend(self):
        """하단 범례"""
        legend = pygame.Rect(15, self.height - 50, self.width - 30, 40)
        pygame.draw.rect(self.screen, Theme.BG_PANEL, legend, border_radius=8)
        
        states = [
            ("Idle", Theme.STATE['idle']),
            ("Working", Theme.STATE['working']),
            ("Reviewing", Theme.STATE['reviewing']),
            ("Helping", Theme.STATE['helping']),
            ("Waiting", Theme.STATE['waiting_review']),
        ]
        
        x = 35
        for name, color in states:
            pygame.draw.circle(self.screen, color, (x, self.height - 30), 6)
            text = self.fonts['xs'].render(name, True, Theme.TEXT_SEC)
            self.screen.blit(text, (x + 12, self.height - 36))
            x += 110
        
        # Mesa 표시
        mesa_text = self.fonts['sm'].render("Powered by Mesa", True, Theme.PURPLE)
        self.screen.blit(mesa_text, (self.width - 150, self.height - 36))
    
    def handle_events(self):
        """이벤트 처리"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.VIDEORESIZE:
                self.width, self.height = event.size
                self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
                self.iso_offset[0] = self.width // 2
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.active_panel:
                        self.active_panel = None
                    else:
                        self.running = False
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_r:
                    self._create_model()
                elif event.key == pygame.K_s:
                    self.active_panel = 'settings'
                elif event.key == pygame.K_UP:
                    self.speed = min(10, self.speed + 1)
                elif event.key == pygame.K_DOWN:
                    self.speed = max(1, self.speed - 1)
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
        for btn_id, rect in self._buttons.items():
            if rect.collidepoint(pos):
                self.handle_button(btn_id)
                return
    
    def handle_button(self, btn_id: str):
        """버튼 처리"""
        if btn_id == 'play_pause':
            self.paused = not self.paused
        elif btn_id == 'speed_up':
            self.speed = min(10, self.speed + 1)
        elif btn_id == 'speed_down':
            self.speed = max(1, self.speed - 1)
        elif btn_id == 'reset':
            self._create_model()
        elif btn_id == 'settings':
            self.active_panel = 'settings'
        elif btn_id == 'close_settings':
            self.active_panel = None
        elif btn_id == 'apply_settings':
            self._create_model()
            self.active_panel = None
        elif btn_id.endswith('_plus') or btn_id.endswith('_minus'):
            field = btn_id.rsplit('_', 1)[0]
            delta = 1 if btn_id.endswith('_plus') else -1
            
            if field == 'num_developers':
                self.config_state[field] = max(1, min(50, self.config_state[field] + delta))
            elif field == 'num_tasks':
                self.config_state[field] = max(10, min(500, self.config_state[field] + delta * 10))
            elif field == 'seed':
                self.config_state[field] = max(1, self.config_state[field] + delta)
    
    def update(self):
        """업데이트"""
        self.dt = self.clock.get_time() / 1000.0
        self.time += self.dt
        
        if not self.paused:
            for _ in range(self.speed):
                if self.model.running:
                    self.model.step()
        
        self.update_animations()
    
    def draw(self):
        """그리기"""
        self.screen.fill(Theme.BG)
        
        # 바닥
        self.draw_floor()
        
        # 정렬된 객체들
        items = []
        
        cols = 5
        for dev in self.model.developers:
            if dev.developer_id in self.visual_devs:
                vd = self.visual_devs[dev.developer_id]
                desk_x = vd.desk_x
                desk_y = vd.desk_y
                items.append(('desk', desk_y, desk_x, desk_y, dev))
                items.append(('dev', vd.y, dev, vd))
        
        items.sort(key=lambda x: x[1])
        
        for item in items:
            if item[0] == 'desk':
                self.draw_desk(item[2], item[3], item[4])
            elif item[0] == 'dev':
                self.draw_developer(item[2], item[3])
        
        # UI
        self.draw_left_panel()
        self.draw_right_panel()
        self.draw_legend()
        
        # 설정 패널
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
    print("=" * 50)
    print("Mesa ABM Simulation with PyGame Visualizer")
    print("=" * 50)
    print()
    print("Controls:")
    print("  SPACE      - Play/Pause")
    print("  UP/DOWN    - Speed +/-")
    print("  R          - Reset")
    print("  S          - Settings")
    print("  +/-        - Zoom")
    print("  Mouse Wheel- Zoom")
    print("  Mid-Mouse  - Pan")
    print("  ESC        - Exit")
    print()
    
    visualizer = MesaVisualizer(1600, 900)
    visualizer.run()


if __name__ == "__main__":
    main()

