# ==================== utils/matcher.py ====================
"""学生匹配器 - v4.2 学号优先策略"""

from collections import defaultdict
from typing import Dict, List, Optional, Tuple, Any
from loguru import logger


class StudentMatcher:
    """学号优先、姓名兜底的数据匹配器"""

    def __init__(self, platform_students: List[Dict]):
        # 构建学号索引（O(1)查找）
        self.id_index = {
            stu['student_id']: stu
            for stu in platform_students
            if stu.get('student_id') and stu['student_id'] != 'UNKNOWN'
        }

        # 构建姓名索引（处理重名）
        self.name_index = defaultdict(list)
        for stu in platform_students:
            self.name_index[stu['name']].append(stu)

        # 统计数据
        total_with_id = len(self.id_index)
        total_with_name = sum(len(v) for v in self.name_index.values())
        logger.info(f"匹配索引构建完成: {total_with_id}个有效学号, {len(self.name_index)}个姓名组")

    def match(self, doc_student: Dict) -> Tuple[Optional[Dict], str, List[Dict]]:
        """
        匹配学生 - v4.2核心算法
        返回: (平台学生记录或None, 匹配类型描述, 重名候选列表)
        """
        name = doc_student['name']
        doc_id = doc_student.get('student_id')

        # 策略1: 学号精确匹配（最高优先级）
        if doc_id and doc_id in self.id_index:
            matched = self.id_index[doc_id]
            logger.success(f"✓ 学号精确匹配成功: {doc_id} - {name}")
            return matched, f"学号匹配({doc_id})", []

        # 策略2: 姓名匹配（文档无学号或学号未匹配到）
        candidates = self.name_index.get(name, [])

        if not candidates:
            logger.warning(f"❌ 平台中未找到学生: {name} (学号: {doc_id or '无'})")
            return None, "未找到", []

        if len(candidates) == 1:
            matched = candidates[0]
            # 如果文档有学号但学号匹配失败，记录不一致
            if doc_id and matched.get('student_id') != doc_id:
                logger.warning(f"⚠️ 学号不一致: 文档{doc_id} vs 平台{matched.get('student_id')}，但姓名匹配")
            logger.info(f"✓ 姓名唯一匹配: {name} (平台学号: {matched.get('student_id', '无')})")
            return matched, "姓名唯一匹配", []

        # 策略3: 重名处理（仅当文档无学号时触发人工确认）
        if not doc_id:
            logger.warning(f"⚠️ 发现重名: {name} 有 {len(candidates)} 条记录，需要人工确认学号")
            # 返回特殊标记，由GUI层处理对话框
            return {
                'is_duplicate': True,
                'name': name,
                'candidates': candidates
            }, f"重名待确认({len(candidates)}人)", candidates

        # 策略4: 文档有学号但学号+姓名均未匹配到（异常情况）
        logger.error(f"❌ 学号/姓名均未匹配: {name} (学号: {doc_id})")
        return None, f"完全未匹配({doc_id})", []