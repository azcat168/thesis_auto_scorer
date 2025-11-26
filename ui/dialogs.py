# ==================== ui/dialogs.py ====================
"""UI对话框组件"""

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QLineEdit, QHBoxLayout,
                             QTableWidget, QTableWidgetItem, QDialogButtonBox)
from PyQt6.QtCore import Qt, QTimer
from typing import Tuple, List, Dict, Any


class StudentIdInputDialog(QDialog):
    """学号输入对话框（处理重名学生）- v4.2优化版"""

    def __init__(self, parent=None, student_name: str = "", duplicate_students: List[Dict] = None):
        super().__init__(parent)
        self.student_name = student_name
        self.duplicate_students = duplicate_students or []
        self.result = None  # True: 确认, False: 跳过, None: 取消
        self.input_id = ""

        self._init_ui()
        self._setup_timeout()

    def _init_ui(self):
        """初始化界面"""
        self.setWindowTitle(f"⚠️ 发现重名学生: {self.student_name}")
        self.setModal(True)
        self.setMinimumWidth(650)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        # 提示信息
        info_label = QLabel(
            f"文档中的 <b>{self.student_name}</b> 在平台中匹配到<b>{len(self.duplicate_students)}条</b>记录"
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("font-size: 13px; color: #e74c3c;")
        layout.addWidget(info_label)

        # 显示参考列表
        if self.duplicate_students:
            ref_label = QLabel("平台中的同名学生信息（供参考）：")
            ref_label.setStyleSheet("font-weight: bold;")
            layout.addWidget(ref_label)

            table = QTableWidget(len(self.duplicate_students), 4)
            table.setHorizontalHeaderLabels(["学号", "班级", "指导教师", "状态"])
            table.horizontalHeader().setStretchLastSection(True)

            for i, stu in enumerate(self.duplicate_students):
                table.setItem(i, 0, QTableWidgetItem(stu.get('student_id', 'N/A')))
                table.setItem(i, 1, QTableWidgetItem(stu.get('class', '未知')))
                table.setItem(i, 2, QTableWidgetItem(stu.get('advisor', '未知')))
                table.setItem(i, 3, QTableWidgetItem(stu.get('status', '未知')))

            table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            table.resizeColumnsToContents()
            layout.addWidget(table)

        # 输入框
        input_layout = QHBoxLayout()
        input_label = QLabel("请输入目标学号：")
        self.id_edit = QLineEdit()
        self.id_edit.setPlaceholderText("输入完整的学号")
        self.id_edit.textChanged.connect(self._validate_input)
        input_layout.addWidget(input_label)
        input_layout.addWidget(self.id_edit)
        layout.addLayout(input_layout)

        # 错误提示
        self.error_label = QLabel()
        self.error_label.setStyleSheet("color: #e74c3c; font-size: 11px;")
        layout.addWidget(self.error_label)

        # 按钮
        button_box = QDialogButtonBox()
        self.confirm_btn = button_box.addButton("确认", QDialogButtonBox.ButtonRole.AcceptRole)
        self.skip_btn = button_box.addButton("跳过该生", QDialogButtonBox.ButtonRole.ActionRole)
        self.cancel_btn = button_box.addButton("取消任务", QDialogButtonBox.ButtonRole.RejectRole)

        self.confirm_btn.setEnabled(False)
        self.confirm_btn.clicked.connect(self._on_confirm)
        self.skip_btn.clicked.connect(self._on_skip)
        self.cancel_btn.clicked.connect(self._on_cancel)

        layout.addWidget(button_box)

        # 倒计时
        self.timeout_label = QLabel()
        self.timeout_label.setStyleSheet("color: #f39c12; font-weight: bold;")
        layout.addWidget(self.timeout_label)

    def _setup_timeout(self, timeout: int = 60):
        """设置超时"""
        self.timeout = timeout
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_timeout)
        self.timer.start(1000)
        self._update_timeout()

    def _update_timeout(self):
        """更新倒计时"""
        self.timeout -= 1
        if self.timeout <= 0:
            self.timer.stop()
            self.result = False  # 超时视为跳过
            self.reject()
        else:
            self.timeout_label.setText(f"⏰ 剩余时间：{self.timeout}秒（超时自动跳过）")

    def _validate_input(self, text: str):
        """验证输入"""
        if text.strip():
            self.confirm_btn.setEnabled(True)
            self.error_label.clear()
        else:
            self.confirm_btn.setEnabled(False)

    def _on_confirm(self):
        """确认"""
        self.input_id = self.id_edit.text().strip()
        self.result = True
        self.timer.stop()
        self.accept()

    def _on_skip(self):
        """跳过"""
        self.result = False
        self.timer.stop()
        self.reject()

    def _on_cancel(self):
        """取消任务"""
        self.result = None
        self.timer.stop()
        self.reject()

    def get_result(self) -> Tuple[Any, str]:
        """获取结果: (是否继续, 学号)"""
        return self.result, self.input_id