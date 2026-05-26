"""
无头仿真器服务测试示例

演示如何使用 run_netlist_and_extract_metrics 函数
"""

from simulation_service import run_netlist_and_extract_metrics


def test_transient_analysis():
    """测试瞬态分析"""
    print("=" * 50)
    print("测试1: 瞬态分析")
    print("=" * 50)
    
    netlist = """
* RC电路瞬态分析
V1 1 0 DC 5
R1 1 2 1k
C1 2 0 1u
.tran 1u 10m
.end
"""
    
    result = run_netlist_and_extract_metrics(netlist)
    
    if result['success']:
        print(f"分析类型: {result['analysis_type']}")
        print(f"关键指标:")
        for key, value in result['metrics'].items():
            print(f"  {key}: {value}")
        print(f"\n各节点指标:")
        for node, metrics in result.get('node_metrics', {}).items():
            print(f"  节点 {node}: {metrics}")
    else:
        print(f"失败: {result.get('error')}")
    
    print()


def test_ac_analysis():
    """测试交流分析（增益计算）"""
    print("=" * 50)
    print("测试2: 交流分析")
    print("=" * 50)
    
    netlist = """
* 简单放大器电路
V1 in 0 AC 1
R1 in out 10k
R2 out 0 100k
.ac dec 10 1 1Meg
.end
"""
    
    result = run_netlist_and_extract_metrics(netlist)
    
    if result['success']:
        print(f"分析类型: {result['analysis_type']}")
        print(f"输入节点: {result.get('input_node')}")
        print(f"输出节点: {result.get('output_node')}")
        print(f"关键指标:")
        for key, value in result['metrics'].items():
            print(f"  {key}: {value}")
    else:
        print(f"失败: {result.get('error')}")
    
    print()


def test_op_analysis():
    """测试直流工作点分析"""
    print("=" * 50)
    print("测试3: 直流工作点分析")
    print("=" * 50)
    
    netlist = """
* 简单分压电路
V1 1 0 DC 12
R1 1 2 10k
R2 2 0 2k
.op
.end
"""
    
    result = run_netlist_and_extract_metrics(netlist)
    
    if result['success']:
        print(f"分析类型: {result['analysis_type']}")
        print(f"关键指标:")
        for key, value in result['metrics'].items():
            print(f"  {key}: {value}")
    else:
        print(f"失败: {result.get('error')}")
    
    print()


def test_error_handling():
    """测试错误处理"""
    print("=" * 50)
    print("测试4: 错误处理")
    print("=" * 50)
    
    # 语法错误的Netlist
    bad_netlist = """
V1 1 0 DC 5
R1 1 2 1k
C1 2 0
.tran 1u 10m
.end
"""
    
    result = run_netlist_and_extract_metrics(bad_netlist)
    
    if not result['success']:
        print(f"成功捕获错误:")
        print(f"  错误信息: {result.get('error')}")
        print(f"  分析类型: {result.get('analysis_type', 'unknown')}")
    else:
        print("未检测到错误（这不应该发生）")
    
    print()


if __name__ == '__main__':
    print("无头仿真器服务测试\n")
    
    try:
        test_transient_analysis()
        test_ac_analysis()
        test_op_analysis()
        test_error_handling()
        
        print("=" * 50)
        print("所有测试完成")
        print("=" * 50)
        
    except ImportError as e:
        print(f"导入错误: {e}")
        print("请确保已安装PySpice: pip install PySpice")
    except Exception as e:
        print(f"测试过程中出错: {e}")


