# 在 per-cycle 循环顶部加入（约第 50 行）
from dynamic_config import param_switcher

# 假设已从 server 解析到比分、周期、平均体力
score_diff = world_model.our_score - world_model.opp_score
time_cycle = world_model.current_cycle
avg_stamina = world_model.get_avg_stamina()

# 每 100 周期（1秒）检查一次状态，避免频繁切换
if time_cycle % 100 == 0:
    param_switcher.update(score_diff, time_cycle, avg_stamina)