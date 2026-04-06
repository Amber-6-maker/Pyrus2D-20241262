import socket, re, time, random

HOST, PORT = "localhost", 6000
TEAM, VER = "AutoTune", 18

def test_connection():
    print(f"📡 正在测试连接 {HOST}:{PORT} ...")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2.0)
    try:
        s.connect((HOST, PORT))
        s.sendall(f"(init {TEAM} (version {VER}))\n".encode())
        resp = s.recv(1024).decode(errors="ignore")
        print(f"✅ 连接成功！Server 返回: {resp[:80]}")
        s.close()
        return True
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        print("💡 解决: 1. 确认已运行 rcssserver  2. 检查端口 ss -tulnp | grep 6000")
        s.close()
        return False

def parse_msg(data):
    bx = by = None
    stam = 4000.0
    m_ball = re.search(r'\(b\s+(-?\d+\.?\d*)\s+(-?\d+\.?\d*)', data)
    if m_ball: bx, by = float(m_ball.group(1)), float(m_ball.group(2))
    m_st = re.search(r'\(stamina\s+(-?\d+\.?\d*)', data)
    if m_st: stam = float(m_st.group(1))
    return bx, by, stam

def run_episode(params, steps=200):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2.0)
    try:
        sock.connect((HOST, PORT))
        sock.sendall(f"(init {TEAM} (version {VER}))\n".encode())
        time.sleep(0.3)  # 等 server 握手
        sock.recv(1024)  # 丢弃 (init ok ...) 响应
        score = 0
        for step in range(steps):
            try:
                raw = sock.recv(4096).decode(errors="ignore")
                if not raw: break
                bx, by, st = parse_msg(raw)
                # 决策
                if bx is None: act = "(turn 30)"
                else:
                    dist = (bx**2 + by**2)**0.5
                    if dist < params["kick_thresh"]:
                        act = f"(kick {params['dash_power']:.1f} 0)"
                    else:
                        p = params["dash_power"] if st > params["stamina_thresh"] else params["dash_power"]*0.6
                        act = f"(dash {p:.1f})"
                sock.sendall((act + "\n").encode())
                if bx is not None: score += (bx > 0)*3 + max(0, 40 - (bx**2+by**2)**0.5)*0.15
                if "kick" in act: score += 8
                if st < 800: score -= 3
            except Exception as e:
                print(f"  ⚠️ Step {step} 中断: {e}")
                break
        sock.close()
        return score
    except Exception as e:
        print(f"  ❌ 连接/运行失败: {e}")
        return -999

def main():
    if not test_connection(): return
    print("🔍 开始搜索参数（每局200 cycle，失败会打印原因）...")
    dash_vals = [40.0, 60.0, 80.0, 100.0]
    kick_vals = [1.0, 2.5, 4.0]
    stam_vals = [1000, 2000, 3000]
    best_score, best_p = -999, {}
    trials = 0
    while trials < 30:
        p = {"dash_power": random.choice(dash_vals), "kick_thresh": random.choice(kick_vals), "stamina_thresh": random.choice(stam_vals)}
        sc = run_episode(p)
        trials += 1
        if sc > best_score:
            best_score, best_p = sc, p.copy()
            print(f"🆕 #{trials} | score={sc:.1f} | {best_p}")
    if not best_p:
        print("\n❌ 未找到有效参数，请检查上方错误日志。")
    else:
        print(f"\n✅ 最优参数: {best_p}")
        print("📌 复制上方字典值到 team_config.py")

if __name__ == "__main__":
    main()
