from django.db import models
from django.contrib.auth.models import User
import json


class CircuitProblem(models.Model):
    """电路题目模型 - 存储题目信息和标准答案"""
    
    # 基本信息
    title = models.CharField(max_length=200, verbose_name="题目名称")
    description = models.TextField(
        verbose_name="题目描述",
        help_text="例如：设计一个共射放大电路，要求电压增益为10倍"
    )
    
    # 标准答案
    standard_netlist = models.TextField(
        verbose_name="标准答案网表",
        help_text="标准答案的SPICE Netlist代码"
    )
    
    # 期望指标（JSON格式）
    expected_metrics = models.JSONField(
        default=dict,
        verbose_name="期望指标",
        help_text="标准的关键指标，例如：{\"v_gain\": 10.5, \"input_impedance\": 1000, \"v_bias\": 6.0}"
    )
    
    # 允许的误差范围（0.10 代表允许10%的误差）
    allowed_error_margin = models.FloatField(
        default=0.10,
        verbose_name="允许误差范围",
        help_text="0.10 代表允许10%的误差（0.0-1.0之间）"
    )
    
    # 创建者和时间戳
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name='created_circuit_problems',
        verbose_name="创建者",
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    # 是否启用
    is_active = models.BooleanField(default=True, verbose_name="是否启用")
    
    def __str__(self):
        return f"{self.title} (误差范围: {self.allowed_error_margin*100:.1f}%)"
    
    class Meta:
        verbose_name = "电路题目"
        verbose_name_plural = "电路题目"
        ordering = ['-created_at']


class CircuitSubmission(models.Model):
    """电路提交模型 - 学生提交的SPICE Netlist"""
    STATUS_CHOICES = [
        ('pending', '待分析'),
        ('analyzing', '分析中'),
        ('completed', '已完成'),
        ('failed', '分析失败'),
    ]
    
    # 关联题目
    problem = models.ForeignKey(
        CircuitProblem,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name="关联题目",
        null=True,
        blank=True,
        help_text="如果为空，表示自由提交（不关联特定题目）"
    )
    
    # 学生提交的网表
    student_netlist = models.TextField(
        verbose_name="学生提交的网表",
        help_text="学生提交的SPICE Netlist代码"
    )
    
    # 保留旧字段以兼容（可选，后续可删除）
    netlist_content = models.TextField(
        verbose_name="SPICE Netlist内容（兼容字段）",
        blank=True,
        help_text="保留用于向后兼容，建议使用student_netlist"
    )
    
    # 状态管理
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="分析状态"
    )
    
    # 用户关联
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='circuit_submissions',
        verbose_name="提交者",
        null=True,
        blank=True
    )
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="提交时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    # 计算得到的关键指标（JSON格式）
    calculated_metrics = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="计算得到的关键指标",
        help_text="从仿真结果中提取的关键指标，例如：{\"v_gain\": 9.8, \"input_impedance\": 950, \"v_bias\": 5.9}"
    )
    
    # AI反馈（文本格式）
    ai_feedback = models.TextField(
        blank=True,
        verbose_name="AI反馈",
        help_text="AI生成的反馈和建议"
    )
    
    # 仿真结果（JSON格式存储完整的仿真数据）
    simulation_results = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="完整仿真结果数据",
        help_text="存储完整的仿真结果数据，包括原始波形等"
    )
    
    # 元数据
    llm_provider = models.CharField(max_length=50, null=True, blank=True, verbose_name="使用的LLM提供商")
    error_message = models.TextField(blank=True, verbose_name="错误信息")
    
    def get_netlist(self):
        """获取网表内容（优先使用student_netlist，兼容旧数据）"""
        return self.student_netlist or self.netlist_content
    
    def calculate_error_percentage(self, metric_name: str) -> float:
        """
        计算某个指标的误差百分比
        
        Args:
            metric_name: 指标名称（如 'v_gain'）
            
        Returns:
            误差百分比（0.0-1.0），如果无法计算则返回None
        """
        if not self.problem:
            return None
        
        expected = self.problem.expected_metrics.get(metric_name)
        calculated = self.calculated_metrics.get(metric_name)
        
        if expected is None or calculated is None:
            return None
        
        if expected == 0:
            return None  # 避免除零错误
        
        error = abs(calculated - expected) / abs(expected)
        return error
    
    def is_within_error_margin(self, metric_name: str) -> bool:
        """
        检查某个指标是否在允许的误差范围内
        
        Args:
            metric_name: 指标名称
            
        Returns:
            True表示在误差范围内，False表示超出，None表示无法判断
        """
        if not self.problem:
            return None
        
        error_percentage = self.calculate_error_percentage(metric_name)
        if error_percentage is None:
            return None
        
        return error_percentage <= self.problem.allowed_error_margin
    
    def __str__(self):
        problem_title = self.problem.title if self.problem else "自由提交"
        return f"{problem_title} - {self.get_status_display()} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"
    
    class Meta:
        verbose_name = "电路提交"
        verbose_name_plural = "电路提交"
        ordering = ['-created_at']


class DiagnosticReport(models.Model):
    """诊断报告模型 - AI生成的电路分析报告"""
    
    # 关联电路提交
    circuit_submission = models.OneToOneField(
        CircuitSubmission,
        on_delete=models.CASCADE,
        related_name='diagnostic_report',
        verbose_name="关联的电路提交"
    )
    
    # 报告内容（Markdown格式）
    report_content = models.TextField(verbose_name="诊断报告内容（Markdown）")
    
    # 关键指标分析（JSON格式）
    metrics_analysis = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="指标分析",
        help_text="包含误差分析、关键指标对比等"
    )
    
    # 代码逻辑建议
    code_suggestions = models.TextField(
        blank=True,
        verbose_name="代码逻辑建议"
    )
    
    # 评分（可选）
    score = models.FloatField(
        null=True,
        blank=True,
        verbose_name="评分",
        help_text="0-100分"
    )
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="生成时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    def __str__(self):
        return f"诊断报告 - {self.circuit_submission.title}"
    
    class Meta:
        verbose_name = "诊断报告"
        verbose_name_plural = "诊断报告"
        ordering = ['-created_at']


# 保留TestCase和TestCaseReview模型以保持向后兼容（可选：后续可删除）
class TestCase(models.Model):
    """测试用例模型（已废弃，保留用于数据迁移）"""
    STATUS_CHOICES = [
        ('pending', '待评审'),
        ('approved', '评审通过'),
        ('rejected', '评审未通过'),
    ]
    
    title = models.CharField(max_length=200, verbose_name="测试用例标题")
    description = models.TextField(verbose_name="测试用例描述")
    test_steps = models.TextField(verbose_name="测试步骤")
    expected_results = models.TextField(verbose_name="预期结果")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='pending',
        verbose_name="评审状态"
    )
    created_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='created_testcases',
        verbose_name="创建者",
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "测试用例（已废弃）"
        verbose_name_plural = "测试用例（已废弃）"

class TestCaseReview(models.Model):
    """测试用例评审记录（已废弃，保留用于数据迁移）"""
    test_case = models.ForeignKey(
        TestCase, 
        on_delete=models.CASCADE, 
        related_name='reviews',
        verbose_name="测试用例"
    )
    reviewer = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='reviews',
        verbose_name="评审人"
    )
    review_comments = models.TextField(verbose_name="评审意见")
    review_date = models.DateTimeField(auto_now_add=True, verbose_name="评审时间")
    
    class Meta:
        verbose_name = "测试用例评审（已废弃）"
        verbose_name_plural = "测试用例评审（已废弃）"

class KnowledgeBase(models.Model):
    """知识库条目"""
    title = models.CharField(max_length=200, verbose_name="知识条目标题")
    content = models.TextField(verbose_name="知识内容")
    vector_id = models.CharField(max_length=100, blank=True, verbose_name="向量ID")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    def __str__(self):
        return self.title
    
    class Meta:
        verbose_name = "知识库"
        verbose_name_plural = "知识库" 