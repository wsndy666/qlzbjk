#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
招标信息监控系统 - 青龙面板版本 V2.0
支持定时抓取和定时推送功能
"""

import sys
import os
from datetime import datetime, time
from typing import Optional, List
import argparse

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

def is_working_day() -> bool:
    """判断是否为工作日（周一到周五）"""
    return datetime.now().weekday() < 5

def is_working_hours() -> bool:
    """判断是否在工作时间（8:00-20:00）"""
    current_time = datetime.now().time()
    start_time = time(8, 0)  # 8:00
    end_time = time(20, 0)   # 20:00
    return start_time <= current_time <= end_time

def is_notification_time() -> bool:
    """判断是否为推送时间（9点、10点、12点、16点、20点）"""
    current_time = datetime.now().time()
    notification_times = [
        time(9, 0),   # 9:00
        time(10, 0),  # 10:00
        time(12, 0),  # 12:00
        time(16, 0),  # 16:00
        time(20, 0),  # 20:00
    ]
    
    # 允许在指定时间的前后5分钟内执行推送
    for target_time in notification_times:
        target_datetime = datetime.combine(datetime.now().date(), target_time)
        current_datetime = datetime.now()
        time_diff = abs((current_datetime - target_datetime).total_seconds())
        if time_diff <= 300:  # 5分钟 = 300秒
            return True
    return False

class BiddingMonitorV2:
    """招标监控系统 V2.0 - 支持定时抓取和推送"""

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
    def scrape_only(self) -> bool:
        """仅抓取数据，不推送通知"""
        try:
            logger.info("开始抓取招标信息（仅保存数据）...")
            
            # 抓取招标信息
            bidding_data = smart_scraper.extract_bidding_info()
            
            if not bidding_data:
                logger.warning("未抓取到任何招标信息")
                return False
            
            logger.info(f"成功抓取到 {len(bidding_data)} 条招标信息")
            
            # 处理新增数据（仅保存，不推送）
            new_count = 0
            for data in bidding_data:
                try:
                    # 确保data是BiddingInfo对象
                    if not isinstance(data, BiddingInfo):
                        logger.error(f"数据类型错误: 期望BiddingInfo，实际为{type(data)}")
                        continue
                    
                    bidding_info = data
                    
                    # 检查是否为新数据
                    if not db_manager.is_duplicate(bidding_info.title, bidding_info.pub_date):
                        # 保存到数据库（不标记为已通知）
                        new_id = db_manager.insert_bidding_info(bidding_info)
                        if new_id:
                            new_count += 1
                            logger.info(f"发现新招标信息（已保存）: {bidding_info.title}")
                        else:
                            logger.error(f"保存招标信息失败: {bidding_info.title}")
                    
                except Exception as e:
                    logger.error(f"处理招标信息时出错: {str(e)}")
                    continue
            
            if new_count > 0:
                logger.info(f"本次抓取发现并保存了 {new_count} 条新招标信息")
            else:
                logger.info("本次抓取未发现新的招标信息")
            
            return True
            
        except Exception as e:
            logger.error(f"抓取过程中发生错误: {str(e)}")
            return False

    @log_function_call
    def notify_only(self) -> bool:
        """仅推送未通知的新增项目"""
        try:
            logger.info("开始推送未通知的招标信息...")
            
            # 获取未通知的招标信息
            unnotified_items = self._get_unnotified_items()
            
            if not unnotified_items:
                logger.info("没有需要推送的新招标信息")
                return True
            
            logger.info(f"发现 {len(unnotified_items)} 条未推送的招标信息")
            
            # 推送通知
            success_count = 0
            for item in unnotified_items:
                try:
                    platform = get_platform_name(item.link)
                    notification_success = notification_manager.send_notification(
                        title=item.title,
                        url=item.link,
                        date=item.pub_date,
                        info_type=item.info_type,
                        platform=platform
                    )
                    
                    if notification_success:
                        # 标记为已通知
                        db_manager.mark_as_notified(item.id)
                        success_count += 1
                        logger.info(f"通知发送成功: {item.title}")
                    else:
                        logger.warning(f"通知发送失败: {item.title}")
                        
                except Exception as e:
                    logger.error(f"推送招标信息时出错: {str(e)}")
                    continue
            
            logger.info(f"推送完成: {success_count}/{len(unnotified_items)} 条信息推送成功")
            return success_count > 0
            
        except Exception as e:
            logger.error(f"推送过程中发生错误: {str(e)}")
            return False

    def _get_unnotified_items(self) -> List[BiddingInfo]:
        """获取未通知的招标信息"""
        try:
            # 读取所有招标信息，筛选未通知的
            all_items = db_manager.get_bidding_info_list(limit=1000)
            unnotified_items = [item for item in all_items if not item.is_notified]
            
            # 按创建时间排序，最新的在前
            unnotified_items.sort(key=lambda x: x.created_at, reverse=True)
            
            return unnotified_items
            
        except Exception as e:
            logger.error(f"获取未通知项目失败: {str(e)}")
            return []

    @log_function_call
    def scan_and_process(self) -> bool:
        """扫描并处理新的招标信息（兼容旧版本）"""
        try:
            logger.info("开始扫描招标信息（兼容模式）...")
            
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
                        continue
                    
                    bidding_info = data
                    
                    # 检查是否为新数据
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
    """主函数 - 支持多种运行模式"""
    parser = argparse.ArgumentParser(description='招标监控系统 V2.0')
    parser.add_argument('--mode', choices=['auto', 'scrape', 'notify', 'legacy'], 
                       default='auto', help='运行模式')
    parser.add_argument('--force', action='store_true', 
                       help='强制执行（忽略时间检查）')
    
    args = parser.parse_args()
    
    try:
        logger.info(f"=== 招标监控系统 V2.0 启动 (模式: {args.mode}) ===")
        
        # 创建监控实例
        monitor = BiddingMonitorV2()
        
        success = False
        
        if args.mode == 'auto':
            # 自动模式：根据时间自动判断执行抓取还是推送
            if not is_working_day() and not args.force:
                logger.info("非工作日，跳过执行")
                sys.exit(0)
            
            if is_notification_time() or args.force:
                # 推送时间：执行推送
                logger.info("当前为推送时间，执行推送任务")
                success = monitor.notify_only()
            elif is_working_hours() or args.force:
                # 工作时间：执行抓取
                logger.info("当前为工作时间，执行抓取任务")
                success = monitor.scrape_only()
            else:
                logger.info("当前不在工作时间，跳过执行")
                sys.exit(0)
                
        elif args.mode == 'scrape':
            # 仅抓取模式
            success = monitor.scrape_only()
            
        elif args.mode == 'notify':
            # 仅推送模式
            success = monitor.notify_only()
            
        elif args.mode == 'legacy':
            # 兼容旧版本模式（抓取并立即推送）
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