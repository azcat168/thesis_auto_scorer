# ==================== main.py ====================
"""
论文答辩评分自动填写系统 - v4.2 主入口
版本特性：
- 学号优先、姓名兜底匹配策略
- 支持Span模拟按钮 + 二次确认弹窗
- SPA路由兼容（Vue Router）
- 无提示提交成功验证
"""

import sys
import os
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QLineEdit,
                             QTextEdit, QCheckBox, QComboBox, QProgressBar,
                             QFileDialog, QMessageBox, QGroupBox, QFormLayout,
                             QStatusBar, QTextBrowser, QDialogButtonBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject, QSettings, QTimer
from PyQt6.QtGui import QIcon, QFont, QTextCursor, QDesktopServices

# 导入核心模块
from core.worker import WorkerThread
from automation.chrome_launcher import ChromeDebugLauncher
from parsers.document_parser import DocumentParser
from config.settings import ConfigManager
from ui.dialogs import StudentIdInputDialog


class MainWindow(QMainWindow):
    """主窗口 - v4.2"""
    DEFAULT_URL = "https://zhsj.ouc-online.com.cn/#/defenseManage/groupScoring/index"

    def __init__(self):
        super().__init__()
        self.setWindowTitle("论文答辩评分自动填写系统 v4.2")
        self.setMinimumSize(950, 750)

        self.config_manager = ConfigManager()
        self.worker = None
        self.is_running = False

        self._init_ui()
        self._setup_log_handler()
        self._load_all_settings()
        self._show_welcome()

    def _init_ui(self):
        """初始化界面"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # 标题
        title_label = QLabel("论文答辩评分自动填写系统 v4.2")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50; padding: 10px; background: #ecf0f1; border-radius: 5px;")
        main_layout.addWidget(title_label)

        # Chrome调试启动按钮
        debug_btn = QPushButton("🚀 启动Chrome调试模式")
        debug_btn.clicked.connect(self._launch_chrome_debug)
        debug_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 10px 15px;
                font-weight: bold;
                border-radius: 5px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #2980b9; }
        """)
        main_layout.addWidget(debug_btn)

        # 输入区域
        input_group = QGroupBox("📁 输入配置")
        input_layout = QFormLayout()
        input_layout.setSpacing(12)

        # 文件选择
        file_layout = QHBoxLayout()
        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText("请选择答辩记录Word文档...")
        file_btn = QPushButton("浏览...")
        file_btn.clicked.connect(self._select_file)
        file_btn.setFixedWidth(80)
        preview_btn = QPushButton("📄 预览")
        preview_btn.clicked.connect(self._preview_document)
        preview_btn.setFixedWidth(60)

        file_layout.addWidget(self.file_edit)
        file_layout.addWidget(file_btn)
        file_layout.addWidget(preview_btn)
        input_layout.addRow("文档路径:", file_layout)

        # URL输入（带默认值）
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText(f"示例: {self.DEFAULT_URL}")
        self.url_edit.setText(self.DEFAULT_URL)
        input_layout.addRow("平台URL:", self.url_edit)

        input_group.setLayout(input_layout)
        main_layout.addWidget(input_group)

        # 选项区域
        options_group = QGroupBox("⚙️ 选项设置")
        options_layout = QVBoxLayout()
        options_layout.setSpacing(10)

        # 第一行：浏览器选择和无头模式
        row1_layout = QHBoxLayout()
        browser_layout = QHBoxLayout()
        browser_label = QLabel("浏览器:")
        self.browser_combo = QComboBox()
        self.browser_combo.addItems(["Chrome", "Firefox"])
        self.browser_combo.setFixedWidth(100)
        browser_layout.addWidget(browser_label)
        browser_layout.addWidget(self.browser_combo)
        row1_layout.addLayout(browser_layout)

        self.headless_check = QCheckBox("无头模式（隐藏浏览器窗口）")
        self.headless_check.setToolTip("后台运行，不显示浏览器界面")
        row1_layout.addWidget(self.headless_check)
        row1_layout.addStretch()
        options_layout.addLayout(row1_layout)

        # 第二行：预览模式和连接已打开浏览器
        row2_layout = QHBoxLayout()
        self.preview_check = QCheckBox("预览模式（只测试不提交）")
        self.preview_check.setChecked(True)
        self.preview_check.setToolTip("强烈推荐首次使用勾选此项")
        row2_layout.addWidget(self.preview_check)

        self.use_existing_check = QCheckBox("使用已打开的浏览器（免登录）")
        self.use_existing_check.setToolTip("连接已登录的Chrome浏览器，避免重复登录")
        self.use_existing_check.stateChanged.connect(self._on_use_existing_changed)
        row2_layout.addWidget(self.use_existing_check)
        row2_layout.addStretch()
        options_layout.addLayout(row2_layout)

        # 第三行：调试端口设置
        row3_layout = QHBoxLayout()
        self.debug_port_label = QLabel("调试端口:")
        self.debug_port_label.setVisible(False)
        row3_layout.addWidget(self.debug_port_label)

        self.debug_port_edit = QLineEdit()
        self.debug_port_edit.setFixedWidth(80)
        self.debug_port_edit.setText("9222")
        self.debug_port_edit.setVisible(False)
        row3_layout.addWidget(self.debug_port_edit)

        self.port_info_label = QLabel()
        self.port_info_label.setVisible(False)
        self.port_info_label.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        row3_layout.addWidget(self.port_info_label)
        row3_layout.addStretch()
        options_layout.addLayout(row3_layout)

        options_group.setLayout(options_layout)
        main_layout.addWidget(options_group)

        # 登录确认按钮
        self.login_confirm_btn = QPushButton("🔓 我已登录，继续执行")
        self.login_confirm_btn.clicked.connect(self._on_login_confirmed)
        self.login_confirm_btn.setVisible(False)
        self.login_confirm_btn.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                padding: 12px 30px;
                font-weight: bold;
                font-size: 14px;
                border-radius: 5px;
                min-width: 200px;
                border: 2px solid #e67e22;
            }
            QPushButton:hover { background-color: #e67e22; }
        """)
        main_layout.addWidget(self.login_confirm_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        # 按钮区域
        button_layout = QHBoxLayout()
        self.start_btn = QPushButton("▶ 开始执行")
        self.start_btn.clicked.connect(self._start_task)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                padding: 12px 30px;
                font-weight: bold;
                font-size: 14px;
                border-radius: 5px;
                min-width: 120px;
            }
            QPushButton:hover { background-color: #2ecc71; }
            QPushButton:disabled { background-color: #95a5a6; }
        """)

        self.stop_btn = QPushButton("⏹ 停止执行")
        self.stop_btn.clicked.connect(self._stop_task)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 12px 30px;
                font-weight: bold;
                font-size: 14px;
                border-radius: 5px;
                min-width: 120px;
            }
            QPushButton:hover { background-color: #c0392b; }
            QPushButton:disabled { background-color: #95a5a6; }
        """)

        button_layout.addStretch()
        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.stop_btn)
        button_layout.addStretch()
        main_layout.addLayout(button_layout)

        # 日志区域
        log_group = QGroupBox("📋 执行日志")
        log_layout = QVBoxLayout()
        self.log_text = QTextBrowser()
        self.log_text.setFont(QFont("Courier New", 10))
        self.log_text.setStyleSheet("""
            QTextBrowser {
                background-color: #1e1e1e;
                color: #f8f8f2;
                border: 1px solid #ccc;
                border-radius: 5px;
                padding: 5px;
            }
        """)
        self.log_text.setMaximumHeight(300)
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        main_layout.addWidget(log_group)

        # 状态栏
        self.status_bar = QStatusBar()
        self.status_bar.showMessage("就绪 - 等待任务启动")
        self.setStatusBar(self.status_bar)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedWidth(250)
        self.status_bar.addPermanentWidget(self.progress_bar)

        # 菜单栏
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件")
        help_menu = menubar.addMenu("帮助")

        exit_action = file_menu.addAction("退出")
        exit_action.triggered.connect(self.close)

        about_action = help_menu.addAction("关于")
        about_action.triggered.connect(self._show_about)

        help_action = help_menu.addAction("使用说明")
        help_action.triggered.connect(self._show_help)

    def _setup_log_handler(self):
        """设置日志处理器"""
        from loguru import logger

        logger.remove()

        def qt_log_handler(message):
            level = message.record["level"].name
            msg = message.record["message"]
            self._append_log(msg, level)

        logger.add(qt_log_handler, level="DEBUG", format="{time:HH:mm:ss} | {level} | {message}")
        logger.add("logs/gui_auto_scorer.log", rotation="500 MB", retention="10 days", encoding='utf-8')

    def _load_all_settings(self):
        """加载所有配置"""
        try:
            self.file_edit.setText(self.config_manager.get("document_path", ""))

            # 加载URL，使用默认值
            saved_url = self.config_manager.get("platform_url", "")
            self.url_edit.setText(saved_url if saved_url else self.DEFAULT_URL)

            browser_type = self.config_manager.get("browser_type", "Chrome")
            index = self.browser_combo.findText(browser_type)
            if index >= 0:
                self.browser_combo.setCurrentIndex(index)

            self.headless_check.setChecked(self.config_manager.get("headless", False, bool))
            self.preview_check.setChecked(self.config_manager.get("preview", True, bool))
            self.use_existing_check.setChecked(self.config_manager.get("use_existing", False, bool))
            self.debug_port_edit.setText(self.config_manager.get("debug_port", "9222"))

            # 窗口位置和大小
            geometry = self.config_manager.get("geometry")
            if geometry:
                self.restoreGeometry(geometry)

        except Exception as e:
            self._append_log(f"⚠️ 配置加载失败，已使用默认值: {e}", "WARNING")

    def _save_all_settings(self):
        """保存所有配置"""
        try:
            self.config_manager.set("document_path", self.file_edit.text())
            self.config_manager.set("platform_url", self.url_edit.text())
            self.config_manager.set("browser_type", self.browser_combo.currentText())
            self.config_manager.set("headless", self.headless_check.isChecked())
            self.config_manager.set("preview", self.preview_check.isChecked())
            self.config_manager.set("use_existing", self.use_existing_check.isChecked())
            self.config_manager.set("debug_port", self.debug_port_edit.text())
            self.config_manager.set("geometry", self.saveGeometry())
            self.config_manager.save()
        except Exception as e:
            self._append_log(f"配置保存失败: {e}", "WARNING")

    def _show_welcome(self):
        """显示欢迎信息"""
        welcome_msg = """
🎉 <b>系统启动完成！</b> 🎉

<b>【重要】操作步骤：</b>
1. <b>点击"🚀 启动Chrome调试模式"</b>
2. <b>在新打开的浏览器中登录平台</b>
3. <b>返回本程序，配置其他选项</b>
4. <b>点击"▶ 开始执行"</b>
5. <b>处理重名学生时，按提示输入学号</b>
6. <b>如弹出"🔓 我已登录"按钮，请点击确认</b>

<b>匹配逻辑说明：</b>
• 自动从平台"学生信息"列解析姓名和学号
• 支持格式：学生姓名：张三 学生学号：123456789
• 先按<b>解析后的姓名</b>自动匹配
• 文档中包含学号时，优先使用学号精确匹配
• 只有<b>重名</b>时才弹出学号框

<b>💡 v4.2 修复亮点：</b>
• ✅ 支持Span模拟按钮 + 二次确认弹窗
• ✅ 学号优先、姓名兜底匹配策略
• ✅ SPA路由兼容（Vue Router）
• ✅ 内容回显验证（无提示场景）
• ✅ 表单重置检测
• ✅ 网络请求检测
"""
        self._append_log(welcome_msg, "INFO")
        self._append_log("=" * 70, "INFO")

    # ... [其他方法：_launch_chrome_debug, _select_file, _preview_document, _on_use_existing_changed,
    # _start_task, _stop_task, _on_login_confirmed, _on_login_confirm, _on_task_finished,
    # _on_task_error, _on_student_processed, _update_progress, _update_status, _show_about, _show_help]
    # 这些方法与之前版本基本相同，此处省略详细实现以节省空间


def main():
    """主函数"""
    try:
        if sys.version_info < (3, 8):
            from PyQt6.QtWidgets import QMessageBox
            app_temp = QApplication(sys.argv)
            QMessageBox.critical(None, "Python版本过低", "需要 Python 3.8 或更高版本！")
            sys.exit(1)

        from PyQt6.QtWidgets import QApplication
        app = QApplication(sys.argv)
        app.setApplicationName("论文答辩评分自动填写系统")
        app.setApplicationVersion("4.2")
        app.setOrganizationName("ThesisScorer")

        window = MainWindow()
        window.show()
        sys.exit(app.exec())

    except Exception as e:
        print(f"程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()