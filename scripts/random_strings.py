#!/usr/bin/env python3
"""测试脚本：打印随机 16 位字符串，每 3 秒一次，共 200 次."""

import random
import string
import time
from datetime import datetime

def random_string(length=16):
    """生成随机字符串."""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def main():
    print(f"Script started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Will print 200 random strings, one every 3 seconds")
    print(f"Total duration: ~10 minutes")
    print("-" * 50)

    for i in range(200):
        timestamp = datetime.now().strftime('%H:%M:%S')
        rand_str = random_string(16)
        print(f"[{timestamp}] #{i+1:3d}/200: {rand_str}")
        time.sleep(3)

    print("-" * 50)
    print(f"Script completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()