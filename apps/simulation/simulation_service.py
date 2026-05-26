"""
无头仿真器服务 (Headless Simulator Service)

提供轻量级的SPICE仿真功能，只返回关键指标而不返回完整的波形数据。
适用于批量评测和自动化测试场景。
"""

import re
import tempfile
import os
import math
from typing import Dict, Any, Optional, List
import numpy as np

try:
    from PySpice.Spice.Netlist import Circuit
    from PySpice.Spice.Parser import SpiceParser
    from PySpice.Unit import *
    PYSPICE_AVAILABLE = True
except ImportError:
    PYSPICE_AVAILABLE = False
    Circuit = None
    SpiceParser = None

from utils.logger_manager import get_logger

logger = get_logger(__name__)


def run_netlist_and_extract_metrics(netlist_str: str) -> Dict[str, Any]:
    """
    运行SPICE Netlist并提取关键指标（无头仿真器）
    
    只返回关键标量值，不返回波形数据，适用于批量评测场景。
    
    Args:
        netlist_str: SPICE Netlist字符串
        
    Returns:
        包含以下字段的字典：
        - success: bool, 是否成功
        - analysis_type: str, 分析类型 ('tran', 'ac', 'op', 'dc')
        - metrics: dict, 关键指标
            - v_pp: 峰峰值 (max - min)
            - v_avg: 平均值/直流偏置点
            - gain: 增益 (AC分析时)
            - v_peak: 峰值
            - v_min: 最小值
        - error: str, 错误信息（如果失败）
        - node_metrics: dict, 各节点的指标 {node_name: {v_pp, v_avg, ...}}
    """
    if not PYSPICE_AVAILABLE:
        return {
            'success': False,
            'error': 'PySpice未安装。请运行: pip install PySpice'
        }
    
    try:
        # 检测分析类型
        analysis_type = _detect_analysis_type(netlist_str)
        logger.info(f"检测到分析类型: {analysis_type}")
        
        # 解析Netlist
        try:
            parser = SpiceParser(source=netlist_str)
            circuit = parser.build_circuit()
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Netlist解析失败: {error_msg}")
            return {
                'success': False,
                'error': f'Netlist解析错误: {error_msg}'
            }
        
        # 运行仿真
        try:
            simulator = circuit.simulator(temperature=25, nominal_temperature=25)
            
            if analysis_type == 'tran':
                result = _run_transient_analysis(simulator, netlist_str, circuit)
            elif analysis_type == 'ac':
                result = _run_ac_analysis(simulator, netlist_str, circuit)
            elif analysis_type == 'op':
                result = _run_op_analysis(simulator, circuit)
            elif analysis_type == 'dc':
                result = _run_dc_analysis(simulator, netlist_str, circuit)
            else:
                return {
                    'success': False,
                    'error': f'不支持的分析类型: {analysis_type}'
                }
            
            result['analysis_type'] = analysis_type
            return result
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"仿真执行失败: {error_msg}", exc_info=True)
            return {
                'success': False,
                'error': f'仿真执行错误: {error_msg}',
                'analysis_type': analysis_type
            }
            
    except Exception as e:
        error_msg = str(e)
        logger.error(f"无头仿真器执行失败: {error_msg}", exc_info=True)
        return {
            'success': False,
            'error': f'仿真器错误: {error_msg}'
        }


def _detect_analysis_type(netlist_str: str) -> str:
    """检测Netlist中的分析类型"""
    netlist_lower = netlist_str.lower()
    
    if '.tran' in netlist_lower:
        return 'tran'
    elif '.ac' in netlist_lower:
        return 'ac'
    elif '.dc' in netlist_lower:
        return 'dc'
    elif '.op' in netlist_lower:
        return 'op'
    else:
        # 默认使用工作点分析
        return 'op'


def _run_transient_analysis(simulator, netlist_str: str, circuit) -> Dict[str, Any]:
    """运行瞬态分析并提取指标"""
    try:
        # 提取.tran参数
        tran_params = _extract_tran_params(netlist_str)
        
        # 运行瞬态分析
        analysis = simulator.transient(**tran_params)
        
        # 提取所有节点的指标
        node_metrics = {}
        global_metrics = {}
        
        # 获取所有节点
        node_names = list(analysis.nodes) if hasattr(analysis, 'nodes') else []
        
        if not node_names:
            return {
                'success': True,
                'metrics': {},
                'node_metrics': {},
                'message': '未找到任何节点数据'
            }
        
        # 提取每个节点的指标
        for node_name in node_names:
            try:
                waveform = analysis[node_name]
                
                # 转换为numpy数组
                if hasattr(waveform, 'data'):
                    data = np.array(waveform.data, dtype=float)
                elif hasattr(waveform, 'as_ndarray'):
                    data = waveform.as_ndarray()
                else:
                    data = np.array(waveform, dtype=float)
                
                if len(data) == 0:
                    continue
                
                # 计算关键指标
                v_max = float(np.max(data))
                v_min = float(np.min(data))
                v_pp = float(v_max - v_min)  # 峰峰值
                v_avg = float(np.mean(data))  # 平均值/直流偏置点
                v_rms = float(np.sqrt(np.mean(data**2)))  # RMS值
                
                node_metrics[node_name] = {
                    'v_pp': v_pp,
                    'v_avg': v_avg,
                    'v_peak': v_max,
                    'v_min': v_min,
                    'v_rms': v_rms
                }
                
                # 如果只有一个节点，也作为全局指标
                if len(node_names) == 1:
                    global_metrics = node_metrics[node_name].copy()
                    
            except Exception as e:
                logger.warning(f"提取节点 {node_name} 的指标失败: {e}")
                continue
        
        # 如果有多个节点，选择第一个作为主要指标（或可以自定义选择逻辑）
        if not global_metrics and node_metrics:
            first_node = list(node_metrics.keys())[0]
            global_metrics = node_metrics[first_node].copy()
        
        return {
            'success': True,
            'metrics': global_metrics,
            'node_metrics': node_metrics
        }
        
    except Exception as e:
        raise Exception(f"瞬态分析失败: {str(e)}")


def _run_ac_analysis(simulator, netlist_str: str, circuit) -> Dict[str, Any]:
    """运行交流分析并提取指标（增益等）"""
    try:
        # 提取.ac参数
        ac_params = _extract_ac_params(netlist_str)
        
        # 运行交流分析
        analysis = simulator.ac(**ac_params)
        
        # 提取所有节点的指标
        node_metrics = {}
        global_metrics = {}
        
        # 获取所有节点
        node_names = list(analysis.nodes) if hasattr(analysis, 'nodes') else []
        
        if not node_names:
            return {
                'success': True,
                'metrics': {},
                'node_metrics': {},
                'message': '未找到任何节点数据'
            }
        
        # 尝试识别输入和输出节点（简单启发式方法）
        input_node = None
        output_node = None
        
        # 查找可能的输入节点（通常命名为in, input, vin等）
        for node in node_names:
            node_lower = str(node).lower()
            if any(keyword in node_lower for keyword in ['in', 'input', 'vin', 'v_in']):
                input_node = node
                break
        
        # 查找可能的输出节点（通常命名为out, output, vout, v_out等）
        for node in node_names:
            node_lower = str(node).lower()
            if any(keyword in node_lower for keyword in ['out', 'output', 'vout', 'v_out']):
                output_node = node
                break
        
        # 如果没有找到，使用前两个节点
        if not input_node and len(node_names) >= 1:
            input_node = node_names[0]
        if not output_node and len(node_names) >= 2:
            output_node = node_names[1]
        
        # 提取每个节点的指标
        input_magnitude = None
        output_magnitude = None
        
        for node_name in node_names:
            try:
                waveform = analysis[node_name]
                
                # 获取幅度（复数形式的绝对值）
                if hasattr(waveform, 'data'):
                    # AC分析返回复数
                    complex_data = np.array(waveform.data, dtype=complex)
                    magnitude = np.abs(complex_data)
                elif hasattr(waveform, 'as_ndarray'):
                    complex_data = waveform.as_ndarray()
                    magnitude = np.abs(complex_data)
                else:
                    magnitude = np.abs(np.array(waveform, dtype=complex))
                
                if len(magnitude) == 0:
                    continue
                
                # 计算关键指标
                v_max = float(np.max(magnitude))
                v_min = float(np.min(magnitude))
                v_pp = float(v_max - v_min)
                v_avg = float(np.mean(magnitude))
                v_rms = float(np.sqrt(np.mean(magnitude**2)))
                
                node_metrics[node_name] = {
                    'v_pp': v_pp,
                    'v_avg': v_avg,
                    'v_peak': v_max,
                    'v_min': v_min,
                    'v_rms': v_rms
                }
                
                # 记录输入输出幅度
                if node_name == input_node:
                    input_magnitude = v_max
                if node_name == output_node:
                    output_magnitude = v_max
                    
            except Exception as e:
                logger.warning(f"提取节点 {node_name} 的指标失败: {e}")
                continue
        
        # 计算增益
        gain = None
        gain_db = None
        if input_magnitude and output_magnitude and input_magnitude > 0:
            gain = float(output_magnitude / input_magnitude)
            gain_db = float(20 * math.log10(gain)) if gain > 0 else None
        
        # 构建全局指标
        if node_metrics:
            first_node = list(node_metrics.keys())[0]
            global_metrics = node_metrics[first_node].copy()
        
        if gain is not None:
            global_metrics['gain'] = gain
        if gain_db is not None:
            global_metrics['gain_db'] = gain_db
        
        return {
            'success': True,
            'metrics': global_metrics,
            'node_metrics': node_metrics,
            'input_node': str(input_node) if input_node else None,
            'output_node': str(output_node) if output_node else None
        }
        
    except Exception as e:
        raise Exception(f"交流分析失败: {str(e)}")


def _run_op_analysis(simulator, circuit) -> Dict[str, Any]:
    """运行直流工作点分析"""
    try:
        analysis = simulator.operating_point()
        
        node_metrics = {}
        global_metrics = {}
        
        # 获取所有节点
        node_names = list(analysis.nodes) if hasattr(analysis, 'nodes') else []
        
        for node_name in node_names:
            try:
                voltage = float(analysis[node_name])
                node_metrics[node_name] = {
                    'v_avg': voltage,  # 工作点电压
                    'v_peak': voltage,
                    'v_min': voltage,
                    'v_pp': 0.0  # 工作点没有变化
                }
            except Exception as e:
                logger.warning(f"提取节点 {node_name} 的工作点失败: {e}")
                continue
        
        if node_metrics:
            first_node = list(node_metrics.keys())[0]
            global_metrics = node_metrics[first_node].copy()
        
        return {
            'success': True,
            'metrics': global_metrics,
            'node_metrics': node_metrics
        }
        
    except Exception as e:
        raise Exception(f"工作点分析失败: {str(e)}")


def _run_dc_analysis(simulator, netlist_str: str, circuit) -> Dict[str, Any]:
    """运行直流扫描分析"""
    try:
        dc_params = _extract_dc_params(netlist_str)
        analysis = simulator.dc(**dc_params)
        
        node_metrics = {}
        global_metrics = {}
        
        node_names = list(analysis.nodes) if hasattr(analysis, 'nodes') else []
        
        for node_name in node_names:
            try:
                waveform = analysis[node_name]
                
                if hasattr(waveform, 'data'):
                    data = np.array(waveform.data, dtype=float)
                else:
                    data = np.array(waveform, dtype=float)
                
                if len(data) == 0:
                    continue
                
                v_max = float(np.max(data))
                v_min = float(np.min(data))
                v_pp = float(v_max - v_min)
                v_avg = float(np.mean(data))
                
                node_metrics[node_name] = {
                    'v_pp': v_pp,
                    'v_avg': v_avg,
                    'v_peak': v_max,
                    'v_min': v_min
                }
                
            except Exception as e:
                logger.warning(f"提取节点 {node_name} 的指标失败: {e}")
                continue
        
        if node_metrics:
            first_node = list(node_metrics.keys())[0]
            global_metrics = node_metrics[first_node].copy()
        
        return {
            'success': True,
            'metrics': global_metrics,
            'node_metrics': node_metrics
        }
        
    except Exception as e:
        raise Exception(f"直流扫描分析失败: {str(e)}")


def _extract_tran_params(netlist_str: str) -> Dict[str, Any]:
    """从netlist中提取.tran参数"""
    match = re.search(r'\.tran\s+([^\n]+)', netlist_str, re.IGNORECASE)
    if match:
        params_str = match.group(1)
        parts = params_str.split()
        step_time = float(parts[0]) if len(parts) > 0 else 1e-6
        stop_time = float(parts[1]) if len(parts) > 1 else 1e-3
        return {'step_time': step_time, 'stop_time': stop_time}
    return {'step_time': 1e-6, 'stop_time': 1e-3}


def _extract_ac_params(netlist_str: str) -> Dict[str, Any]:
    """从netlist中提取.ac参数"""
    match = re.search(r'\.ac\s+([^\n]+)', netlist_str, re.IGNORECASE)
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


def _extract_dc_params(netlist_str: str) -> Dict[str, Any]:
    """从netlist中提取.dc参数"""
    match = re.search(r'\.dc\s+([^\n]+)', netlist_str, re.IGNORECASE)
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


