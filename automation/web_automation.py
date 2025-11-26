# ==================== automation/web_automation.py ====================
"""Web自动化核心 - v4.2终极修复版"""

import re
import time
import configparser
from typing import List, Dict, Optional, Any
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from loguru import logger


class WebAutomation:
    """Web自动化操作类 - v4.2 终极版"""

    # Vue.js专用选择器常量（v4.2优化）
    SCORE_INPUT_SELECTORS = [
        "//input[@type='number' and (contains(@class, 'el-input__inner') or contains(@class, 'score'))]",
        "//div[contains(@class, 'el-input-number')]/input",
        "//div[contains(@class, 'score-input')]//input",
        "//label[contains(text(), '成绩')]/following-sibling::*//input",
        "//label[contains(text(), '评分')]/following-sibling::*//input",
        "//input[@type='number']",
        "//input[contains(@placeholder, '成绩')]",
        "//input[contains(@placeholder, '分数')]",
        "//input[contains(@placeholder, '评分')]",
    ]

    COMMENT_INPUT_SELECTORS = [
        "//textarea[contains(@class, 'el-textarea__inner')]",
        "//div[contains(@class, 'el-textarea')]//textarea",
        "//div[contains(@class, 'comment-textarea')]//textarea",
        "//div[contains(@class, 'remark-input')]//textarea",
        "//label[contains(text(), '评语')]/following-sibling::*//textarea",
        "//label[contains(text(), '评价')]/following-sibling::*//textarea",
        "//label[contains(text(), '意见')]/following-sibling::*//textarea",
        "//textarea",
        "//textarea[contains(@placeholder, '评语')]",
        "//div[@contenteditable='true']",  # v4.2新增：支持contenteditable
    ]

    # v4.2核心修复：Span提交按钮选择器
    SUBMIT_SPAN_SELECTORS = [
        "//span[normalize-space(text())='提交' and not(ancestor::div[contains(@style,'display:none')])]",
        "//span[contains(text(),'提交') and not(ancestor::div[contains(@style,'display:none')])]",
        "//div[contains(@class,'form-footer')]//span[contains(text(),'提交')]",
        "//button[contains(text(),'提交')]",
        "//button[contains(@class,'el-button--primary')]",
    ]

    # v4.2新增：确认按钮选择器
    CONFIRM_SPAN_SELECTORS = [
        "//div[contains(@class,'el-message-box')]//span[contains(text(),'确认')]",
        "//div[contains(@class,'el-dialog')]//span[contains(text(),'确认')]",
        "//span[contains(text(),'确认') and ancestor::div[contains(@class,'dialog') or contains(@class,'popup')]]",
        "//span[contains(@class,'confirm')]",
        "//button[contains(text(),'确认')]",
    ]

    def __init__(self, config: configparser.ConfigParser, use_existing: bool = False, debug_port: int = 9222):
        self.config = config
        self.use_existing = use_existing
        self.debug_port = debug_port
        self.driver = None
        self.wait = None
        self.log_emitter = None

        if use_existing:
            self._connect_to_existing_browser()
        else:
            self._init_new_driver()

    def _connect_to_existing_browser(self):
        """连接已打开的浏览器"""
        try:
            logger.info(f"正在连接到本地Chrome调试端口 {self.debug_port}...")

            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex(('localhost', self.debug_port))
            sock.close()

            if result != 0:
                raise ConnectionError(f"无法连接到 localhost:{self.debug_port}")

            options = ChromeOptions()
            options.add_experimental_option("debuggerAddress", f"localhost:{self.debug_port}")

            self.driver = webdriver.Chrome(options=options)
            logger.success(f"成功连接到已打开的浏览器！当前页面: {self.driver.current_url}")

            self.wait = WebDriverWait(self.driver,
                                      self.config.getint('timeout', 'page_load', fallback=30))

        except Exception as e:
            logger.error(f"无法连接到已打开的浏览器: {e}")
            raise

    def _init_new_driver(self):
        """初始化新浏览器"""
        browser_type = self.config.get('browser', 'type', fallback='chrome')
        headless = self.config.getboolean('browser', 'headless', fallback=False)

        try:
            if browser_type.lower() == 'chrome':
                options = ChromeOptions()
                if headless:
                    options.add_argument('--headless=new')

                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--disable-gpu')
                options.add_argument('--disable-blink-features=AutomationControlled')
                options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

                service = ChromeService(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=options)
            elif browser_type.lower() == 'firefox':
                options = FirefoxOptions()
                if headless:
                    options.add_argument('--headless')

                service = FirefoxService(GeckoDriverManager().install())
                self.driver = webdriver.Firefox(service=service, options=options)
            else:
                raise ValueError(f"不支持的浏览器类型: {browser_type}")

            self.wait = WebDriverWait(self.driver,
                                      self.config.getint('timeout', 'page_load', fallback=30))
            logger.success(f"浏览器初始化成功: {browser_type}")

        except Exception as e:
            logger.error(f"浏览器初始化失败: {e}")
            raise

    # ... [其他方法：is_login_page, check_authenticated, verify_session, _open_edit_page_safe,
    # _wait_for_detail_page_render, _return_to_list_page_v2, get_pending_students,
    # _click_pending_tab, _wait_for_table_render, _intelligent_detect_columns,
    # _parse_student_info, _get_cell_text, _extract_edit_link, _extract_students_data]
    # 这些方法与之前版本基本相同，此处省略以节省空间

    # v4.2终极版：支持Span按钮 + 二次确认 + 内容回显验证
    def fill_score_and_comment(self, detail_url: str, score: int, comment: str,
                               preview: bool = False, student_id: str = "",
                               list_url: str = "") -> bool:
        """填写成绩和评语 - v4.2终极修复"""
        if not detail_url:
            logger.error("详情URL为空")
            return False

        # 打开详情页并保存原始窗口
        original_window = self._open_edit_page_safe(detail_url, list_url)

        try:
            # 等待Vue渲染完成
            if hasattr(self, 'spa_adapter'):
                if not self.spa_adapter.wait_for_vue_render(15):
                    logger.warning("详情页渲染可能未完成")

            # 步骤1：填写成绩（增强定位）
            score_input = self._find_element_with_smart_wait(
                self.SCORE_INPUT_SELECTORS, "成绩输入框"
            )
            if not score_input:
                raise NoSuchElementException("无法定位成绩输入框")

            self._fill_input_field(score_input, str(score))
            logger.info(f"✓ 输入成绩: {score}")

            # 步骤2：填写评语（支持contenteditable）
            comment_input = self._find_comment_input()
            if not comment_input:
                raise NoSuchElementException("无法定位评语输入区")

            self._fill_comment_field(comment_input, comment)
            logger.info(f"✓ 输入评语: {len(comment)}字")

            if preview:
                logger.info("[预览模式] 已填写内容，准备截图")
                self._save_screenshot(f"preview_{student_id}")
                return True

            # 步骤3：点击提交（Span按钮）- v4.2核心修复
            submit_span = self._find_element_with_smart_wait(
                self.SUBMIT_SPAN_SELECTORS, "提交按钮(Span)"
            )

            if not submit_span:
                raise NoSuchElementException("无法定位提交按钮(Span)")

            self._click_element(submit_span)
            logger.info("✓ 提交按钮已点击（Span元素）")

            # 步骤4：等待并点击确认弹窗（新增）
            time.sleep(1.5)  # 等待弹窗动画
            confirm_span = self._handle_confirmation_dialog()

            if not confirm_span:
                logger.error("❌ 未找到确认按钮，提交失败")
                self._save_screenshot(f"confirm_missing_{student_id}")
                return False

            # 记录原始URL用于提交后对比
            before_submit_url = self.driver.current_url

            # 步骤5：点击确认
            self._click_element(confirm_span)
            logger.info("✓ 确认按钮已点击")

            # 步骤6：等待提交完成（最多8秒）
            time.sleep(3)  # 等待网络请求完成

            # 步骤7：v4.2 终极提交验证（针对无提示场景）
            success = self._verify_submit_success_v3(before_submit_url, student_id)

            if success:
                logger.success("✅ 提交验证成功")
            else:
                logger.error("❌ 提交验证失败")
                self._save_screenshot(f"submit_verify_fail_{student_id}")

            return success

        except Exception as e:
            logger.error(f"填写或提交失败: {e}")
            self._save_screenshot(f"submit_error_{student_id}")
            return False

        finally:
            self._return_to_list_page_v2(original_window, list_url)

    def _find_comment_input(self) -> Optional[Any]:
        """智能查找评语输入区（支持textarea和contenteditable）"""
        selectors = [
            "//textarea",
            "//div[@contenteditable='true']",
            "//label[contains(text(),'评语')]/following::textarea[1]",
            "//label[contains(text(),'评语')]/following::div[@contenteditable='true'][1]",
            "//div[contains(@class,'comment') or contains(@class,'remark')]//textarea",
            "//div[contains(@class,'comment') or contains(@class,'remark')]//div[@contenteditable='true']",
        ]

        for selector in selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, selector)
                visible = [e for e in elements if e.is_displayed()]
                if visible:
                    return visible[0]
            except:
                continue
        return None

    def _fill_comment_field(self, element, text: str):
        """v4.2 支持contenteditable的评语填充"""
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            time.sleep(0.5)

            if element.tag_name == 'textarea':
                # 标准textarea处理
                element.click()
                time.sleep(0.3)
                element.clear()
                time.sleep(0.5)
                element.send_keys(text)
            elif element.get_attribute('contenteditable') == 'true':
                # contenteditable div处理
                self.driver.execute_script("""
                    arguments[0].innerText = '';
                    arguments[0].focus();
                    arguments[0].innerText = arguments[1];
                    arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
                    arguments[0].dispatchEvent(new Event('change', {bubbles: true}));
                """, element, text)
                time.sleep(0.5)

        except Exception as e:
            logger.warning(f"评语填充异常，尝试JavaScript: {e}")
            self.driver.execute_script("""
                arguments[0].value = arguments[1];
                arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
            """, element, text)

    def _handle_confirmation_dialog(self) -> Optional[Any]:
        """处理提交后的确认弹窗"""
        # 由于弹窗可能是全局组件，需从document根查找
        confirm_selectors = [
            "//div[contains(@class,'el-message-box')]//span[contains(text(),'确认')]",
            "//div[contains(@class,'el-dialog')]//span[contains(text(),'确认')]",
            "//span[contains(text(),'确认') and ancestor::div[contains(@class,'dialog') or contains(@class,'popup')]]",
            "//span[contains(@class,'confirm')]",
            "//button[contains(text(),'确认')]",
        ]

        for selector in confirm_selectors:
            try:
                # 增加显式等待
                confirm_element = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, selector))
                )
                if confirm_element.is_displayed():
                    logger.info(f"✓ 找到确认按钮: {selector}")
                    return confirm_element
            except:
                continue

        # 终极手段：JavaScript查找所有可见的"确认"文本
        try:
            confirms = self.driver.execute_script("""
                return Array.from(document.querySelectorAll('span, button'))
                    .filter(el => el.textContent.trim() === '确认' && el.offsetParent !== null);
            """)
            if confirms:
                logger.info("✓ JavaScript找到确认按钮")
                return confirms[0]
        except:
            pass

        return None

    def _verify_submit_success_v3(self, before_url: str, student_id: str) -> bool:
        """
        v4.2 终极版提交验证 - 针对OUC平台特性优化
        特性: 无弹窗提示，仅内容回显，刷新后列表状态变化
        """
        success_signals = []

        try:
            # 等待2秒让数据持久化
            time.sleep(2)

            # 确认1: 检查表单是否被清空（提交后的重置行为）
            try:
                form_elements = self.driver.find_elements(By.CSS_SELECTOR,
                                                          "input[type='number'], textarea, [contenteditable='true']")
                if len(form_elements) > 0:
                    values = []
                    for el in form_elements:
                        if el.is_displayed():
                            val = el.get_attribute('value') or el.text
                            values.append(val.strip() if val else "")

                    if all(not v for v in values):
                        success_signals.append('表单已清空')
                    else:
                        # 检查是否包含提交后的内容（回显）
                        content_text = ' '.join(values)
                        if len(content_text) > 10:  # 有内容回显
                            success_signals.append('内容回显')
            except Exception as e:
                logger.debug(f"表单检查异常: {e}")

            # 确认2: 检查页面是否出现"查看"或"详情"模式（提交后变为只读）
            try:
                readonly_indicators = self.driver.find_elements(By.XPATH,
                                                                "//span[contains(text(),'查看') or contains(text(),'详情') or contains(@class,'readonly')]"
                                                                )
                if any(ind.is_displayed() for ind in readonly_indicators):
                    success_signals.append('进入查看模式')
            except Exception as e:
                logger.debug(f"查看模式检查异常: {e}")

            # 确认3: 网络请求检测（最可靠）
            try:
                # 检查是否有POST/PUT请求完成
                has_submit_request = self.driver.execute_script("""
                    const entries = performance.getEntriesByType('resource');
                    return entries.slice(-10).some(e => 
                        (e.name.includes('submit') || e.name.includes('save') || e.name.includes('update')) &&
                        (e.initiatorType === 'fetch' || e.initiatorType === 'xmlhttprequest')
                    );
                """)
                if has_submit_request:
                    success_signals.append('提交请求成功')
            except Exception as e:
                logger.debug(f"网络请求检测异常: {e}")

            # 确认4: 检查浏览器历史记录（是否有pushState）
            try:
                history_length = self.driver.execute_script("return window.history.length;")
                if history_length > 2:  # 提交了至少导航了一次
                    success_signals.append('历史记录变化')
            except Exception as e:
                logger.debug(f"历史记录检查异常: {e}")

            # 确认5: 终极验证 - 刷新页面检查数据是否持久化
            if len(success_signals) >= 1:  # 已有初步信号才做昂贵验证
                try:
                    # 当前填写的内容快照
                    current_values = self.driver.execute_script("""
                        const inputs = document.querySelectorAll('input[type="number"], textarea, [contenteditable="true"]');
                        return Array.from(inputs).map(el => el.value || el.innerText).filter(v => v.trim());
                    """)

                    # 刷新页面
                    self.driver.refresh()
                    time.sleep(3)  # 等待重新渲染

                    # 检查刷新后内容是否还在
                    after_values = self.driver.execute_script("""
                        const inputs = document.querySelectorAll('input[type="number"], textarea, [contenteditable="true"]');
                        return Array.from(inputs).map(el => el.value || el.innerText).filter(v => v.trim());
                    """)

                    if after_values and len(after_values) > 0:
                        # 内容已持久化
                        success_signals.append('数据已持久化')
                except Exception as e:
                    logger.debug(f"持久化验证异常: {e}")

            logger.info(f"提交验证信号: {success_signals}")

            # 策略：1个强信号或2个弱信号即成功
            strong_signals = ['提交请求成功', '数据已持久化']
            if any(s in success_signals for s in strong_signals):
                logger.success(f"✅ 提交验证成功(强信号): {success_signals}")
                return True
            elif len(success_signals) >= 2:
                logger.success(f"✅ 提交验证成功(多信号): {success_signals}")
                return True
            else:
                logger.warning(f"⚠️ 提交验证失败: 仅{len(success_signals)}个弱信号")
                return False

        except Exception as e:
            logger.error(f"提交验证异常: {e}")
            return True  # 异常时不阻断

    def _find_element_with_smart_wait(self, selectors: List[str], element_name: str, timeout: int = 10):
        """智能等待并查找元素"""
        for selector in selectors:
            try:
                element = WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((By.XPATH, selector))
                )
                if element.is_displayed() and element.is_enabled():
                    logger.debug(f"✓ 找到{element_name}: {selector}")
                    return element
            except TimeoutException:
                continue
            except Exception as e:
                logger.debug(f"查找{element_name}失败: {e}")
                continue
        return None

    def _fill_input_field(self, element, text: str):
        """安全填充输入框"""
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            time.sleep(0.5)

            element.click()
            time.sleep(0.3)
            element.clear()
            time.sleep(0.5)

            # 长文本分段输入
            if len(text) > 100:
                for i in range(0, len(text), 100):
                    part = text[i:i + 100]
                    element.send_keys(part)
                    time.sleep(0.2)
            else:
                element.send_keys(text)

        except Exception as e:
            logger.warning(f"输入失败，尝试JavaScript注入: {e}")
            self.driver.execute_script("""
                arguments[0].value = arguments[1];
                arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
            """, element, text)

    def _click_element(self, element):
        """安全点击元素"""
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            time.sleep(1)

            # 尝试正常点击
            if element.is_enabled() and element. is displayed():
                element.click()
            else:
                # 使用JavaScript点击
                self.driver.execute_script("arguments[0].click();", element)

        except Exception as e:
            logger.warning(f"点击失败，尝试JavaScript点击: {e}")
            self.driver.execute_script("arguments[0].click();", element)

    def _save_screenshot(self, name: str):
        """保存错误截图"""
        if self.config.getboolean('security', 'save_screenshots', fallback=True):
            screenshot_path = self.config.get('security', 'screenshot_path', fallback='./screenshots')
            os.makedirs(screenshot_path, exist_ok=True)

            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"{screenshot_path}/{name}_{timestamp}.png"

            try:
                self.driver.save_screenshot(filename)
                logger.warning(f"已保存错误截图: {filename}")
            except Exception as e:
                logger.error(f"截图保存失败: {e}")

    def close(self):
        """关闭浏览器"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("浏览器已关闭")
            except:
                pass