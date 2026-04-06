
基于 Pyrus2D 框架的 RoboCup 2D 仿真足球队代码。核心创新在于**状态感知动态参数架构**与**基于 Optuna 的自动化参数搜索管线**，替代传统人工经验调参，实现比赛过程中根据比分与时间自动切换最优战术参数，显著提升球队局势适应性与运行稳定性。

核心特性
四态自动切换**：实时监测比分差、比赛周期与全队平均体力，在 `NORMAL` / `LEADING` / `TRAILING` / `FINAL_10MIN` 四种状态间无感热切换。
Optuna 自动调参：使用 TPE（树结构帕曾估计器）算法对 4 种状态分别进行黑盒优化，自动搜索 `KICK_POWER_RATE`、`INTERCEPT_THRESHOLD`、`STAMINA_INC_MAX` 等关键参数的最优组合，收敛结果固化于 `state_params.py`。
运行时热更新：通过 `dynamic_config.py` 实现内存级参数覆盖，无需重启进程或修改配置文件，严格满足 100ms 硬实时周期要求。
高鲁棒性设计：全链路 `try/except` 兜底，参数获取失败自动降级至安全默认值，确保球员进程绝不崩溃、不阻塞主循环。
零配置交付：最优参数已内置，解压后 `pip install -r requirements.txt` 即可直接运行，无需重新调参。

运行环境
- **操作系统**：Ubuntu 20.04 / 22.04 / 24.04（Linux 必需）
- **Python 版本**：`3.9`（严格依赖，兼容 `pyrusgeom` 与框架底层 C 扩展）
- **仿真服务器**：`rcssserver`（需提前安装并监听默认端口 6000）
- **依赖管理**：`requirements.txt`（已包含 `optuna`, `pandas`, `numpy`, `pyrusgeom` 等）

## 🚀 快速启动
```bash
# 1. 创建并激活虚拟环境（必须使用 Python 3.9）
python3.9 -m venv .venv
source .venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 赋予启动脚本执行权限（Windows 提交后需在 Linux 终端执行）
chmod +x start.sh train.sh

# 4. 启动仿真服务器（新开终端）
rcssserver &

# 5. 启动球队（主终端）
./start.sh