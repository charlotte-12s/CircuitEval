from django import forms
from .models import TestCase, KnowledgeBase, CircuitProblem

class TestCaseForm(forms.ModelForm):
    """测试用例表单（已废弃，保留用于向后兼容）"""
    class Meta:
        model = TestCase
        fields = ['title', 'description', 'test_steps', 'expected_results']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'test_steps': forms.Textarea(attrs={'rows': 8}),
            'expected_results': forms.Textarea(attrs={'rows': 5}),
        }

class CircuitProblemForm(forms.ModelForm):
    """电路题目表单"""
    class Meta:
        model = CircuitProblem
        fields = ['title', 'description', 'standard_netlist', 'expected_metrics', 
                 'allowed_error_margin', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'standard_netlist': forms.Textarea(attrs={'rows': 15, 'class': 'code-editor'}),
            'expected_metrics': forms.Textarea(attrs={'rows': 5}),
        }

class TestCaseReviewForm(forms.Form):
    """测试用例评审表单"""
    comments = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 5}),
        label="评审意见"
    )
    status = forms.ChoiceField(
        choices=[
            ('approved', '评审通过'),
            ('rejected', '评审未通过')
        ],
        label="评审结果"
    )

class KnowledgeBaseForm(forms.ModelForm):
    """知识库条目表单"""
    class Meta:
        model = KnowledgeBase
        fields = ['title', 'content']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 10}),
        } 