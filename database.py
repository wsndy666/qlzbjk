# -*- coding: utf-8 -*-
"""
数据库模块（CSV格式）
"""

import csv
import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, asdict
from config import Config
from logger import logger, log_function_call

@dataclass
class BiddingInfo:
    """招标信息数据模型"""
    title: str
    info_type: str
    pub_date: str
    link: str
    scan_time: str
    id: Optional[int] = None
    is_notified: bool = False
    created_at: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def to_csv_row(self) -> List[str]:
        """转换为CSV行数据"""
        return [
            str(self.id or ''),
            self.title,
            self.info_type,
            self.pub_date,
            self.link,
            self.scan_time,
            str(self.is_notified),
            self.created_at
        ]
    
    @classmethod
    def from_csv_row(cls, row: List[str]) -> 'BiddingInfo':
        """从CSV行数据创建对象"""
        return cls(
            id=int(row[0]) if row[0] else None,
            title=row[1],
            info_type=row[2],
            pub_date=row[3],
            link=row[4],
            scan_time=row[5],
            is_notified=row[6].lower() == 'true',
            created_at=row[7]
        )
    
    @classmethod
    def get_csv_headers(cls) -> List[str]:
        """获取CSV表头"""
        return ['id', 'title', 'info_type', 'pub_date', 'link', 'scan_time', 'is_notified', 'created_at']

class DatabaseManager:
    """CSV数据库管理器"""
    
    def __init__(self, csv_path: str = None):
        if csv_path is None:
            Config.ensure_data_dir()
            # 将数据库文件改为CSV文件
            csv_path = os.path.join(Config.DATA_DIR, "bidding_data.csv")
        
        self.csv_path = csv_path
        self._next_id = 1
        self._init_csv_file()
    
    @log_function_call
    def _init_csv_file(self):
        """初始化CSV文件"""
        try:
            # 如果文件不存在，创建并写入表头
            if not os.path.exists(self.csv_path):
                with open(self.csv_path, 'w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerow(BiddingInfo.get_csv_headers())
                logger.info(f"CSV文件初始化完成: {self.csv_path}")
            else:
                # 如果文件存在，读取最大ID以便生成新ID
                self._load_next_id()
                logger.info(f"CSV文件已存在: {self.csv_path}")
                
        except Exception as e:
            logger.error(f"CSV文件初始化失败: {str(e)}")
            raise
    
    def _load_next_id(self):
        """加载下一个可用ID"""
        try:
            max_id = 0
            with open(self.csv_path, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                next(reader)  # 跳过表头
                for row in reader:
                    if row and row[0]:  # 检查ID列不为空
                        try:
                            current_id = int(row[0])
                            max_id = max(max_id, current_id)
                        except ValueError:
                            continue
            self._next_id = max_id + 1
        except Exception as e:
            logger.warning(f"加载最大ID失败: {str(e)}，使用默认值1")
            self._next_id = 1
    
    @log_function_call
    def insert_bidding_info(self, info: BiddingInfo) -> Optional[int]:
        """插入招标信息"""
        try:
            # 检查是否重复
            if self.is_duplicate(info.title, info.pub_date):
                logger.debug(f"招标信息已存在，跳过插入: {info.title}")
                return None
            
            # 分配新ID
            info.id = self._next_id
            self._next_id += 1
            
            # 追加到CSV文件
            with open(self.csv_path, 'a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(info.to_csv_row())
            
            logger.info(f"插入新招标信息: {info.title}")
            return info.id
                    
        except Exception as e:
            logger.error(f"插入招标信息失败: {str(e)}")
            return None
    
    @log_function_call
    def get_latest_bidding_info(self) -> Optional[BiddingInfo]:
        """获取最新的招标信息"""
        try:
            latest_info = None
            latest_time = None
            
            with open(self.csv_path, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                next(reader)  # 跳过表头
                
                for row in reader:
                    if len(row) >= 8:  # 确保行数据完整
                        try:
                            info = BiddingInfo.from_csv_row(row)
                            # 比较创建时间
                            if latest_time is None or info.created_at > latest_time:
                                latest_time = info.created_at
                                latest_info = info
                        except (ValueError, IndexError):
                            continue
            
            return latest_info
                
        except Exception as e:
            logger.error(f"获取最新招标信息失败: {str(e)}")
            return None
    
    @log_function_call
    def mark_as_notified(self, info_id: int) -> bool:
        """标记为已通知"""
        try:
            # 读取所有数据
            rows = []
            updated = False
            
            with open(self.csv_path, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                headers = next(reader)  # 保存表头
                rows.append(headers)
                
                for row in reader:
                    if len(row) >= 8 and row[0] == str(info_id):
                        # 更新is_notified字段（索引6）
                        row[6] = 'True'
                        updated = True
                    rows.append(row)
            
            if updated:
                # 重写整个文件
                with open(self.csv_path, 'w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerows(rows)
                
                logger.debug(f"标记招标信息为已通知: ID={info_id}")
                return True
            
            return False
                
        except Exception as e:
            logger.error(f"标记通知状态失败: {str(e)}")
            return False
    
    @log_function_call
    def get_bidding_info_list(self, limit: int = 100) -> List[BiddingInfo]:
        """获取招标信息列表"""
        try:
            info_list = []
            
            with open(self.csv_path, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                next(reader)  # 跳过表头
                
                for row in reader:
                    if len(row) >= 8:  # 确保行数据完整
                        try:
                            info = BiddingInfo.from_csv_row(row)
                            info_list.append(info)
                        except (ValueError, IndexError):
                            continue
            
            # 按创建时间降序排序并限制数量
            info_list.sort(key=lambda x: x.created_at, reverse=True)
            return info_list[:limit]
                
        except Exception as e:
            logger.error(f"获取招标信息列表失败: {str(e)}")
            return []
    
    @log_function_call
    def is_duplicate(self, title: str, pub_date: str) -> bool:
        """检查是否为重复信息"""
        try:
            with open(self.csv_path, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                next(reader)  # 跳过表头
                
                for row in reader:
                    if len(row) >= 8:  # 确保行数据完整
                        try:
                            # 比较标题（索引1）和发布日期（索引3）
                            if row[1] == title and row[3] == pub_date:
                                return True
                        except IndexError:
                            continue
            
            return False
                
        except Exception as e:
            logger.error(f"检查重复信息失败: {str(e)}")
            return False
    
    @log_function_call
    def cleanup_old_records(self, days: int = 30) -> int:
        """清理旧记录"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # 读取所有数据
            rows = []
            deleted_count = 0
            
            with open(self.csv_path, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                headers = next(reader)  # 保存表头
                rows.append(headers)
                
                for row in reader:
                    if len(row) >= 8:  # 确保行数据完整
                        try:
                            # 解析创建时间（索引7）
                            created_at = datetime.fromisoformat(row[7])
                            if created_at >= cutoff_date:
                                rows.append(row)  # 保留新记录
                            else:
                                deleted_count += 1  # 计数删除的记录
                        except (ValueError, IndexError):
                            rows.append(row)  # 保留无法解析的记录
                    else:
                        rows.append(row)  # 保留不完整的记录
            
            # 重写文件
            with open(self.csv_path, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerows(rows)
            
            if deleted_count > 0:
                logger.info(f"清理了 {deleted_count} 条旧记录")
            
            return deleted_count
                
        except Exception as e:
            logger.error(f"清理旧记录失败: {str(e)}")
            return 0

# 创建全局数据库管理器
db_manager = DatabaseManager("bidding_info.csv")