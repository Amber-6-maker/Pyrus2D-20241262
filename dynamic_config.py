import threading
import team_config  


class ParamSwitcher:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init()
        return cls._instance

    def _init(self):
        self._switch_lock = threading.Lock()
        self._current_state = "NORMAL"
        self._apply_state(self._current_state)

    def detect_state(self, score_diff: int, cycle: int, avg_stamina: float) -> str:
        """状态检测规则（可自定义）"""
        if cycle >= 5400:  # 最后10分钟（6000周期=10分钟）
            return "FINAL_10MIN"
        if score_diff >= 2:
            return "LEADING"
        if score_diff <= -1:
            return "TRAILING"
        return "NORMAL"

    def update(self, score_diff: int, cycle: int, avg_stamina: float):
        """每周期调用：检测状态变化并热切换参数"""
        new_state = self.detect_state(score_diff, cycle, avg_stamina)
        if new_state != self._current_state:
            self._apply_state(new_state)

    def _apply_state(self, state: str):
        """核心：直接覆盖 team_config 模块级变量"""
        with self._switch_lock:
            from state_params import STATE_PARAMS
            params = STATE_PARAMS[state]
            for key, value in params.items():
                # 安全覆盖：只修改已存在的配置项
                if hasattr(team_config, key):
                    setattr(team_config, key, value)
                    print(f"[ParamSwitcher] {key} → {value}")
            self._current_state = state
            print(f"\n🔄 State → {state} | Params updated\n")


# 全局单例（球员进程内共享）
param_switcher = ParamSwitcher()