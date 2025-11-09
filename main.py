#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
招标信息监控系统 - 青龙面板版本
单次执行模式，适配青龙面板定时任务
"""

import sys
import os
from datetime import datetime
from typing import Optional

# 导入自定义模块
from config import Config
from logger import logger, log_function_call
from database import db_manager, BiddingInfo
from notification import notification_manager
from scraper import smart_scraper

def get_platform_name(url: str) -> str:
    """根据URL判断信息发布平台"""
    if "ggzy.hebi.gov.cn" in url:
        return "鹤壁市公共资源交易中心"
    elif "hebi.zfcg.henan.gov.cn" in url:
        return "河南省政府采购网(鹤壁)"
    else:
        return "未知平台"

class BiddingMonitor:
    """招标监控系统 - 青龙面板版本"""

    def __init__(self):
        """初始化监控系统"""
        self._initialize_system()

    def _initialize_system(self):
        """初始化系统"""
        try:
            # 确保数据目录存在
            Config.ensure_data_dir()

            # 测试数据库连接
            latest_info = db_manager.get_latest_bidding_info()
            if latest_info:
                logger.info(f"数据库连接正常，最新记录: {latest_info.title}")
            else:
                logger.info("数据库连接正常，暂无历史记录")

            # 测试通知系统
            if notification_manager.providers:
                logger.info(f"通知系统已配置 {len(notification_manager.providers)} 个提供者")
            else:
                logger.warning("未配置任何通知提供者")

            logger.info("系统初始化完成")

        except Exception as e:
            logger.error(f"系统初始化失败: {str(e)}")
            raise

    @log_function_call
    def scan_and_process(self) -> bool:
        """扫描并处理新的招标信息（单次执行）"""
        try:
            logger.info("开始扫描招标信息...")
            
            # 抓取招标信息
            bidding_data = smart_scraper.extract_bidding_info()
            
            if not bidding_data:
                logger.warning("未抓取到任何招标信息")
                return False
            
            logger.info(f"成功抓取到 {len(bidding_data)} 条招标信息")
            
            # 处理新增数据
            new_count = 0
            for data in bidding_data:
                try:
                    # 确保data是BiddingInfo对象
                    if not isinstance(data, BiddingInfo):
                        logger.error(f"数据类型错误: 期望BiddingInfo，实际为{type(data)}")
                        logger.error(f"数据内容: {data}")
                        continue
                    
                    # data已经是BiddingInfo对象，直接使用即可
                    bidding_info = data
                    
                    # 检查是否为新数据（通过检查是否重复来判断）
                    if not db_manager.is_duplicate(bidding_info.title, bidding_info.pub_date):
                        # 保存到数据库
                        new_id = db_manager.insert_bidding_info(bidding_info)
                        if new_id:
                            new_count += 1
                            logger.info(f"发现新招标信息: {bidding_info.title}")
                            
                            # 发送通知
                            platform = get_platform_name(bidding_info.link)
                            notification_success = notification_manager.send_notification(
                                title=bidding_info.title,
                                url=bidding_info.link,
                                date=bidding_info.pub_date,
                                info_type=bidding_info.info_type,
                                platform=platform
                            )
                            
                            if notification_success:
                                # 标记为已通知
                                db_manager.mark_as_notified(new_id)
                                logger.info(f"通知发送成功: {bidding_info.title}")
                            else:
                                logger.warning(f"通知发送失败: {bidding_info.title}")
                        else:
                            logger.error(f"保存招标信息失败: {bidding_info.title}")
                    
                except Exception as e:
                    logger.error(f"处理招标信息时出错: {str(e)}")
                    logger.error(f"错误类型: {type(e).__name__}")
                    logger.error(f"数据类型: {type(data)}")
                    logger.error(f"数据内容: {data}")
                    import traceback
                    logger.error(f"错误堆栈: {traceback.format_exc()}")
                    continue
            
            if new_count > 0:
                logger.info(f"本次扫描发现 {new_count} 条新招标信息")
            else:
                logger.info("本次扫描未发现新的招标信息")
            
            return True
            
        except Exception as e:
            logger.error(f"扫描处理过程中发生错误: {str(e)}")
            return False

    @log_function_call
    def cleanup_old_data(self, days: int = 30):
        """清理旧数据"""
        try:
            deleted_count = db_manager.cleanup_old_records(days)
            if deleted_count > 0:
                logger.info(f"清理了 {deleted_count} 条 {days} 天前的旧记录")
        except Exception as e:
            logger.error(f"清理旧数据失败: {str(e)}")

def main():
    """主函数 - 青龙面板版本"""
    try:
        logger.info("=== 招标监控系统启动 (青龙面板版本) ===")
        
        # 创建监控实例
        monitor = BiddingMonitor()
        
        # 执行单次扫描
        success = monitor.scan_and_process()
        
        # 清理旧数据（可选）
        monitor.cleanup_old_data(30)
        
        if success:
            logger.info("=== 招标监控任务执行完成 ===")
            sys.exit(0)
        else:
            logger.error("=== 招标监控任务执行失败 ===")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"程序运行异常: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
