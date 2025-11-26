# ==================== parsers/document_parser.py ====================
"""Word文档解析器 - v4.2最小化版本"""

import re
from typing import Dict, List, Optional, Any
from docx import Document
from loguru import logger

print("✓ document_parser.py 文件已加载")


class DocumentParser:
    """答辩记录Word文档解析器"""

    def __init__(self, file_path: str):
        print(f"✓ DocumentParser 类被实例化: {file_path}")
        self.file_path = file_path
        self.students_data: Dict[str, Dict] = {}
        self.raw_lines: List[str] = []
        self._parse_document()

    def _parse_document(self) -> None:
        """文档解析"""
        try:
            doc = Document(self.file_path)
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    self.raw_lines.append(text)

            self._extract_students_v2(self.raw_lines)
            logger.success(f"✓ 解析完成: {len(self.students_data)} 条记录")

        except Exception as e:
            logger.error(f"文档解析失败: {e}")
            raise

    def _extract_students_v2(self, text_lines: List[str]):
        """提取学生信息"""
        current_student = None
        current_data = {}
        comment_lines = []

        for line in text_lines:
            # 匹配姓名
            name_match = self._match_name_v2(line)
            if name_match:
                if current_student:
                    current_data['comment'] = '\n'.join(comment_lines).strip()
                    self.students_data[current_student] = current_data

                current_student = name_match['clean_name']
                current_data = {
                    'score': name_match.get('score'),
                    'comment': '',
                    'skip': name_match['should_skip'],
                    'original_name': name_match['original'],
                    'student_id': name_match.get('student_id'),
                }
                comment_lines = []
                continue

            # 匹配成绩
            if current_student and current_data.get('score') is None:
                score = self._match_score(line)
                if score is not None:
                    current_data['score'] = score
                    continue

            # 收集评语
            if current_student and current_data.get('score') is not None:
                if line.strip() and '姓名' not in line:
                    comment_lines.append(line.strip())

        # 添加最后一个学生
        if current_student:
            current_data['comment'] = '\n'.join(comment_lines).strip()
            self.students_data[current_student] = current_data

    def _match_name_v2(self, line: str) -> Optional[Dict[str, Any]]:
        """匹配姓名和学号"""
        patterns = [
            r'(?:\*\*)?姓名(?:\*\*)?[:：]\s*(.+)',
            r'姓名[:：]\s*(.+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                original_name = match.group(1).strip()
                clean_name = re.sub(r'【.*?】', '', original_name).strip()
                skip_markers = ['重答', '选题不符合']
                should_skip = any(marker in original_name for marker in skip_markers)

                score = self._match_score(original_name)
                student_id = self._extract_id_from_text(original_name)

                return {
                    'original': original_name,
                    'clean_name': clean_name,
                    'should_skip': should_skip,
                    'score': score,
                    'student_id': student_id
                }
        return None

    def _extract_id_from_text(self, text: str) -> Optional[str]:
        """从文本中提取学号"""
        id_patterns = [
            r'学号[:：]?\s*(\d+)',
            r'^\s*(\d{6,20})\s*$',
        ]

        for pattern in id_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return None

    def _match_score(self, line: str) -> Optional[int]:
        """匹配成绩"""
        patterns = [
            r'(?:\*\*)?评分(?:\*\*)?[:：]\s*(\d+)',
            r'(?:\*\*)?成绩(?:\*\*)?[:：]\s*(\d+)',
            r'(\d+)\s*分',
        ]

        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                try:
                    return int(match.group(1))
                except:
                    continue
        return None

    def get_all_students(self) -> Dict[str, Dict]:
        return self.students_data

    def get_student_data(self, name: str) -> Optional[Dict]:
        return self.students_data.get(name)