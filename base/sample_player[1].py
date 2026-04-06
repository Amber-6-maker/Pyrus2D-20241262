from base.decision import get_decision
from base.sample_communication import SampleCommunication
from base.view_tactical import ViewTactical
from lib.action.go_to_point import GoToPoint
from lib.action.intercept import Intercept
from lib.action.neck_body_to_ball import NeckBodyToBall
from lib.action.neck_turn_to_ball import NeckTurnToBall
from lib.action.neck_turn_to_ball_or_scan import NeckTurnToBallOrScan
from lib.action.scan_field import ScanField
from lib.debug.debug import log
from lib.debug.level import Level
from lib.player.player_agent import PlayerAgent
from lib.rcsc.server_param import ServerParam
from lib.rcsc.types import GameModeType


class SamplePlayer(PlayerAgent):
    def __init__(self, goalie=False):
        super().__init__(goalie)
        self._communication = SampleCommunication()
    
    def action_impl(self):
        wm = self.world()
        
        # ── 🔧 [自动适配版] 动态参数切换器注入 ──
        try:
            from dynamic_config import param_switcher
            
            # 每 200 周期 (2秒) 检查一次状态，避免性能开销
            if wm.time().cycle() % 200 == 0:
                
                # 1. 获取比分 (自动探测多种可能 API)
                score_diff = 0
                ours = 0
                theirs = 0
                
                # 尝试常见命名风格
                if hasattr(wm, 'our_score'):
                    ours = wm.our_score() if callable(wm.our_score) else wm.our_score
                elif hasattr(wm, 'score_left'):
                    ours = wm.score_left() if callable(wm.score_left) else wm.score_left
                    
                if hasattr(wm, 'their_score'):
                    theirs = wm.their_score() if callable(wm.their_score) else wm.their_score
                elif hasattr(wm, 'score_right'):
                    theirs = wm.score_right() if callable(wm.score_right) else wm.score_right
                
                score_diff = ours - theirs

                # 2. 获取平均体力
                avg_stamina = 40.0 # 默认值
                try:
                    teammates = wm.teammates()
                    if teammates:
                        # 尝试获取 stamina 属性或方法
                        staminas = []
                        for p in teammates:
                            if hasattr(p, 'stamina'):
                                val = p.stamina() if callable(p.stamina) else p.stamina
                                staminas.append(val)
                        if staminas:
                            avg_stamina = sum(staminas) / len(staminas)
                except Exception:
                    pass # 获取失败则使用默认值

                # 3. 执行切换
                param_switcher.update(score_diff, wm.time().cycle(), avg_stamina)
                
        except Exception as e:
            # 任何错误静默忽略，保证球员逻辑正常跑
            pass 
        # ── 🔧 注入结束 ──

        if self.do_preprocess():
            return

        get_decision(self)

    def do_preprocess(self):
        wm = self.world()

        if wm.self().is_frozen():
            self.set_view_action(ViewTactical())
            self.set_neck_action(NeckTurnToBallOrScan())
            return True

        if not wm.self().pos_valid():
            self.set_view_action(ViewTactical())
            ScanField().execute(self)
            return True

        count_thr = 10 if wm.self().goalie() else 5
        if wm.ball().pos_count() > count_thr or ( wm.game_mode().type() is not GameModeType.PlayOn and wm.ball().seen_pos_count() > count_thr + 10):
            self.set_view_action(ViewTactical())
            NeckBodyToBall().execute(self)
            return True

        self.set_view_action(ViewTactical())

        if self.do_heard_pass_receive():
            return True

        return False

    def do_heard_pass_receive(self):
        wm = self.world()

        if wm.messenger_memory().pass_time() != wm.time() \
            or len(wm.messenger_memory().pass_()) == 0 \
            or wm.messenger_memory().pass_()[0]._receiver != wm.self().unum():

            return False

        self_min = wm.intercept_table().self_reach_cycle()
        intercept_pos = wm.ball().inertia_point(self_min)
        heard_pos = wm.messenger_memory().pass_()[0]._pos

        log.sw_log().team().add_text( f"(sample palyer do heard pass) heard_pos={heard_pos}, intercept_pos={intercept_pos}")

        if not wm.kickable_teammate() \
            and wm.ball().pos_count() <= 1 \
            and wm.ball().vel_count() <= 1 \
            and self_min < 20:
            log.sw_log().team().add_text( f"(sample palyer do heard pass) intercepting!, self_min={self_min}")
            log.debug_client().add_message("Comm:Receive:Intercept")
            Intercept().execute(self)
            self.set_neck_action(NeckTurnToBall())
        else:
            log.sw_log().team().add_text( f"(sample palyer do heard pass) go to point!, cycle={self_min}")
            log.debug_client().set_target(heard_pos)
            log.debug_client().add_message("Comm:Receive:GoTo")

            GoToPoint(heard_pos, 0.5, ServerParam.i().max_dash_power()).execute(self)
            self.set_neck_action(NeckTurnToBall())

        # TODO INTENTION?!?