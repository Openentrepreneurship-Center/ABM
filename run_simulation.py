"""
ABM Simulation System Launcher
"""

import sys
import os

# Windows 인코딩 설정
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# 경로 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from simulation_system.visualizer.isometric_view import IsometricVisualizer


def main():
    """메인 함수"""
    print("=" * 50)
    print("ABM Simulation System")
    print("=" * 50)
    print()
    
    print("[*] Starting visualization...")
    print()
    print("-" * 50)
    print("Controls:")
    print("  SPACE     - Play/Pause")
    print("  R         - Reset")
    print("  +/-       - Zoom In/Out")
    print("  Mid-Mouse - Drag to pan")
    print("  ESC       - Exit/Close panel")
    print()
    print("Features:")
    print("  - Configure all settings in GUI")
    print("  - Add/remove agents dynamically")
    print("  - Toggle rules on/off")
    print("  - Watch real-time animations")
    print("-" * 50)
    print()
    
    # 시각화 실행 (시뮬레이션은 내부에서 생성)
    visualizer = IsometricVisualizer(width=1600, height=900)
    visualizer.run()
    
    print()
    print("[OK] Simulation ended.")


if __name__ == "__main__":
    main()

