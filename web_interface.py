#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web监控界面
提供简单的Web界面用于查看监控状态和历史数据
"""

import json
from datetime import datetime
from flask import Flask, render_template_string, jsonify, request
from database import db_manager
from logger import logger
from config import Config

app = Flask(__name__)

# HTML模板
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>招标信息监控系统</title>
    <style>
        body {
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            text-align: center;
        }
        .stats {
            display: flex;
            justify-content: space-around;
            padding: 20px;
            background: #f8f9fa;
            border-bottom: 1px solid #dee2e6;
        }
        .stat-item {
            text-align: center;
        }
        .stat-number {
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }
        .stat-label {
            color: #6c757d;
            margin-top: 5px;
        }
        .controls {
            padding: 20px;
            border-bottom: 1px solid #dee2e6;
        }
        .btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            margin-right: 10px;
        }
        .btn:hover {
            background: #5a6fd8;
        }
        .table-container {
            padding: 20px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #dee2e6;
        }
        th {
            background-color: #f8f9fa;
            font-weight: bold;
        }
        tr:hover {
            background-color: #f8f9fa;
        }
        .status-notified {
            color: #28a745;
            font-weight: bold;
        }
        .status-pending {
            color: #ffc107;
            font-weight: bold;
        }
        .link {
            color: #667eea;
            text-decoration: none;
        }
        .link:hover {
            text-decoration: underline;
        }
        .loading {
            text-align: center;
            padding: 20px;
            color: #6c757d;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>招标信息监控系统</h1>
            <p>实时监控招标信息，自动推送更新</p>
        </div>
        
        <div class="stats">
            <div class="stat-item">
                <div class="stat-number" id="total-count">-</div>
                <div class="stat-label">总记录数</div>
            </div>
            <div class="stat-item">
                <div class="stat-number" id="today-count">-</div>
                <div class="stat-label">今日新增</div>
            </div>
            <div class="stat-item">
                <div class="stat-number" id="notified-count">-</div>
                <div class="stat-label">已通知</div>
            </div>
            <div class="stat-item">
                <div class="stat-number" id="last-update">-</div>
                <div class="stat-label">最后更新</div>
            </div>
        </div>
        
        <div class="controls">
            <button class="btn" onclick="refreshData()">刷新数据</button>
            <button class="btn" onclick="exportData()">导出数据</button>
            <button class="btn" onclick="clearOldData()">清理旧数据</button>
        </div>
        
        <div class="table-container">
            <h3>最新招标信息</h3>
            <div id="loading" class="loading">正在加载数据...</div>
            <table id="data-table" style="display: none;">
                <thead>
                    <tr>
                        <th>标题</th>
                        <th>信息类型</th>
                        <th>发布日期</th>
                        <th>扫描时间</th>
                        <th>通知状态</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody id="table-body">
                </tbody>
            </table>
        </div>
    </div>
    
    <script>
        function refreshData() {
            document.getElementById('loading').style.display = 'block';
            document.getElementById('data-table').style.display = 'none';
            
            fetch('/api/data')
                .then(response => response.json())
                .then(data => {
                    updateStats(data.stats);
                    updateTable(data.records);
                    document.getElementById('loading').style.display = 'none';
                    document.getElementById('data-table').style.display = 'table';
                })
                .catch(error => {
                    console.error('Error:', error);
                    document.getElementById('loading').innerHTML = '数据加载失败';
                });
        }
        
        function updateStats(stats) {
            document.getElementById('total-count').textContent = stats.total_count;
            document.getElementById('today-count').textContent = stats.today_count;
            document.getElementById('notified-count').textContent = stats.notified_count;
            document.getElementById('last-update').textContent = stats.last_update;
        }
        
        function updateTable(records) {
            const tbody = document.getElementById('table-body');
            tbody.innerHTML = '';
            
            records.forEach(record => {
                const row = document.createElement('tr');
                const statusClass = record.is_notified ? 'status-notified' : 'status-pending';
                const statusText = record.is_notified ? '已通知' : '待通知';
                
                row.innerHTML = `
                    <td title="${record.title}">${record.title.length > 50 ? record.title.substring(0, 50) + '...' : record.title}</td>
                    <td>${record.info_type}</td>
                    <td>${record.pub_date}</td>
                    <td>${record.scan_time}</td>
                    <td class="${statusClass}">${statusText}</td>
                    <td><a href="${record.link}" target="_blank" class="link">查看详情</a></td>
                `;
                tbody.appendChild(row);
            });
        }
        
        function exportData() {
            window.open('/api/export', '_blank');
        }
        
        function clearOldData() {
            if (confirm('确定要清理30天前的旧数据吗？')) {
                fetch('/api/cleanup', {method: 'POST'})
                    .then(response => response.json())
                    .then(data => {
                        alert(`清理完成，删除了 ${data.deleted_count} 条记录`);
                        refreshData();
                    })
                    .catch(error => {
                        console.error('Error:', error);
                        alert('清理失败');
                    });
            }
        }
        
        // 页面加载时自动刷新数据
        document.addEventListener('DOMContentLoaded', function() {
            refreshData();
            // 每30秒自动刷新一次
            setInterval(refreshData, 30000);
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """主页"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/data')
def get_data():
    """获取数据API"""
    try:
        # 获取最新记录
        records = db_manager.get_bidding_info_list(limit=50)
        
        # 统计信息
        total_count = len(db_manager.get_bidding_info_list(limit=1000))  # 简单统计
        today = datetime.now().strftime('%Y-%m-%d')
        today_count = len([r for r in records if r.scan_time.startswith(today)])
        notified_count = len([r for r in records if r.is_notified])
        
        last_update = records[0].scan_time if records else "无数据"
        
        return jsonify({
            'stats': {
                'total_count': total_count,
                'today_count': today_count,
                'notified_count': notified_count,
                'last_update': last_update
            },
            'records': [
                {
                    'id': r.id,
                    'title': r.title,
                    'info_type': r.info_type,
                    'pub_date': r.pub_date,
                    'link': r.link,
                    'scan_time': r.scan_time,
                    'is_notified': r.is_notified
                }
                for r in records
            ]
        })
    except Exception as e:
        logger.error(f"获取数据API异常: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export')
def export_data():
    """导出数据API"""
    try:
        records = db_manager.get_bidding_info_list(limit=1000)
        
        # 生成CSV内容
        csv_content = "标题,信息类型,发布日期,链接,扫描时间,通知状态\n"
        for record in records:
            status = "已通知" if record.is_notified else "未通知"
            csv_content += f'"{record.title}","{record.info_type}","{record.pub_date}","{record.link}","{record.scan_time}","{status}"\n'
        
        from flask import Response
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename=bidding_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'}
        )
    except Exception as e:
        logger.error(f"导出数据API异常: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/cleanup', methods=['POST'])
def cleanup_data():
    """清理数据API"""
    try:
        deleted_count = db_manager.cleanup_old_records(30)
        return jsonify({'deleted_count': deleted_count})
    except Exception as e:
        logger.error(f"清理数据API异常: {str(e)}")
        return jsonify({'error': str(e)}), 500

def run_web_interface(host='127.0.0.1', port=5000, debug=False):
    """运行Web界面"""
    logger.info(f"启动Web界面: http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)

if __name__ == '__main__':
    # 添加Flask依赖到requirements.txt
    try:
        with open('requirements.txt', 'a', encoding='utf-8') as f:
            f.write('\n# Web界面\nflask>=2.3.0\n')
    except:
        pass
    
    run_web_interface(debug=True)