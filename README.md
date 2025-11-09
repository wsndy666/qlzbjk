# 招标信息监控系统

一个优化的招标信息自动监控和通知系统，支持定时抓取网页数据并通过多种方式发送通知。

## 功能特性

### 🚀 核心功能
- **Playwright抓取**: 使用Playwright浏览器自动化技术，支持JavaScript渲染页面和分页抓取
- **定时监控**: 可配置的定时扫描间隔，持续监控目标网站
- **多种通知**: 支持微信（Server酱）、邮件等多种通知方式
- **数据去重**: 智能识别重复数据，避免重复通知
- **数据持久化**: 使用SQLite数据库存储，替代CSV文件

### 📊 监控管理
- **Web界面**: 提供直观的Web监控界面
- **日志系统**: 完整的日志记录和轮转机制
- **错误处理**: 完善的异常捕获和恢复机制
- **数据清理**: 自动清理过期数据

### ⚙️ 配置管理
- **配置分离**: 独立的配置文件，便于管理
- **环境变量**: 支持环境变量覆盖配置
- **灵活部署**: 支持多种部署方式

## 项目结构

```
招标抓取/
├── main.py              # 主程序入口
├── config.py            # 配置管理
├── logger.py            # 日志系统
├── database.py          # 数据库管理
├── scraper.py           # 数据抓取模块
├── notification.py      # 通知系统
├── web_interface.py     # Web监控界面
├── requirements.txt     # 依赖包列表
├── README.md           # 项目说明
├── data/               # 数据目录
│   ├── bidding.db      # SQLite数据库
│   └── app.log         # 日志文件
└── .venv/              # 虚拟环境
```

## 快速开始

### 1. 环境准备

```bash
# 激活虚拟环境
.venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 安装Playwright浏览器
playwright install chromium
```

### 2. 配置设置

编辑 `config.py` 文件，修改以下配置：

```python
# 微信推送配置
SCKEY = "你的Server酱密钥"  # 替换为实际密钥

# 抓取目标
TARGET_URL = "目标网站URL"  # 根据需要修改
```

### 3. 运行系统

```bash
# 启动主监控程序
python main.py

# 启动Web界面（可选）
python web_interface.py
```

## 使用说明

### 主程序使用

1. 运行 `python main.py`
2. 输入扫描间隔（分钟）
3. 系统开始自动监控和通知
4. 按 `Ctrl+C` 退出

### Web界面使用

1. 运行 `python web_interface.py`
2. 浏览器访问 `http://localhost:5000`
3. 查看监控状态和历史数据
4. 支持数据导出和清理功能

## 配置说明

### 基础配置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| SCKEY | Server酱密钥 | 需要配置 |
| TARGET_URL | 监控目标URL | 河北省网站 |
| DEFAULT_INTERVAL_MIN | 默认扫描间隔 | 5分钟 |
| DATABASE_URL | 数据库路径 | sqlite:///data/bidding.db |

### 环境变量

可以通过环境变量覆盖配置：

```bash
set SCKEY=你的密钥
set TARGET_URL=目标URL
set INTERVAL_MIN=10
python main.py
```

## 通知配置

### Server酱微信通知

1. 访问 [Server酱官网](https://sct.ftqq.com/)
2. 登录并获取SCKEY
3. 在 `config.py` 中配置SCKEY

### 邮件通知（可选）

```python
# 在notification.py中添加邮件提供者
email_provider = EmailProvider(
    smtp_server="smtp.gmail.com",
    smtp_port=587,
    username="your_email@gmail.com",
    password="your_password"
)
notification_manager.add_provider(email_provider)
```

## 数据管理

### 数据库结构

```sql
CREATE TABLE bidding_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    info_type TEXT NOT NULL,
    pub_date TEXT NOT NULL,
    link TEXT NOT NULL UNIQUE,
    scan_time TEXT NOT NULL,
    is_notified BOOLEAN DEFAULT FALSE,
    created_at TEXT NOT NULL
);
```

### 数据清理

```python
# 清理30天前的数据
db_manager.cleanup_old_records(30)
```

## 日志管理

- 日志文件：`data/app.log`
- 自动轮转：10MB/文件，保留5个备份
- 日志级别：INFO（控制台）、DEBUG（文件）

## 部署建议

### Windows服务部署

1. 使用 `nssm` 创建Windows服务
2. 设置自动启动
3. 配置日志输出

### 定时任务部署

1. 使用Windows任务计划程序
2. 设置开机自启动
3. 配置失败重试

## 故障排除

### 常见问题

1. **抓取失败**
   - 检查网络连接
   - 确认目标网站可访问
   - 查看日志文件详细错误

2. **通知失败**
   - 验证SCKEY是否正确
   - 检查网络连接
   - 查看通知提供者状态

3. **数据库错误**
   - 检查data目录权限
   - 确认磁盘空间充足
   - 查看数据库文件是否损坏

### 日志查看

```bash
# 查看最新日志
tail -f data/app.log

# 查看错误日志
findstr "ERROR" data/app.log
```

## 开发说明

### 添加新的通知提供者

```python
class CustomProvider(NotificationProvider):
    def send(self, title: str, content: str, **kwargs) -> bool:
        # 实现自定义通知逻辑
        pass

# 注册提供者
notification_manager.add_provider(CustomProvider())
```

### 扩展抓取功能

项目使用Playwright作为唯一的抓取方式，如需扩展功能可以：
- 修改PlaywrightScraper类添加新的页面解析逻辑
- 调整分页处理机制
- 添加新的数据提取规则

## 更新日志

### v2.1.0 (清理版)
- ✅ 删除无效的AjaxScraper和RequestsScraper抓取器
- ✅ 简化SmartScraper，专注于Playwright抓取
- ✅ 清理未使用的依赖包（requests、parsel）
- ✅ 删除临时分析和测试脚本文件
- ✅ 优化代码结构，提高维护性
- ✅ 更新文档，反映实际项目状态

### v2.0.0 (优化版)
- ✅ 重构代码结构，模块化设计
- ✅ 添加数据库支持，替代CSV存储
- ✅ 完善日志系统和错误处理
- ✅ 支持多种通知方式
- ✅ 添加Web监控界面
- ✅ 智能抓取器，自动选择最佳方案
- ✅ 数据去重和验证机制
- ✅ 配置文件分离

### v1.0.0 (原始版)
- 基础的定时抓取功能
- Server酱微信通知
- CSV文件存储

## 许可证

本项目采用 MIT 许可证。

## 贡献

欢迎提交Issue和Pull Request来改进项目。

## 联系方式

如有问题或建议，请通过以下方式联系：
- 创建GitHub Issue
- 发送邮件至项目维护者