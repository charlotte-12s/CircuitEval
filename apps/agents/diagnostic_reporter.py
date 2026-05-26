"""
诊断报告生成器

基于电路分析结果和仿真数据，生成Markdown格式的诊断报告。
"""

from typing import Dict, Any, Optional
import json
from langchain_core.messages import SystemMessage, HumanMessage

from ..llm.base import BaseLLMService
from ..knowledge.service import KnowledgeService
from .prompts import DiagnosticReporterPrompt
from utils.logger_manager import get_logger


class DiagnosticReporterAgent:
    """诊断报告生成Agent - 生成Markdown格式的诊断报告"""
    
    def __init__(
        self, 
        llm_service: BaseLLMService, 
        knowledge_service: Optional[KnowledgeService] = None
    ):
        self.llm_service = llm_service
        self.knowledge_service = knowledge_service
        self.prompt = DiagnosticReporterPrompt()
        self.logger = get_logger(self.__class__.__name__)
    
    def generate_report(
        self,
        student_netlist: str,
        calculated_metrics: Optional[Dict[str, float]] = None,
        expected_metrics: Optional[Dict[str, float]] = None,
        similar_error_cases: Optional[str] = None,
        analysis_result: Optional[Dict[str, Any]] = None,
        simulation_results: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成诊断报告（助教风格）
        
        Args:
            student_netlist: 学生提交的SPICE Netlist代码
            calculated_metrics: 仿真计算出的指标（例如：{{"v_gain": 5, "v_pp": 3.2}}）
            expected_metrics: 标准指标（例如：{{"v_gain": 10, "v_pp": 5.0}}）
            similar_error_cases: RAG检索到的相似错误案例（文本格式）
            analysis_result: 电路分析结果（可选，用于向后兼容）
            simulation_results: 仿真结果数据（可选，用于向后兼容）
            
        Returns:
            包含以下字段的字典：
            - report_content: Markdown格式的报告内容
            - metrics_analysis: 指标分析（JSON格式）
            - code_suggestions: 代码逻辑建议
            - score: 评分（0-100）
        """
        try:
            self.logger.info("开始生成诊断报告（助教风格）...")
            
            # 如果没有提供calculated_metrics，尝试从simulation_results中提取
            if calculated_metrics is None and simulation_results:
                calculated_metrics = simulation_results.get('results', {})
                # 尝试从key_metrics中提取
                if not calculated_metrics and 'key_metrics' in simulation_results:
                    calculated_metrics = simulation_results['key_metrics']
            
            # 如果没有提供similar_error_cases，尝试从knowledge_service检索
            if similar_error_cases is None and self.knowledge_service and student_netlist:
                try:
                    # 从netlist中提取关键词进行检索
                    search_query = self._extract_search_keywords(student_netlist)
                    similar_error_cases = self.knowledge_service.search_relevant_knowledge(
                        search_query,
                        top_k=3,
                        min_score_threshold=0.5
                    )
                    if not similar_error_cases:
                        similar_error_cases = "无相关错误案例"
                except Exception as e:
                    self.logger.warning(f"RAG检索失败: {e}")
                    similar_error_cases = "无相关错误案例"
            
            # 格式化消息
            messages = self.prompt.format_messages(
                student_netlist=student_netlist,
                calculated_metrics=json.dumps(calculated_metrics, indent=2, ensure_ascii=False) if calculated_metrics else "无计算结果",
                expected_metrics=json.dumps(expected_metrics, indent=2, ensure_ascii=False) if expected_metrics else "无期望指标",
                similar_error_cases=similar_error_cases or "无相关错误案例"
            )
            
            self.logger.info(f"构建后的报告生成提示词: \n{'='*50}\n{messages}\n{'='*50}")
            
            # 调用LLM服务
            response = self.llm_service.invoke(messages)
            result_content = response.content if hasattr(response, 'content') else str(response)
            
            self.logger.info(f"LLM原始响应: \n{'='*50}\n{result_content}\n{'='*50}")
            
            # 解析报告结果
            report_data = self._parse_report_result(
                result_content, 
                calculated_metrics, 
                expected_metrics,
                analysis_result, 
                simulation_results
            )
            
            return report_data
            
        except Exception as e:
            self.logger.error(f"生成诊断报告时出错: {str(e)}", exc_info=True)
            raise Exception(f"诊断报告生成失败: {str(e)}")
    
    def _extract_search_keywords(self, netlist_content: str) -> str:
        """从netlist中提取搜索关键词用于RAG检索"""
        keywords = []
        
        # 提取分析类型
        if '.tran' in netlist_content.lower():
            keywords.append('瞬态分析')
        if '.ac' in netlist_content.lower():
            keywords.append('交流分析 增益')
        if '.dc' in netlist_content.lower():
            keywords.append('直流分析')
        if '.op' in netlist_content.lower():
            keywords.append('工作点分析')
        
        # 提取元件类型和常见问题
        if 'Rf' in netlist_content or 'rf' in netlist_content:
            keywords.append('反馈电阻 增益')
        if 'Ce' in netlist_content or 'ce' in netlist_content:
            keywords.append('旁路电容')
        if 'R1' in netlist_content and 'R2' in netlist_content:
            keywords.append('分压电路 偏置')
        
        # 提取可能的错误关键词
        if 'gain' in netlist_content.lower() or '增益' in netlist_content:
            keywords.append('增益不足')
        
        return ' '.join(keywords) if keywords else '电路设计错误'
    
    def _parse_report_result(
        self, 
        response: str,
        calculated_metrics: Optional[Dict[str, float]] = None,
        expected_metrics: Optional[Dict[str, float]] = None,
        analysis_result: Optional[Dict[str, Any]] = None,
        simulation_results: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """解析LLM返回的报告结果"""
        try:
            # 尝试提取JSON部分（如果LLM返回了结构化数据）
            json_str = self._extract_json_from_response(response)
            if json_str:
                parsed = json.loads(json_str)
                return {
                    'report_content': parsed.get('report_content', response),
                    'metrics_analysis': parsed.get('metrics_analysis', {}),
                    'code_suggestions': parsed.get('code_suggestions', ''),
                    'score': parsed.get('score', None)
                }
            
            # 如果无法解析JSON，将整个响应作为Markdown报告
            # 从calculated_metrics和expected_metrics中提取指标分析
            metrics_analysis = {}
            if calculated_metrics and expected_metrics:
                for metric_name, expected_value in expected_metrics.items():
                    calculated_value = calculated_metrics.get(metric_name)
                    if calculated_value is not None:
                        error_pct = abs(calculated_value - expected_value) / abs(expected_value) if expected_value != 0 else None
                        metrics_analysis[metric_name] = {
                            'expected': expected_value,
                            'calculated': calculated_value,
                            'error_percentage': error_pct
                        }
            
            # 如果没有calculated_metrics，尝试从analysis_result中提取
            if not metrics_analysis and analysis_result:
                metrics_analysis = self._extract_metrics_from_analysis(analysis_result, simulation_results)
            
            # 从分析结果中提取建议（如果提供了analysis_result）
            code_suggestions = ""
            if analysis_result:
                code_suggestions = self._extract_suggestions_from_analysis(analysis_result)
            
            # 计算评分（基于指标误差）
            score = self._calculate_score_from_metrics(calculated_metrics, expected_metrics)
            if score is None and analysis_result:
                score = self._calculate_score(analysis_result)
            
            return {
                'report_content': response,  # 整个响应作为Markdown报告
                'metrics_analysis': metrics_analysis,
                'code_suggestions': code_suggestions,
                'score': score
            }
            
        except Exception as e:
            self.logger.error(f"解析报告结果失败: {str(e)}")
            # 返回默认报告
            return {
                'report_content': f"# 诊断报告\n\n{response}",
                'metrics_analysis': {},
                'code_suggestions': '',
                'score': None
            }
    
    def _extract_json_from_response(self, response: str) -> Optional[str]:
        """从响应中提取JSON部分"""
        import re
        
        # 尝试提取 ```json ... ``` 包裹的JSON
        json_pattern = r'```json\s*(\{.*?\})\s*```'
        match = re.search(json_pattern, response, re.DOTALL)
        if match:
            return match.group(1)
        
        # 尝试提取 {...} 格式的JSON
        json_pattern = r'\{.*\}'
        match = re.search(json_pattern, response, re.DOTALL)
        if match:
            return match.group(0)
        
        return None
    
    def _extract_metrics_from_analysis(
        self, 
        analysis_result: Dict[str, Any],
        simulation_results: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """从分析结果中提取指标分析"""
        metrics_analysis = {}
        
        # 从动态分析中提取指标
        dynamic_analysis = analysis_result.get('dynamic_analysis', {})
        if isinstance(dynamic_analysis, dict):
            metrics_analysis.update(dynamic_analysis.get('metrics_analysis', {}))
        
        # 从仿真结果中提取关键指标
        if simulation_results and 'results' in simulation_results:
            metrics_analysis['simulation_metrics'] = simulation_results['results']
        
        return metrics_analysis
    
    def _extract_suggestions_from_analysis(self, analysis_result: Dict[str, Any]) -> str:
        """从分析结果中提取代码建议"""
        suggestions = []
        
        # 提取建议列表
        if 'suggestions' in analysis_result:
            suggestions.extend(analysis_result['suggestions'])
        
        # 从静态分析中提取建议
        static_analysis = analysis_result.get('static_analysis', {})
        if isinstance(static_analysis, dict) and 'suggestions' in static_analysis:
            suggestions.extend(static_analysis['suggestions'])
        
        return '\n'.join(f"- {s}" for s in suggestions) if suggestions else ""
    
    def _calculate_score_from_metrics(
        self, 
        calculated_metrics: Optional[Dict[str, float]],
        expected_metrics: Optional[Dict[str, float]]
    ) -> Optional[float]:
        """基于指标误差计算评分（0-100）"""
        if not calculated_metrics or not expected_metrics:
            return None
        
        try:
            score = 100.0
            total_error = 0.0
            metric_count = 0
            
            for metric_name, expected_value in expected_metrics.items():
                calculated_value = calculated_metrics.get(metric_name)
                if calculated_value is not None and expected_value != 0:
                    error_pct = abs(calculated_value - expected_value) / abs(expected_value)
                    total_error += error_pct
                    metric_count += 1
            
            if metric_count > 0:
                avg_error = total_error / metric_count
                # 误差越大，扣分越多（非线性扣分）
                score = 100.0 * (1 - min(avg_error, 1.0))  # 最多扣100分
            
            return max(0.0, min(100.0, score))
        except Exception:
            return None
    
    def _calculate_score(self, analysis_result: Dict[str, Any]) -> Optional[float]:
        """基于分析结果计算评分（0-100）- 向后兼容方法"""
        try:
            score = 100.0
            
            # 根据错误数量扣分
            error_detection = analysis_result.get('dynamic_analysis', {}).get('error_detection', [])
            if isinstance(error_detection, list):
                score -= len(error_detection) * 10  # 每个错误扣10分
            
            # 根据静态分析问题扣分
            static_analysis = analysis_result.get('static_analysis', {})
            if isinstance(static_analysis, dict):
                syntax_check = static_analysis.get('syntax_check', '')
                if syntax_check != '通过':
                    score -= 20
            
            return max(0.0, min(100.0, score))
        except Exception:
            return None


