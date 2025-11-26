# ==================== core/worker.py ====================
"""后台工作线程 - v4.2集成版"""

import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from PyQt6.QtCore import QThread, pyqtSignal, QObject, QSettings
from loguru import logger

from parsers.document_parser import DocumentParser
from automation.web_automation import WebAutomation
from utils.matcher import StudentMatcher
from ui.dialogs import StudentIdInputDialog


class WorkerThread(QThread):
    """后台工作线程 - v4.2 集成版"""
    progress_signal = pyqtSignal(int, int)
    status_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(dict)
    error_signal = pyqtSignal(str)
    student_processed_signal = pyqtSignal(str, bool, str)
    login_confirm_signal = pyqtSignal(str)

    def __init__(self, docx_path: str, list_url: str, browser: str, headless: bool,
                 preview: bool, use_existing: bool = False, debug_port: int = 9222,
                 parent=None):
        super().__init__(parent)
        self.docx_path = docx_path
        self.list_url = list_url
        self.browser = browser
        self.headless = headless
        self.preview = preview
        self.use_existing = use_existing
        self.debug_port = debug_port
        self.should_stop = False
        self.log_emitter = LogEmitter()
        self.login_event = None

        self._setup_logger()

    def _setup_logger(self):
        """设置日志处理器"""
        logger.remove()

        def log_handler(message):
            if not self.should_stop:
                level = message.record["level"].name
                msg = message.record["message"]
                self.log_emitter.emit(msg, level)

        logger.add(log_handler, level="DEBUG", format="{time:HH:mm:ss} | {level} | {message}")
        logger.add("logs/gui_auto_scorer.log", rotation="500 MB", retention="10 days", encoding='utf-8')

    def run(self):
        """执行主要逻辑"""
        try:
            self.log_emitter.emit("正在初始化系统v4.2...", "INFO")
            self.status_signal.emit("正在解析文档...")

            # 解析文档
            parser = DocumentParser(self.docx_path)
            students_data = parser.get_all_students()

            # 统计学号覆盖率
            students_with_id = [s for s in students_data.values() if s.get('student_id')]
            self.log_emitter.emit(
                f"✓ 成功提取 {len(students_data)} 条记录（含学号 {len(students_with_id)} 条）",
                "SUCCESS"
            )

            if not students_data:
                self.error_signal.emit("未解析到任何学生记录！请检查文档格式")
                return

            # 初始化Web自动化
            self.status_signal.emit("正在启动浏览器...")
            config = self._create_config()

            try:
                web = WebAutomation(config, use_existing=self.use_existing, debug_port=self.debug_port)
                web.log_emitter = self.log_emitter
                self.log_emitter.emit("✓ 浏览器初始化成功", "SUCCESS")

                login_success = self._ensure_login_with_retry(web)
                if not login_success:
                    self.error_signal.emit("登录确认失败或超时")
                    web.close()
                    return

            except Exception as e:
                self.error_signal.emit(f"Web自动化初始化失败: {str(e)}")
                logger.exception(f"初始化异常: {str(e)}")
                return

            # 获取待评分列表
            self.status_signal.emit("正在获取待评分学生列表...")
            pending_students = web.get_pending_students(self.list_url, verify_login=True)

            if not pending_students:
                self.error_signal.emit("未找到待评分学生！请检查平台URL和权限")
                web.close()
                return

            # 构建匹配器并执行匹配
            matcher = StudentMatcher(pending_students)
            stats = {'success': 0, 'skip': 0, 'fail': 0, 'duplicate': 0, 'total': len(pending_students)}
            processed_list = []

            for idx, doc_student in enumerate(students_data.values()):
                if self.should_stop:
                    self.log_emitter.emit("用户手动停止操作", "WARNING")
                    break

                name = doc_student['name']
                self.status_signal.emit(f"处理: {name} ({idx + 1}/{len(students_data)})")
                self.progress_signal.emit(idx + 1, len(students_data))

                # 跳过标记
                if doc_student.get('skip'):
                    self.log_emitter.emit(f"跳过: {name}（文档标记）", "WARNING")
                    stats['skip'] += 1
                    processed_list.append({'name': name, 'status': '跳过（文档标记）'})
                    continue

                # 成绩检查
                if doc_student.get('score') is None:
                    self.log_emitter.emit(f"跳过: {name}（成绩为空）", "WARNING")
                    stats['skip'] += 1
                    processed_list.append({'name': name, 'status': '跳过（成绩为空）'})
                    continue

                # 执行匹配（使用新匹配器）
                match_result, match_type, duplicates = matcher.match(doc_student)

                # 处理重名情况
                if match_result and match_result.get('is_duplicate'):
                    dialog = StudentIdInputDialog(
                        parent=None,
                        student_name=name,
                        duplicate_students=match_result['candidates']
                    )
                    dialog.exec()
                    result, input_id = dialog.get_result()

                    if result is None:
                        self.log_emitter.emit("用户取消任务", "ERROR")
                        break
                    elif result is False or not input_id:
                        stats['duplicate'] += 1
                        processed_list.append({'name': name, 'status': '跳过（重名未确认）'})
                        continue
                    else:
                        # 重新匹配输入的学号
                        match_result, match_type, _ = matcher.match({
                            'name': name,
                            'student_id': input_id
                        })

                if not match_result:
                    stats['skip'] += 1
                    processed_list.append({'name': name, 'status': '跳过（平台未找到）'})
                    continue

                # 执行填充
                try:
                    success = web.fill_score_and_comment(
                        match_result['edit_url'],
                        doc_student['score'],
                        doc_student['comment'],
                        preview=self.preview,
                        student_id=match_result.get('student_id', 'N/A'),
                        list_url=self.list_url
                    )

                    stats['processed'] = stats.get('processed', 0) + 1

                    if success:
                        stats['success'] += 1
                        self.student_processed_signal.emit(name, True, f"成功({match_type})")
                        processed_list.append({'name': name, 'status': f'成功({match_type})'})
                    else:
                        stats['fail'] += 1
                        self.student_processed_signal.emit(name, False, f"失败({match_type})")
                        processed_list.append({'name': name, 'status': f'失败({match_type})'})

                except Exception as e:
                    stats['fail'] += 1
                    logger.error(f"处理异常: {name} - {str(e)}")
                    processed_list.append({'name': name, 'status': f'异常: {str(e)[:30]}'})

                # 延迟
                delay = self.config.getint('performance', 'delay_between_students', fallback=3)
                time.sleep(delay)

            # 清理资源
            web.close()

            # 生成报告
            self.status_signal.emit("正在生成报告...")
            self._generate_report_v2(parser, stats, processed_list, pending_students)

            # 完成通知
            self.finished_signal.emit(stats)

        except Exception as e:
            logger.exception(f"工作线程异常: {str(e)}")
            self.error_signal.emit(str(e))

    # ... [其他方法：_create_config, _ensure_login_with_retry, _generate_report_v2, stop, confirm_login]
    # 这些方法与之前版本基本相同，此处省略

    def _generate_report_v2(self, parser, stats, processed, pending):
        """v4.2增强报告生成"""
        # 实现报告生成逻辑（同之前版本）
        pass


class LogEmitter(QObject):
    """日志信号发射器"""
    log_signal = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()

    def emit(self, message: str, level: str = "INFO"):
        self.log_signal.emit(message, level)