# -*- coding: utf-8 -*-
"""
通知系统模块
"""

import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from config import Config
from logger import logger, log_function_call

class NotificationProvider(ABC):
    """通知提供者抽象基类"""
    
    @abstractmethod
    def send(self, title: str, content: str, **kwargs) -> bool:
        """发送通知"""
        pass

class ServerChanProvider(NotificationProvider):
    """Server酱微信通知提供者"""
    
    def __init__(self, sckey: str):
        self.sckey = sckey
        self.api_url = Config.WECHAT_API_URL
    
    @log_function_call
    def send(self, title: str, content: str, **kwargs) -> bool:
        """发送微信通知"""
        try:
            url = f"{self.api_url}/{self.sckey}.send"
            data = {
                "title": title,
                "desp": content
            }
            
            response = requests.post(url, data=data, timeout=Config.REQUEST_TIMEOUT)
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    if isinstance(result, dict) and result.get("code") == 0:
                        logger.info(f"微信通知发送成功: {title}")
                        return True
                    else:
                        logger.error(f"微信通知发送失败: {result.get('message', '未知错误') if isinstance(result, dict) else '响应格式错误'}")
                        return False
                except ValueError as e:
                    logger.error(f"微信通知响应解析失败: {str(e)}")
                    logger.error(f"响应内容: {response.text}")
                    return False
            else:
                logger.error(f"微信通知请求失败，状态码: {response.status_code}")
                return False
                
        except requests.RequestException as e:
            logger.error(f"微信通知网络请求异常: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"微信通知发送异常: {str(e)}")
            return False

class EmailProvider(NotificationProvider):
    """邮件通知提供者"""
    
    def __init__(self, smtp_server: str, smtp_port: int, username: str, password: str):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
    
    @log_function_call
    def send(self, title: str, content: str, to_email: str = None, **kwargs) -> bool:
        """发送邮件通知"""
        try:
            if not to_email:
                to_email = self.username
            
            msg = MIMEMultipart()
            msg['From'] = self.username
            msg['To'] = to_email
            msg['Subject'] = title
            
            msg.attach(MIMEText(content, 'html', 'utf-8'))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            
            logger.info(f"邮件通知发送成功: {title}")
            return True
            
        except Exception as e:
            logger.error(f"邮件通知发送异常: {str(e)}")
            return False

class NotificationManager:
    """通知管理器"""
    
    def __init__(self):
        self.providers = []
        self._setup_default_providers()
    
    def _setup_default_providers(self):
        """设置默认通知提供者"""
        # 添加Server酱微信通知
        if Config.SCKEY and Config.SCKEY != "SCTxxxxx.send":
            self.add_provider(ServerChanProvider(Config.SCKEY))
    
    def add_provider(self, provider: NotificationProvider):
        """添加通知提供者"""
        self.providers.append(provider)
        logger.info(f"添加通知提供者: {provider.__class__.__name__}")
    
    def send_notification(self, title: str, url: str, date: str, info_type: str, platform: str = "未知平台") -> bool:
        """发送通知到所有提供者"""
        
        # 检查标题是否包含"淇县"，如果包含则在标题前添加"重要提示"
        notification_title = title
        if "淇县" in title:
            notification_title = f"重要提示：{title}"
            logger.info(f"检测到包含'淇县'的项目，已添加重要提示: {title}")
        
        content = self._format_content(url, date, info_type, platform)
        
        success_count = 0
        for provider in self.providers:
            try:
                if provider.send(notification_title, content):
                    success_count += 1
            except Exception as e:
                logger.error(f"通知提供者 {provider.__class__.__name__} 发送失败: {str(e)}")
        
        total_providers = len(self.providers)
        if success_count > 0:
            logger.info(f"通知发送完成: {success_count}/{total_providers} 个提供者成功")
            return True
        else:
            logger.error("所有通知提供者发送失败")
            return False
    
    def _format_content(self, url: str, date: str, info_type: str, platform: str) -> str:
        """格式化通知内容（适配Server酱格式）"""
        # 使用Markdown格式，确保每个信息项都正确换行
        return f"# {info_type}\n\n**信息类型：** {info_type}\n\n**发布平台：** {platform}\n\n**发布日期：** {date}\n\n**详情链接：** [打开链接]({url})\n\n---\n\n招标信息监控系统自动推送"

# 创建全局通知管理器
notification_manager = NotificationManager()