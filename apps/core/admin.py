from django.contrib import admin
from .models import (
    TestCase, TestCaseReview, KnowledgeBase,
    CircuitProblem, CircuitSubmission, DiagnosticReport
)

@admin.register(CircuitProblem)
class CircuitProblemAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'allowed_error_margin', 'created_by', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'description', 'is_active')
        }),
        ('标准答案', {
            'fields': ('standard_netlist',)
        }),
        ('评分标准', {
            'fields': ('expected_metrics', 'allowed_error_margin')
        }),
        ('元数据', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(CircuitSubmission)
class CircuitSubmissionAdmin(admin.ModelAdmin):
    list_display = ('problem', 'submitted_by', 'status', 'created_at')
    list_filter = ('status', 'problem', 'created_at')
    search_fields = ('problem__title', 'student_netlist', 'submitted_by__username')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('基本信息', {
            'fields': ('problem', 'submitted_by', 'status')
        }),
        ('学生提交', {
            'fields': ('student_netlist',)
        }),
        ('分析结果', {
            'fields': ('calculated_metrics', 'ai_feedback', 'simulation_results')
        }),
        ('错误信息', {
            'fields': ('error_message', 'llm_provider'),
            'classes': ('collapse',)
        }),
        ('时间戳', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(DiagnosticReport)
class DiagnosticReportAdmin(admin.ModelAdmin):
    list_display = ('circuit_submission', 'score', 'created_at')
    list_filter = ('created_at', 'score')
    search_fields = ('circuit_submission__problem__title', 'report_content')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('关联信息', {
            'fields': ('circuit_submission',)
        }),
        ('报告内容', {
            'fields': ('report_content', 'code_suggestions')
        }),
        ('分析数据', {
            'fields': ('metrics_analysis', 'score')
        }),
        ('时间戳', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'created_by', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(TestCaseReview)
class TestCaseReviewAdmin(admin.ModelAdmin):
    list_display = ('test_case', 'reviewer', 'review_date')
    list_filter = ('review_date',)
    search_fields = ('test_case__title', 'review_comments')
    readonly_fields = ('review_date',)

@admin.register(KnowledgeBase)
class KnowledgeBaseAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('title', 'content')
    readonly_fields = ('created_at', 'updated_at') 