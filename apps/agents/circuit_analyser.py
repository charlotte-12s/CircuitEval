"""
电路分析Agent

基于LLM对SPICE Netlist进行静态分析和动态仿真结果分析。
"""

from typing import Dict, Any, Optional
import json
from langchain_core.messages import SystemMessage, HumanMessage

from ..llm.base import BaseLLMService
from ..knowledge.service import KnowledgeService
from .prompts import CircuitAnalyserPrompt
from utils.logger_manager import get_logger


class CircuitAnalyserAgent:
    """电路分析Agent - 分析SPICE Netlist并生成诊断报告"""
    
    def __init__(
        self, 
        llm_service: BaseLLMService, 
        knowledge_service: Optional[KnowledgeService] = None
    ):
        self.llm_service = llm_service
        self.knowledge_service = knowledge_service
        self.prompt = CircuitAnalyserPrompt()
        self.logger = get_logger(self.__class__.__name__)
    
    def analyse(
        self, 
        netlist_content: str,
        simulation_results: Optional[Dict[str, Any]] = None,
        expected_metrics: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        分析电路Netlist和仿真结果
        
        Args:
            netlist_content: SPICE Netlist文本内容
            simulation_results: 仿真结果（来自PySpice）
            expected_metrics: 期望的关键指标（用于误差分析）
            
        Returns:
            分析结果字典，包含：
            - static_analysis: 静态分析（语法、结构等）
            - dynamic_analysis: 动态分析（仿真结果分析）
            - error_detection: 错误检测
            - suggestions: 改进建议
        """
        try:
            self.logger.info("开始电路分析...")
            
            # 获取知识库上下文（电路错误案例）
            knowledge_context = self._get_knowledge_context(netlist_content)
            
            # 格式化消息
            messages = self.prompt.format_messages(
                netlist_content=netlist_content,
                simulation_results=json.dumps(simulation_results, indent=2) if simulation_results else "无仿真结果",
                expected_metrics=json.dumps(expected_metrics, indent=2) if expected_metrics else "无期望指标",
                knowledge_context=knowledge_context
            )
            
            self.logger.info(f"构建后的分析提示词: \n{'='*50}\n{messages}\n{'='*50}")
            
            # 调用LLM服务
            response = self.llm_service.invoke(messages)
            result_content = response.content if hasattr(response, 'content') else str(response)
            
            self.logger.info(f"LLM原始响应: \n{'='*50}\n{result_content}\n{'='*50}")
            
            # 解析JSON结果
            analysis_result = self._parse_analysis_result(result_content)
            
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"电路分析过程出错: {str(e)}", exc_info=True)
            raise Exception(f"电路分析失败: {str(e)}")
    
    def _get_knowledge_context(self, netlist_content: str) -> str:
        """从知识库获取相关的电路错误案例"""
        try:
            if not self.knowledge_service:
                return ""
            
            # 使用netlist的关键部分进行搜索
            # 提取关键信息（如元件类型、分析类型等）
            search_query = self._extract_search_keywords(netlist_content)
            knowledge = self.knowledge_service.search_relevant_knowledge(
                search_query, 
                top_k=3,
                min_score_threshold=0.5
            )
            
            if knowledge:
                return f"相关错误案例参考：\n{knowledge}"
        except Exception as e:
            self.logger.warning(f"获取知识上下文失败: {str(e)}")
        return ""
    
    def _extract_search_keywords(self, netlist_content: str) -> str:
        """从netlist中提取搜索关键词"""
        keywords = []
        
        # 提取分析类型
        if '.tran' in netlist_content.lower():
            keywords.append('瞬态分析')
        if '.ac' in netlist_content.lower():
            keywords.append('交流分析')
        if '.dc' in netlist_content.lower():
            keywords.append('直流分析')
        if '.op' in netlist_content.lower():
            keywords.append('工作点分析')
        
        # 提取元件类型
        if 'R' in netlist_content:
            keywords.append('电阻')
        if 'C' in netlist_content:
            keywords.append('电容')
        if 'L' in netlist_content:
            keywords.append('电感')
        if 'V' in netlist_content or 'I' in netlist_content:
            keywords.append('电源')
        
        return ' '.join(keywords) if keywords else '电路分析'
    
    def _parse_analysis_result(self, response: str) -> Dict[str, Any]:
        """解析LLM返回的分析结果"""
        try:
            # 尝试提取JSON部分
            json_str = self._extract_json_from_response(response)
            if json_str:
                return json.loads(json_str)
            
            # 如果无法解析JSON，返回结构化文本
            return {
                'static_analysis': {
                    'syntax_check': '未知',
                    'structure_analysis': response[:500]  # 截取前500字符
                },
                'dynamic_analysis': {
                    'metrics_analysis': '无法解析',
                    'error_detection': []
                },
                'suggestions': []
            }
        except json.JSONDecodeError as e:
            self.logger.error(f"解析分析结果失败: {str(e)}")
            raise ValueError(f"无法解析分析结果: {str(e)}")
    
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


