#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
青龙面板 - 一次性推送所有未通知项目
适用于青龙面板环境的脚本

使用方法:
1. 将此脚本上传到青龙面板
2. 手动执行或设置为定时任务
3. 建议在需要清理积压通知时使用

青龙面板定时任务配置建议:
- 任务名称: 推送所有未通知项目
- 命令: python3 /ql/scripts/ql_push_all.py
- 定时规则: 手动执行（不建议设置自动定时）
"""

import sys
import os
from datetime import datetime

# 获取脚本所在目录
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

try:
    from push_all_unnotified import push_all_unnotified
    from logger import logger
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("请确保所有必要的文件都已上传到青龙面板")
    sys.exit(1)

def main():
    """青龙面板主函数"""
    try:
        print("青龙面板 - 招标监控系统")
        print("一次性推送所有未通知项目")
        print("-" * 40)
        
        # 执行推送
        success = push_all_unnotified()
        
        if success:
            logger.info("青龙面板: 一次性推送任务执行成功")
            print("✅ 任务执行成功")
        else:
            logger.error("青龙面板: 一次性推送任务执行失败")
            print("❌ 任务执行失败")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"青龙面板执行异常: {str(e)}")
        print(f"❌ 执行异常: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()