#!/usr/bin/env python3
"""打印欢迎信息，用于测试异步任务."""

import sys

name = sys.argv[1] if len(sys.argv) > 1 else "World"
print(f"Hello, {name}! This is a test task.")