/**
 * 电路提交页面脚本
 * 处理SPICE Netlist提交、指标对比显示和诊断报告渲染
 */

document.addEventListener('DOMContentLoaded', function() {
    const netlistEditor = document.getElementById('netlist-editor');
    const submitBtn = document.getElementById('submit-btn');
    const llmProviderSelect = document.getElementById('llm-provider');
    const loadingOverlay = document.getElementById('loading-overlay');
    const metricsTableBody = document.getElementById('metrics-table-body');
    const reportContent = document.getElementById('report-content');
    
    // 获取CSRF Token
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
    
    // 显示加载状态
    function showLoading() {
        loadingOverlay.classList.add('active');
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 分析中...';
    }
    
    // 隐藏加载状态
    function hideLoading() {
        loadingOverlay.classList.remove('active');
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fas fa-paper-plane"></i> 提交评测';
    }
    
    // 显示错误消息
    function showError(message) {
        reportContent.innerHTML = `
            <div class="alert alert-danger">
                <i class="fas fa-exclamation-triangle"></i> ${message}
            </div>
        `;
    }
    
    // 更新指标对比表格
    function updateMetricsTable(calculatedMetrics, expectedMetrics, errorAnalysis) {
        if (!calculatedMetrics || Object.keys(calculatedMetrics).length === 0) {
            metricsTableBody.innerHTML = `
                <tr>
                    <td colspan="4" class="empty-state">
                        <i class="fas fa-info-circle"></i>
                        <div>暂无指标数据</div>
                    </td>
                </tr>
            `;
            return;
        }
        
        let html = '';
        
        // 如果有expectedMetrics，进行对比
        if (expectedMetrics && Object.keys(expectedMetrics).length > 0) {
            // 获取所有指标名称（合并calculated和expected）
            const allMetrics = new Set([
                ...Object.keys(calculatedMetrics),
                ...Object.keys(expectedMetrics)
            ]);
            
            allMetrics.forEach(metricName => {
                const calculated = calculatedMetrics[metricName];
                const expected = expectedMetrics[metricName];
                
                // 判断状态
                let statusIcon = '<i class="fas fa-question-circle status-icon status-unknown"></i>';
                let statusText = '未知';
                
                if (errorAnalysis && errorAnalysis[metricName]) {
                    const errorInfo = errorAnalysis[metricName];
                    if (errorInfo.is_within_margin === true) {
                        statusIcon = '<i class="fas fa-check-circle status-icon status-pass"></i>';
                        statusText = '通过';
                    } else if (errorInfo.is_within_margin === false) {
                        statusIcon = '<i class="fas fa-times-circle status-icon status-fail"></i>';
                        statusText = '不通过';
                    }
                } else if (expected !== undefined && calculated !== undefined && expected !== 0) {
                    // 简单判断：如果误差小于10%认为通过
                    const error = Math.abs(calculated - expected) / Math.abs(expected);
                    if (error <= 0.1) {
                        statusIcon = '<i class="fas fa-check-circle status-icon status-pass"></i>';
                        statusText = '通过';
                    } else {
                        statusIcon = '<i class="fas fa-times-circle status-icon status-fail"></i>';
                        statusText = '不通过';
                    }
                }
                
                // 格式化数值显示
                const formatValue = (val) => {
                    if (val === undefined || val === null) return 'N/A';
                    if (typeof val === 'number') {
                        // 根据数值大小选择合适的精度
                        if (Math.abs(val) >= 1000) return val.toFixed(1);
                        if (Math.abs(val) >= 1) return val.toFixed(3);
                        return val.toFixed(6);
                    }
                    return val;
                };
                
                html += `
                    <tr>
                        <td><strong>${metricName}</strong></td>
                        <td>${formatValue(calculated)}</td>
                        <td>${formatValue(expected)}</td>
                        <td>${statusIcon} ${statusText}</td>
                    </tr>
                `;
            });
        } else {
            // 只有calculatedMetrics，只显示学生值
            Object.entries(calculatedMetrics).forEach(([metricName, value]) => {
                const formatValue = (val) => {
                    if (val === undefined || val === null) return 'N/A';
                    if (typeof val === 'number') {
                        if (Math.abs(val) >= 1000) return val.toFixed(1);
                        if (Math.abs(val) >= 1) return val.toFixed(3);
                        return val.toFixed(6);
                    }
                    return val;
                };
                
                html += `
                    <tr>
                        <td><strong>${metricName}</strong></td>
                        <td>${formatValue(value)}</td>
                        <td>-</td>
                        <td><i class="fas fa-info-circle status-icon status-unknown"></i> 无标准值</td>
                    </tr>
                `;
            });
        }
        
        if (html === '') {
            html = `
                <tr>
                    <td colspan="4" class="empty-state">
                        <i class="fas fa-info-circle"></i>
                        <div>暂无指标数据</div>
                    </td>
                </tr>
            `;
        }
        
        metricsTableBody.innerHTML = html;
    }
    
    // 渲染Markdown报告
    function renderMarkdownReport(markdownContent) {
        if (!markdownContent) {
            reportContent.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-file-medical"></i>
                    <div>暂无诊断报告</div>
                </div>
            `;
            return;
        }
        
        try {
            // 使用marked.js渲染Markdown
            if (typeof marked !== 'undefined') {
                const html = marked.parse(markdownContent);
                reportContent.innerHTML = html;
            } else {
                // 如果没有marked.js，使用简单的文本显示
                reportContent.innerHTML = `<pre>${markdownContent}</pre>`;
            }
        } catch (error) {
            console.error('Markdown渲染失败:', error);
            reportContent.innerHTML = `<pre>${markdownContent}</pre>`;
        }
    }
    
    // 提交评测
    submitBtn.addEventListener('click', async function() {
        const netlistContent = netlistEditor.value.trim();
        
        if (!netlistContent) {
            alert('请输入SPICE Netlist代码');
            netlistEditor.focus();
            return;
        }
        
        // 获取题目ID（如果有）
        const urlParams = new URLSearchParams(window.location.search);
        const problemId = urlParams.get('problem_id');
        
        showLoading();
        
        // 清空之前的结果
        metricsTableBody.innerHTML = `
            <tr>
                <td colspan="4" class="text-center">
                    <i class="fas fa-spinner fa-spin"></i> 分析中...
                </td>
            </tr>
        `;
        reportContent.innerHTML = `
            <div class="text-center">
                <i class="fas fa-spinner fa-spin"></i> 正在生成诊断报告...
            </div>
        `;
        
        try {
            const requestData = {
                student_netlist: netlistContent,
                llm_provider: llmProviderSelect.value,
            };
            
            // 如果有problem_id，添加到请求中
            if (problemId) {
                requestData.problem_id = parseInt(problemId);
            }
            
            const response = await fetch('/circuit/submit/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify(requestData)
            });
            
            const data = await response.json();
            
            if (data.success) {
                // 从error_analysis中提取expected_metrics
                let expectedMetrics = {};
                if (data.error_analysis && Object.keys(data.error_analysis).length > 0) {
                    expectedMetrics = Object.fromEntries(
                        Object.entries(data.error_analysis).map(([k, v]) => [k, v.expected])
                    );
                }
                
                // 更新指标对比表格
                updateMetricsTable(
                    data.calculated_metrics || {},
                    expectedMetrics,
                    data.error_analysis || {}
                );
                
                // 渲染诊断报告
                renderMarkdownReport(data.report_content || '');
                
                // 显示成功消息
                console.log('评测完成:', data);
            } else {
                showError(data.message || '评测失败，请检查Netlist代码是否正确');
                metricsTableBody.innerHTML = `
                    <tr>
                        <td colspan="4" class="text-center text-danger">
                            <i class="fas fa-exclamation-triangle"></i> 评测失败
                        </td>
                    </tr>
                `;
            }
        } catch (error) {
            console.error('提交失败:', error);
            showError('网络错误：' + error.message);
            metricsTableBody.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-danger">
                        <i class="fas fa-exclamation-triangle"></i> 网络错误
                    </td>
                </tr>
            `;
        } finally {
            hideLoading();
        }
    });
    
    // 保存LLM提供商选择到本地存储
    if (llmProviderSelect) {
        llmProviderSelect.addEventListener('change', function() {
            localStorage.setItem('circuit-submit-llm-provider', this.value);
        });
        
        // 恢复之前的选择
        const savedProvider = localStorage.getItem('circuit-submit-llm-provider');
        if (savedProvider) {
            for (let i = 0; i < llmProviderSelect.options.length; i++) {
                if (llmProviderSelect.options[i].value === savedProvider) {
                    llmProviderSelect.value = savedProvider;
                    break;
                }
            }
        }
    }
    
    // 代码编辑器自动调整高度
    if (netlistEditor) {
        // 初始设置高度
        const updateEditorHeight = () => {
            const container = netlistEditor.closest('.code-editor-wrapper');
            if (container) {
                const containerHeight = container.offsetHeight;
                netlistEditor.style.height = containerHeight + 'px';
            }
        };
        
        updateEditorHeight();
        window.addEventListener('resize', updateEditorHeight);
    }
});

