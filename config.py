# -*- coding: utf-8 -*-
"""
配置文件 - 青龙面板版本
"""

import os
from typing import Dict, Any

class Config:
    """配置类"""
    
    # 微信推送配置
    SCKEY = "SCT73661TA-cP***********tBXWgT"  # Server酱密钥（部分隐藏）
    WECHAT_API_URL = "https://sctapi.ftqq.com"
    
    # 抓取配置
    TARGET_URL = "https://ggzy.hebi.gov.cn:8060/jyxx/transaction_infos.html?cnum=006"
    BASE_URL = "https://ggzy.hebi.gov.cn:8060"
    
    # 鹤壁政府采购网站配置
    HEBI_ZFCG_BASE_URL = "https://hebi.zfcg.henan.gov.cn"
    HEBI_ZFCG_TARGET_URL = "https://hebi.zfcg.henan.gov.cn/hebi/list2"
    
    # 定时任务配置
    DEFAULT_INTERVAL_MIN = 5  # 默认扫描间隔（分钟）
    MIN_INTERVAL_MIN = 1      # 最小扫描间隔（分钟）
    
    # 文件配置
    DATA_DIR = "data"
    CSV_FILE = os.path.join(DATA_DIR, "increment_log.csv")
    LOG_FILE = os.path.join(DATA_DIR, "app.log")
    
    # 浏览器配置
    BROWSER_HEADLESS = True
    BROWSER_TIMEOUT = 8000
    REQUEST_TIMEOUT = 10
    
    # 数据库配置（可选）
    DATABASE_URL = "sqlite:///data/bidding.db"
    
    # 日志配置
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_MAX_BYTES = 10 * 1024 * 1024  # 10MB
    LOG_BACKUP_COUNT = 5
    
    @classmethod
    def get_interval_minutes(cls) -> int:
        """获取扫描间隔（青龙面板版本）"""
        # 青龙面板版本不需要用户输入，直接返回配置值
        return cls.DEFAULT_INTERVAL_MIN
    
    @classmethod
    def ensure_data_dir(cls):
        """确保数据目录存在"""
        os.makedirs(cls.DATA_DIR, exist_ok=True)

# 环境变量覆盖配置
if os.getenv("SCKEY"):
    Config.SCKEY = os.getenv("SCKEY")

if os.getenv("TARGET_URL"):
    Config.TARGET_URL = os.getenv("TARGET_URL")

if os.getenv("INTERVAL_MIN"):
    try:
        Config.DEFAULT_INTERVAL_MIN = int(os.getenv("INTERVAL_MIN"))
    except ValueError:
        pass
