#!/usr/bin/env python3
"""模拟一个执行失败的任务，用于测试错误处理."""

import random
import sys

# 70% 概率失败
if random.random() < 0.7:
    print("Task failed!", file=sys.stderr)
    sys.exit(1)
else:
    print("Task succeeded!")
    sys.exit(0)