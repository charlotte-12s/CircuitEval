"""
PySpice 电路仿真引擎

提供SPICE Netlist的解析、仿真执行和结果提取功能。
"""

import re
import tempfile
import os
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

try:
    from PySpice.Spice.Netlist import Circuit
    from PySpice.Spice.Parser import SpiceParser
    from PySpice.Probe import WaveForm
    from PySpice.Unit import *
    PYSPICE_AVAILABLE = True
except ImportError:
    PYSPICE_AVAILABLE = False
    Circuit = None
    SpiceParser = None

from utils.logger_manager import get_logger

logger = get_logger(__name__)


class SimulationEngine:
    """电路仿真引擎"""
    
    def __init__(self):
        if not PYSPICE_AVAILABLE:
            raise ImportError(
                "PySpice未安装。请运行: pip install PySpice"
            )
        self.logger = get_logger(self.__class__.__name__)
    
    def parse_netlist(self, netlist_content: str) -> Dict[str, Any]:
        """
        解析SPICE Netlist，提取电路信息
        
        Args:
            netlist_content: SPICE Netlist文本内容
            
        Returns:
            包含电路信息的字典
        """
        try:
            # 使用PySpice解析器
            parser = SpiceParser(source=netlist_content)
            circuit = parser.build_circuit()
            
            # 提取基本信息
            circuit_info = {
                'title': circuit.title if hasattr(circuit, 'title') else 'Untitled',
                'elements': [],
                'nodes': list(circuit.node_names) if hasattr(circuit, 'node_names') else [],
                'analysis_commands': []
            }
            
            # 提取元件信息
            for element in circuit.elements:
                element_info = {
                    'name': element.name,
                    'type': type(element).__name__,
                    'nodes': getattr(element, 'nodes', []),
                }
                # 提取参数
                if hasattr(element, 'value'):
                    element_info['value'] = str(element.value)
                circuit_info['elements'].append(element_info)
            
            # 提取分析命令（.tran, .ac, .dc等）
            analysis_patterns = [
                r'\.tran\s+([^\n]+)',
                r'\.ac\s+([^\n]+)',
                r'\.dc\s+([^\n]+)',
                r'\.op\s+([^\n]+)',
            ]
            for pattern in analysis_patterns:
                matches = re.findall(pattern, netlist_content, re.IGNORECASE)
                circuit_info['analysis_commands'].extend(matches)
            
            return circuit_info
            
        except Exception as e:
            self.logger.error(f"解析Netlist失败: {str(e)}", exc_info=True)
            raise ValueError(f"Netlist解析失败: {str(e)}")
    
    def run_simulation(
        self, 
        netlist_content: str,
        analysis_type: str = 'op'
    ) -> Dict[str, Any]:
        """
        运行电路仿真
        
        Args:
            netlist_content: SPICE Netlist文本内容
            analysis_type: 分析类型 ('op', 'tran', 'ac', 'dc')
            
        Returns:
            包含仿真结果的字典
        """
        try:
            # 创建临时文件
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix='.cir',
                delete=False,
                encoding='utf-8'
            ) as f:
                f.write(netlist_content)
                temp_file = f.name
            
            try:
                # 解析并构建电路
                parser = SpiceParser(source=netlist_content)
                circuit = parser.build_circuit()
                
                # 根据分析类型执行仿真
                simulator = circuit.simulator(temperature=25, nominal_temperature=25)
                
                if analysis_type == 'op':
                    # 直流工作点分析
                    analysis = simulator.operating_point()
                    results = self._extract_op_results(analysis)
                    
                elif analysis_type == 'tran':
                    # 瞬态分析
                    # 从netlist中提取.tran参数
                    tran_params = self._extract_tran_params(netlist_content)
                    analysis = simulator.transient(**tran_params)
                    results = self._extract_tran_results(analysis)
                    
                elif analysis_type == 'ac':
                    # 交流分析
                    ac_params = self._extract_ac_params(netlist_content)
                    analysis = simulator.ac(**ac_params)
                    results = self._extract_ac_results(analysis)
                    
                elif analysis_type == 'dc':
                    # 直流扫描
                    dc_params = self._extract_dc_params(netlist_content)
                    analysis = simulator.dc(**dc_params)
                    results = self._extract_dc_results(analysis)
                    
                else:
                    raise ValueError(f"不支持的分析类型: {analysis_type}")
                
                return {
                    'success': True,
                    'analysis_type': analysis_type,
                    'results': results,
                    'circuit_info': self._extract_circuit_summary(circuit)
                }
                
            finally:
                # 清理临时文件
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    
        except Exception as e:
            self.logger.error(f"仿真执行失败: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            }
    
    def _extract_op_results(self, analysis) -> Dict[str, Any]:
        """提取直流工作点分析结果"""
        results = {}
        try:
            # 提取节点电压
            for node_name in analysis.nodes:
                voltage = float(analysis[node_name])
                results[f'V({node_name})'] = voltage
        except Exception as e:
            self.logger.warning(f"提取OP结果时出错: {e}")
        return results
    
    def _extract_tran_results(self, analysis) -> Dict[str, Any]:
        """提取瞬态分析结果"""
        results = {}
        try:
            # 提取关键指标
            for node_name in analysis.nodes:
                waveform = analysis[node_name]
                if hasattr(waveform, 'data'):
                    data = waveform.data
                    results[f'V_peak({node_name})'] = float(max(data)) if len(data) > 0 else 0
                    results[f'V_min({node_name})'] = float(min(data)) if len(data) > 0 else 0
                    results[f'V_avg({node_name})'] = float(sum(data) / len(data)) if len(data) > 0 else 0
        except Exception as e:
            self.logger.warning(f"提取TRAN结果时出错: {e}")
        return results
    
    def _extract_ac_results(self, analysis) -> Dict[str, Any]:
        """提取交流分析结果"""
        import math
        results = {}
        try:
            # 提取增益、相位等
            for node_name in analysis.nodes:
                waveform = analysis[node_name]
                if hasattr(waveform, 'data'):
                    # 计算增益（dB）
                    max_abs = max(abs(float(x)) for x in waveform.data) if len(waveform.data) > 0 else 0
                    gain_db = 20 * math.log10(max_abs) if max_abs > 0 else 0
                    results[f'Gain({node_name})'] = float(gain_db)
        except Exception as e:
            self.logger.warning(f"提取AC结果时出错: {e}")
        return results
    
    def _extract_dc_results(self, analysis) -> Dict[str, Any]:
        """提取直流扫描结果"""
        results = {}
        try:
            # 类似OP结果提取
            for node_name in analysis.nodes:
                waveform = analysis[node_name]
                if hasattr(waveform, 'data'):
                    results[f'DC({node_name})'] = list(waveform.data)
        except Exception as e:
            self.logger.warning(f"提取DC结果时出错: {e}")
        return results
    
    def _extract_tran_params(self, netlist_content: str) -> Dict[str, Any]:
        """从netlist中提取.tran参数"""
        match = re.search(r'\.tran\s+([^\n]+)', netlist_content, re.IGNORECASE)
        if match:
            params_str = match.group(1)
            # 解析参数（简化版，实际需要更复杂的解析）
            parts = params_str.split()
            step_time = float(parts[0]) if len(parts) > 0 else 1e-6
            stop_time = float(parts[1]) if len(parts) > 1 else 1e-3
            return {'step_time': step_time, 'stop_time': stop_time}
        return {'step_time': 1e-6, 'stop_time': 1e-3}
    
    def _extract_ac_params(self, netlist_content: str) -> Dict[str, Any]:
        """从netlist中提取.ac参数"""
        match = re.search(r'\.ac\s+([^\n]+)', netlist_content, re.IGNORECASE)
        if match:
            params_str = match.group(1)
            parts = params_str.split()
            variation_type = parts[0] if len(parts) > 0 else 'dec'
            num_points = int(parts[1]) if len(parts) > 1 else 10
            start_freq = float(parts[2]) if len(parts) > 2 else 1
            stop_freq = float(parts[3]) if len(parts) > 3 else 1e6
            return {
                'variation_type': variation_type,
                'num_points': num_points,
                'start_frequency': start_freq,
                'stop_frequency': stop_freq
            }
        return {
            'variation_type': 'dec',
            'num_points': 10,
            'start_frequency': 1,
            'stop_frequency': 1e6
        }
    
    def _extract_dc_params(self, netlist_content: str) -> Dict[str, Any]:
        """从netlist中提取.dc参数"""
        match = re.search(r'\.dc\s+([^\n]+)', netlist_content, re.IGNORECASE)
        if match:
            params_str = match.group(1)
            parts = params_str.split()
            source_name = parts[0] if len(parts) > 0 else 'V1'
            start = float(parts[1]) if len(parts) > 1 else 0
            stop = float(parts[2]) if len(parts) > 2 else 5
            step = float(parts[3]) if len(parts) > 3 else 0.1
            return {
                'source': source_name,
                'start': start,
                'stop': stop,
                'step': step
            }
        return {'source': 'V1', 'start': 0, 'stop': 5, 'step': 0.1}
    
    def _extract_circuit_summary(self, circuit) -> Dict[str, Any]:
        """提取电路摘要信息"""
        return {
            'element_count': len(circuit.elements) if hasattr(circuit, 'elements') else 0,
            'node_count': len(circuit.node_names) if hasattr(circuit, 'node_names') else 0,
        }
    
    def extract_key_metrics(self, simulation_results: Dict[str, Any]) -> Dict[str, float]:
        """
        从仿真结果中提取关键指标
        
        Args:
            simulation_results: 仿真结果字典
            
        Returns:
            关键指标字典（如V_peak, Gain等）
        """
        metrics = {}
        results = simulation_results.get('results', {})
        
        # 提取所有V_peak值
        for key, value in results.items():
            if 'V_peak' in key:
                metrics[key] = float(value)
            elif 'Gain' in key:
                metrics[key] = float(value)
            elif key.startswith('V(') and isinstance(value, (int, float)):
                metrics[key] = float(value)
        
        return metrics

