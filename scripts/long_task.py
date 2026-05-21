#!/usr/bin/env python3
"""有趣的计时器任务，展示进度条和有趣的消息."""

import random
import sys
import time
from datetime import datetime

# Windows 控制台编码修复
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

FUNNY_MESSAGES = [
    "正在挖掘比特币...开玩笑的",
    "AI 正在思考人生的意义...",
    "正在向黑客一样敲代码...",
    "加载中...其实已经好了",
    "正在吃披萨...不是真的",
    "正在数羊...第 999 只羊跑了",
    "宇宙射线正在穿透 CPU...",
    "正在修炼内功心法...",
    "小明正在写作业...不是我",
    "正在计算 1+1=2 的精确值...",
    "服务器在：我太难了...",
    "正在等待咖啡冲泡完成...",
    "debug 成功了吗？答案是 42",
    "正在发送信号到外星人...",
    "地球：有人在吗？",
    "正在解压生活的不如意...",
    "加载情怀中...",
    "正在同步大脑和手...",
    "服务器：我热了，让我吹吹空调",
    "正在执行 --force 标志...",
    "小明已经在线游戏 24 小时了",
    "正在下载 5G 信号...",
    "云计算：其实我在地上",
    "正在尝试 git push --force...",
    "生活就像咖啡，苦中作乐",
    "正在运行 while True: pass",
    "hack.exe 正在工作中...",
    "正在和 bug 捉迷藏...",
    "进度条：我太难了",
]

SPINNERS = ['|', '/', '-', '\\', '*', '#', '@', '&', '%', '~']

def print_progress_bar(percent, width=50):
    """打印进度条."""
    filled = int(width * percent // 100)
    bar = '█' * filled + '░' * (width - filled)
    return f"[{bar}]"

def main():
    duration = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    start_time = time.time()

    print("=" * 60)
    print("         [*] 有趣计时器开始啦！ [*]")
    print("=" * 60)
    print(f"  预计运行时间: {duration} 秒")
    print(f"  开始时间: {datetime.now().strftime('%H:%M:%S')}")
    print("-" * 60)

    funny_msg = random.choice(FUNNY_MESSAGES)
    print(f"  >> {funny_msg}")
    print("-" * 60)

    for i in range(duration):
        elapsed = i + 1
        percent = int(elapsed * 100 / duration)
        remaining = max(0, duration - elapsed)

        # 计算 ETA
        if elapsed > 0:
            eta_seconds = int((time.time() - start_time) / elapsed * remaining)
            eta_min = eta_seconds // 60
            eta_sec = eta_seconds % 60
            eta_str = f"{eta_min:02d}:{eta_sec:02d}"
        else:
            eta_str = "--:--"

        # 旋转动画
        spinner = SPINNERS[i % len(SPINNERS)]

        # 进度条
        bar = print_progress_bar(percent)

        # 随机有趣的进度消息
        if percent < 25:
            mood = "[>] 刚刚开始"
        elif percent < 50:
            mood = "[>] 正在热身"
        elif percent < 75:
            mood = "[>] 加把劲"
        elif percent < 95:
            mood = "[>] 快完成了"
        else:
            mood = "[>] 即将成功"

        # 打印一行
        print(f"\r  {spinner} {bar} {percent:3d}% | ETA: {eta_str} | {mood}", end='', flush=True)

        # 每 10 秒显示随机消息
        if elapsed % 10 == 0:
            funny_msg = random.choice(FUNNY_MESSAGES)
            print(f"\n  >> {funny_msg}")

        time.sleep(1)

    print("\n" + "=" * 60)
    print("  [*] 任务完成啦！[*]")
    print("=" * 60)
    print(f"  总计耗时: {duration} 秒")
    print(f"  完成时间: {datetime.now().strftime('%H:%M:%S')}")
    print("  >> 你做到了！")

if __name__ == "__main__":
    main()
