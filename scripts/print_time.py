#!/usr/bin/env python3
"""打印当前时间，用于测试定时任务."""

from datetime import datetime

print(f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")