# -*- coding: utf-8 -*-
"""
数据抓取模块
"""

from datetime import datetime
from typing import List
import requests
from bs4 import BeautifulSoup
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from config import Config
from logger import logger, log_function_call
from database import BiddingInfo

class ScraperBase:
    """抓取器基类"""
    
    def __init__(self):
        self.base_url = Config.BASE_URL
        self.target_url = Config.TARGET_URL
    
    def extract_bidding_info(self, **kwargs) -> List[BiddingInfo]:
        """提取招标信息，返回招标信息列表"""
        raise NotImplementedError

class PlaywrightScraper(ScraperBase):
    """Playwright抓取器（适用于JavaScript渲染页面）"""
    
    @log_function_call
    def extract_bidding_info(self) -> List[BiddingInfo]:
        """使用Playwright提取招标信息（前三页）"""
        # 最大重试次数
        max_retries = 3
        retry_count = 0
        all_bidding_infos = []
        
        while retry_count < max_retries:
            try:
                with sync_playwright() as p:
                    # 增加浏览器启动参数，提高稳定性
                    browser = p.chromium.launch(
                        headless=Config.BROWSER_HEADLESS,
                        args=[
                            '--disable-gpu',
                            '--disable-dev-shm-usage',  # 防止内存不足
                            '--disable-setuid-sandbox',
                            '--no-sandbox',  # 在容器环境中可能需要
                            '--single-process',  # 减少资源占用
                            '--disable-extensions',
                            '--disable-features=site-per-process',
                            f'--memory-limit=512',  # 限制内存使用
                        ],
                        # 增加浏览器启动超时
                        timeout=30000,
                    )
                    page = browser.new_page()
                    
                    # 调整超时设置，使用更大的值
                    page.set_default_timeout(30000)  # 30秒
                    page.set_default_navigation_timeout(30000)
                    
                    page.set_extra_http_headers({
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
                    })
                    
                    # 增加页面导航策略
                    page.route('**/*', lambda route: route.continue_())
                
                # 收集当前重试循环中的招标信息
                current_bidding_infos = []
                retry_count += 1
                logger.info(f"重试第 {retry_count}/{max_retries} 次访问网站")
                
                # 首先访问第一页，使用更安全的导航方式
                logger.info("正在访问第一页")
                try:
                    # 尝试不同的wait_until策略
                    navigation_response = page.goto(
                        self.target_url,
                        wait_until="networkidle",  # 使用networkidle更稳定
                        timeout=30000
                    )
                    
                    # 检查页面是否成功加载
                    if not navigation_response or navigation_response.status >= 400:
                        logger.error(f"页面加载失败，状态码: {navigation_response.status if navigation_response else '无响应'}")
                        page.wait_for_timeout(2000)  # 短暂等待后重试
                        continue
                except Exception as e:
                    logger.error(f"页面导航失败: {str(e)}")
                    # 尝试刷新页面
                    try:
                        logger.info("尝试刷新页面...")
                        page.reload(wait_until="networkidle", timeout=30000)
                    except Exception as reload_error:
                        logger.error(f"页面刷新失败: {str(reload_error)}")
                        # 如果当前是最后一次重试，尝试降级策略
                        if retry_count >= max_retries:
                            logger.warning("所有重试都失败，尝试使用更简化的模式继续")
                            # 不抛出异常，继续尝试解析当前页面
                
                # 抓取前三页
                for page_num in range(1, 4):
                    logger.info(f"正在抓取第 {page_num} 页")
                    
                    # 如果不是第一页，需要点击分页按钮
                    if page_num > 1:
                        try:
                             # 等待分页区域加载
                             page.wait_for_selector("div#pager", timeout=5000)
                             
                             # 查找下一页按钮或具体页码按钮
                             next_button = None
                             
                             # 尝试多种分页按钮选择器
                             selectors = [
                                 f"div#pager a[data-page-index='{page_num-1}']",  # 具体页码（data-page-index从0开始）
                                 "div#pager a:has-text('下一页')",  # 下一页按钮
                                 "div#pager li a:has-text('下一页')",  # li中的下一页按钮
                                 f"#pager li a:has-text('{page_num}')",  # 页码文本
                                 "#pager ul li a:has-text('下一页')"
                             ]
                             
                             for selector in selectors:
                                 try:
                                     button = page.locator(selector).first
                                     if button.count() > 0:
                                         next_button = button
                                         logger.info(f"找到分页按钮: {selector}")
                                         break
                                 except Exception as e:
                                     logger.debug(f"选择器 {selector} 失败: {e}")
                                     continue
                             
                             if next_button:
                                 logger.info(f"点击进入第 {page_num} 页")
                                 next_button.click()
                                 # 等待页面加载和内容更新
                                 page.wait_for_timeout(5000)
                                 # 等待列表内容重新加载
                                 try:
                                     page.wait_for_selector("ul#jyinfoList li.list-li", timeout=10000)
                                 except:
                                     logger.warning(f"第 {page_num} 页内容加载超时")
                             else:
                                 logger.warning(f"未找到第 {page_num} 页的分页按钮，停止抓取")
                                 break
                                
                        except Exception as e:
                            logger.error(f"点击第 {page_num} 页分页按钮失败: {str(e)}")
                            break
                    
                    # 等待页面加载完成，等待动态内容
                    try:
                        # 使用更安全的等待方式，增加容错性
                        logger.info(f"第 {page_num} 页：等待页面内容加载...")
                        # 首先尝试等待列表容器
                        try:
                            page.wait_for_selector("ul#jyinfoList", timeout=15000)
                            logger.info(f"第 {page_num} 页：找到列表容器")
                        except Exception as e:
                            logger.warning(f"第 {page_num} 页：未找到列表容器，尝试其他可能的容器: {str(e)}")
                            # 等待页面稳定
                            page.wait_for_timeout(3000)
                        
                        # 等待一段时间让JavaScript执行完成
                        page.wait_for_timeout(5000)
                        
                        # 尝试等待具体的列表项出现
                        try:
                            page.wait_for_selector("ul#jyinfoList li", timeout=10000)
                            logger.info(f"第 {page_num} 页：检测到列表项已加载")
                        except Exception as e:
                            logger.warning(f"第 {page_num} 页：列表项加载超时，但继续尝试解析: {str(e)}")
                            
                    except Exception as e:
                        logger.warning(f"第 {page_num} 页：页面元素加载异常，尝试继续解析: {str(e)}")
                    
                    # 获取页面HTML用于调试
                    page_content = page.content()
                    logger.debug(f"第 {page_num} 页：页面内容长度: {len(page_content)}")
                    
                    # 获取所有列表项（排除表头）
                    items = page.locator("ul#jyinfoList li.list-li").all()
                    logger.info(f"第 {page_num} 页：找到列表项数量: {len(items)}")
                    
                    # 如果没有找到，尝试其他可能的选择器
                    if len(items) == 0:
                        logger.info(f"第 {page_num} 页：尝试其他选择器...")
                        items = page.locator("ul#jyinfoList li").all()
                        logger.info(f"第 {page_num} 页：使用备用选择器找到项目数量: {len(items)}")
                    
                    if not items:
                        logger.warning(f"第 {page_num} 页：未找到任何列表项，跳过此页")
                        continue
                    
                    # 收集当前页面的招标信息
                    page_bidding_infos = []
                    
                    for i, li in enumerate(items):
                        logger.debug(f"第 {page_num} 页：处理第 {i+1} 个列表项")
                        
                        # 获取整个li元素的HTML用于调试
                        li_html = li.inner_html()
                        logger.debug(f"第 {page_num} 页：列表项HTML: {li_html[:200]}...")
                        
                        # 尝试多种可能的选择器
                        title_elem = li.locator(".zbjhname p.info")
                        if title_elem.count() == 0:
                            # 尝试其他可能的选择器
                            title_elem = li.locator(".zbjhname p")
                            if title_elem.count() == 0:
                                title_elem = li.locator(".zbjhname")
                                if title_elem.count() == 0:
                                    title_elem = li.locator("p.info")
                                    if title_elem.count() == 0:
                                        logger.debug(f"第 {page_num} 页：第 {i+1} 项：未找到标题元素")
                                        continue
                        
                        title = title_elem.inner_text().strip()
                        logger.debug(f"第 {page_num} 页：第 {i+1} 项标题: {title}")
                        
                        if title == "招标计划名称" or title == "标题名称" or not title:
                            logger.debug(f"第 {page_num} 页：第 {i+1} 项：跳过表头或空标题")
                            continue
                        
                        # 获取信息类型和发布日期
                        # 尝试从不同的元素中提取信息类型
                        info_type_elem = li.locator(".zbjhtime")
                        if info_type_elem.count() == 0:
                            # 尝试其他可能的信息类型选择器
                            info_type_elem = li.locator("div:nth-child(2)")
                            if info_type_elem.count() == 0:
                                info_type_elem = li.locator("div:last-child")
                        
                        info_type_text = info_type_elem.inner_text().strip() if info_type_elem.count() > 0 else ""
                        logger.debug(f"第 {page_num} 页：第 {i+1} 项信息类型原始文本: {info_type_text}")
                        
                        # 根据提取到的文本确定信息类型
                        if "产权交易" in info_type_text:
                            info_type = "产权交易公告"
                        elif "交易见证" in info_type_text:
                            info_type = "交易见证书"
                        elif "结果公告" in info_type_text:
                            info_type = "结果公告"
                        elif "中标通知" in info_type_text:
                            info_type = "中标通知书"
                        elif "成交公示" in info_type_text:
                            info_type = "成交公示"
                        elif "开评标" in info_type_text:
                            info_type = "开评标信息"
                        elif "中标候选人" in info_type_text:
                            info_type = "中标候选人公示"
                        elif "合同" in info_type_text:
                            if "签订" in info_type_text:
                                info_type = "合同在线签订"
                            else:
                                info_type = "合同公开"
                        elif "采购" in info_type_text and "公告" in info_type_text:
                            info_type = "采购/资审公告"
                        elif "采购文件" in info_type_text:
                            info_type = "采购文件"
                        elif "项目信息" in info_type_text:
                            info_type = "项目信息"
                        elif "土地交易" in info_type_text:
                            info_type = "土地交易公告"
                        elif "交易公告" in info_type_text:
                            info_type = "交易公告"
                        else:
                            info_type = "招标公告"  # 默认类型
                        
                        logger.debug(f"第 {page_num} 页：第 {i+1} 项信息类型: {info_type}")
                        
                        # 尝试从其他元素中获取发布日期
                        # 通常发布日期在另一个位置，或者需要从详情页面获取
                        date_elem = li.locator(".zbjhdate, .date, .time")
                        if date_elem.count() == 0:
                            # 尝试查找包含日期格式的文本
                            all_text = li.inner_text()
                            import re
                            date_pattern = r'\d{4}-\d{2}-\d{2}'
                            date_match = re.search(date_pattern, all_text)
                            if date_match:
                                pub_date = date_match.group()
                            else:
                                pub_date = datetime.now().strftime("%Y-%m-%d")
                        else:
                            pub_date = date_elem.inner_text().strip()
                            # 验证日期格式
                            import re
                            if not re.match(r'\d{4}-\d{2}-\d{2}', pub_date):
                                pub_date = datetime.now().strftime("%Y-%m-%d")
                        
                        logger.debug(f"第 {page_num} 页：第 {i+1} 项发布日期: {pub_date}")
                        
                        # 获取链接
                        link_elem = li.locator("a")
                        href = link_elem.get_attribute("href") if link_elem.count() > 0 else ""
                        link = self.base_url + href if href and not href.startswith("javascript") else ""
                        logger.debug(f"第 {page_num} 页：第 {i+1} 项链接: {link}")
                        
                        bidding_info = BiddingInfo(
                            title=title,
                            info_type=info_type,
                            pub_date=pub_date,
                            link=link,
                            scan_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        )
                        
                        page_bidding_infos.append(bidding_info)
                        logger.info(f"第 {page_num} 页：成功提取招标信息: {title}")
                    
                    # 将当前页面的结果添加到总结果中
                    current_bidding_infos.extend(page_bidding_infos)
                    logger.info(f"第 {page_num} 页：共提取 {len(page_bidding_infos)} 条招标信息")
                
                browser.close()
                
                # 如果本次抓取成功获取到数据，返回结果
                if current_bidding_infos:
                    logger.info(f"PlaywrightScraper 抓取成功，共获取 {len(current_bidding_infos)} 条招标信息")
                    all_bidding_infos = current_bidding_infos
                    break  # 成功后退出重试循环
                
                # 如果还有重试机会，等待一段时间后重试
                if retry_count < max_retries:
                    logger.info(f"本次未获取到数据，将在3秒后重试（{retry_count}/{max_retries}")
                    time.sleep(3)
            except PlaywrightTimeoutError as e:
                logger.error(f"Playwright超时错误 (重试 {retry_count}/{max_retries}): {str(e)}")
                if retry_count < max_retries:
                    logger.info(f"将在3秒后重试...")
                    time.sleep(3)
            except Exception as e:
                logger.error(f"Playwright抓取异常 (重试 {retry_count}/{max_retries}): {str(e)}")
                # 检查是否是页面崩溃错误
                if "Page crashed" in str(e) or "crashed" in str(e).lower():
                    logger.error("检测到页面崩溃错误，这通常是由于资源限制导致的")
                    logger.error("建议：1. 确保青龙容器有足够的内存 2. 检查网络连接 3. 考虑减少抓取页面数量")
                if retry_count < max_retries:
                    logger.info(f"将在5秒后重试...")
                    time.sleep(5)
        
        # 所有重试结束后
        if all_bidding_infos:
            logger.info(f"PlaywrightScraper 经过 {retry_count} 次尝试后抓取成功，共获取 {len(all_bidding_infos)} 条招标信息")
            return all_bidding_infos
        else:
            logger.warning(f"经过 {retry_count} 次尝试后，未找到有效的招标信息")
            # 尝试返回空列表而不是None，以保持程序流程
            return []

class HebiBiddingScraper(ScraperBase):
    """鹤壁政府采购网站抓取器（使用requests + BeautifulSoup）"""
    
    def __init__(self):
        super().__init__()
        self.hebi_base_url = Config.HEBI_ZFCG_BASE_URL
        self.hebi_target_url = Config.HEBI_ZFCG_TARGET_URL
    
    @log_function_call
    def extract_bidding_info(self) -> List[BiddingInfo]:
        """提取鹤壁政府采购网站的招标信息（前三页）"""
        try:
            all_projects = []
            
            # 抓取前三页
            for page in range(1, 4):
                logger.info(f"正在获取鹤壁政府采购网站第 {page} 页...")
                
                # 获取页面内容
                html = self._fetch_page(page)
                if html:
                    projects = self._parse_page(html)
                    all_projects.extend(projects)
                    logger.info(f"第 {page} 页获取到 {len(projects)} 个项目")
                
                # 页面间延迟
                time.sleep(1)
            
            # 转换为BiddingInfo对象
            bidding_infos = []
            for project in all_projects:
                project_date = project.get('pub_date', datetime.now().strftime("%Y-%m-%d"))
                
                # 从项目名称中提取'-'后面的内容作为信息类型
                title = project['title']
                logger.debug(f"处理项目: 原始标题='{title}'")
                if '-' in title:
                    # 分割标题，提取'-'后面的内容作为信息类型
                    title_parts = title.split('-', 1)
                    project_name = title_parts[0].strip()
                    info_type = title_parts[1].strip()
                    logger.info(f"成功从标题提取: 项目名称='{project_name}', 信息类型='{info_type}'")
                else:
                    # 如果标题中没有'-'，使用完整标题作为项目名称，默认信息类型为"招标公告"
                    project_name = title.strip()
                    info_type = "招标公告"  # 默认类型
                    logger.info(f"标题未包含'-'，使用默认信息类型: 项目名称='{project_name}', 信息类型='{info_type}'")
                
                logger.info(f"创建BiddingInfo对象: 标题={title}, 信息类型={info_type}, 发布日期={project_date}")
                bidding_info = BiddingInfo(
                    title=title,
                    info_type=info_type,
                    pub_date=project_date,  # 使用从网页提取的发布日期
                    link=project['link'],
                    scan_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
                logger.info(f"创建BiddingInfo对象: 标题='{bidding_info.title}', 信息类型='{bidding_info.info_type}', 发布日期='{bidding_info.pub_date}'")
                bidding_infos.append(bidding_info)
            
            logger.info(f"HebiBiddingScraper 抓取成功，共获取 {len(bidding_infos)} 条招标信息")
            return bidding_infos
            
        except Exception as e:
            logger.error(f"HebiBiddingScraper 抓取异常: {str(e)}")
            return []
    
    def _fetch_page(self, page_no: int) -> str:
        """获取指定页面的HTML内容"""
        url = f"{self.hebi_target_url}?pageNo={page_no}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        try:
            response = requests.get(url, headers=headers, timeout=Config.REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"获取鹤壁政府采购网站页面 {page_no} 失败: {e}")
            return None
    
    def _parse_page(self, html_content: str) -> List[dict]:
        """解析页面HTML内容，提取项目信息"""
        if not html_content:
            return []
        
        soup = BeautifulSoup(html_content, 'html.parser')
        projects = []
        
        # 选中每个项目 <li>
        items = soup.select('.List2 ul li')
        for item in items:
            try:
                title_tag = item.find('a')
                if not title_tag:
                    continue
                    
                title = title_tag.get_text(strip=True)
                if not title:
                    continue
                    
                link = title_tag['href']
                full_link = f"{self.hebi_base_url}{link}" if link.startswith('/') else link
                
                spans = item.select('span.Blue')
                organization = spans[0].get_text(strip=True) if len(spans) > 0 else '未知'
                view_count = spans[1].get_text(strip=True) if len(spans) > 1 else '0'
                
                # 尝试提取发布日期
                pub_date = datetime.now().strftime("%Y-%m-%d")  # 默认使用当前日期
                
                # 尝试从项目文本中提取日期
                item_text = item.get_text()
                logger.debug(f"项目原始文本: {item_text}")
                import re
                date_pattern = r'\d{4}-\d{2}-\d{2}'
                date_match = re.search(date_pattern, item_text)
                if date_match:
                    pub_date = date_match.group()
                    logger.debug(f"从项目文本中提取到日期: {pub_date}")
                else:
                    # 尝试查找包含日期的元素
                    date_spans = item.select('span')
                    for span in date_spans:
                        span_text = span.get_text()
                        logger.debug(f"检查span元素文本: {span_text}")
                        date_match = re.search(date_pattern, span_text)
                        if date_match:
                            pub_date = date_match.group()
                            logger.debug(f"从span元素中提取到日期: {pub_date}")
                            break
                logger.debug(f"最终确定的发布日期: {pub_date}")
                
                projects.append({
                    'title': title,
                    'link': full_link,
                    'organization': organization,
                    'view_count': view_count,
                    'pub_date': pub_date
                })
                
            except Exception as e:
                logger.debug(f"解析鹤壁政府采购网站项目出错: {e}")
                continue
        
        return projects

# AjaxScraper已删除 - 该方法无法正常工作


# RequestsScraper已删除 - 该方法无法正常工作

class SmartScraper:
    """智能抓取器（支持多个网站监控）"""
    
    def __init__(self):
        logger.debug("初始化SmartScraper")
        self.playwright_scraper = PlaywrightScraper()
        self.hebi_scraper = HebiBiddingScraper()
        logger.debug("SmartScraper初始化完成")
    
    @log_function_call
    def extract_bidding_info(self) -> List[BiddingInfo]:
        """提取招标信息（从多个网站）"""
        logger.debug("开始提取招标信息")
        all_results = []
        
        # 抓取原有网站（鹤壁市公共资源交易中心）
        try:
            logger.debug("准备调用PlaywrightScraper")
            logger.info("使用 PlaywrightScraper 抓取鹤壁市公共资源交易中心数据")
            playwright_result = self.playwright_scraper.extract_bidding_info()
            logger.debug(f"PlaywrightScraper返回 {len(playwright_result)} 条结果")
            
            if playwright_result:
                logger.info(f"PlaywrightScraper 抓取成功，共获取 {len(playwright_result)} 条数据")
                all_results.extend(playwright_result)
            else:
                logger.warning("PlaywrightScraper 未获取到数据")
                
        except Exception as e:
            logger.error(f"PlaywrightScraper 抓取失败: {str(e)}")
        
        # 抓取鹤壁政府采购网站
        try:
            logger.debug("准备调用HebiBiddingScraper")
            logger.info("使用 HebiBiddingScraper 抓取鹤壁政府采购网站数据")
            hebi_result = self.hebi_scraper.extract_bidding_info()
            logger.debug(f"HebiBiddingScraper返回 {len(hebi_result)} 条结果")
            
            if hebi_result:
                logger.info(f"HebiBiddingScraper 抓取成功，共获取 {len(hebi_result)} 条数据")
                all_results.extend(hebi_result)
            else:
                logger.warning("HebiBiddingScraper 未获取到数据")
                
        except Exception as e:
            logger.error(f"HebiBiddingScraper 抓取失败: {str(e)}")
        
        # 返回合并结果
        logger.debug(f"合并结果总数: {len(all_results)}")
        if all_results:
            logger.info(f"SmartScraper 总共抓取成功，共获取 {len(all_results)} 条数据")
            return all_results
        else:
            logger.warning("SmartScraper 未获取到任何数据")
            return []

# 创建全局智能抓取器
smart_scraper = SmartScraper()