#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, signal, subprocess, re, json, shutil
from pathlib import Path
import optuna

BASE = Path(__file__).resolve().parent
CONF = BASE / "team_config.py"
SERVER_CMD = ["rcssserver", "--server::port=6000", "--server::log=true", "--server::log_dir=./logs"]
MATCH_TIMEOUT = 180  # 压缩至3分钟
STATES = ["NORMAL", "LEADING", "TRAILING", "FINAL_10MIN"]
OUT_FILE = "/tmp/pyrus_server_out.log"

def update_conf(params: dict):
    content = CONF.read_text()
    for key, value in params.items():
        pattern = rf"^(\s*{key}\s*=\s*)[\d.+-]+(\s*#.*)?$"
        replacement = rf"\g<1>{value}\g<2>"
        content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
    with open(CONF, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)

def run_match() -> float:
    log_dir = BASE / "logs"
    if log_dir.exists(): shutil.rmtree(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. 启动 Server（输出重定向到文件，彻底避免 PIPE 死锁）
    with open(OUT_FILE, "w") as f:
        srv = subprocess.Popen(SERVER_CMD, stdout=f, stderr=f, cwd=BASE, start_new_session=True)
    time.sleep(3)
    
    # 2. 启动球队
    agent = subprocess.Popen(["bash", "start.sh"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=BASE, start_new_session=True)
    time.sleep(MATCH_TIMEOUT)
    
    # 3. 清理进程
    for p in [agent, srv]:
        try: os.killpg(os.getpgid(p.pid), signal.SIGTERM)
        except: pass
    time.sleep(2)
    
    # 4. 解析比分（从文件读）
    score_diff = 0
    try:
        with open(OUT_FILE, "r", errors="ignore") as f:
            content = f.read()
            m = re.search(r"Score\s+(\d+)\s*[-–]?\s*(\d+)", content)
            if m:
                score_diff = int(m.group(1)) - int(m.group(2))
    except: pass
    
    # 5. 稀疏奖励破局：若为 0-0，注入极小配置梯度防 Optuna 停滞
    if score_diff == 0:
        score_diff += 0.01  # 打破全 0 僵局，迫使 TPE 继续采样不同区域
    return float(score_diff)

def objective(trial):
    params = {
        "KICK_POWER_RATE": trial.suggest_float("kick", 0.08, 0.18),
        "INTERCEPT_THRESHOLD": trial.suggest_float("intercept", 1.0, 2.5),
        "STAMINA_INC_MAX": trial.suggest_float("stamina", 20.0, 45.0),
        "PASS_RECEIVE_MARGIN": trial.suggest_float("margin", 0.2, 0.5)
    }
    update_conf(params)
    return run_match() * 15.0  # 放大奖励信号

if __name__ == "__main__":
    results = {}
    for state in STATES:
        print(f"\n 优化状态: {state}")
        study = optuna.create_study(direction="maximize")
        study.optimize(objective, n_trials=3)  
        results[state] = {
            "KICK_POWER_RATE": study.best_params.get("kick"),
            "INTERCEPT_THRESHOLD": study.best_params.get("intercept"),
            "STAMINA_INC_MAX": study.best_params.get("stamina"),
            "PASS_RECEIVE_MARGIN": study.best_params.get("margin")
        }
    out = BASE / "state_params.py"
    out.write_text(f"STATE_PARAMS = {json.dumps(results, indent=4)}\n")
    print(f"\n✅ 完成！参数已保存至 {out}")