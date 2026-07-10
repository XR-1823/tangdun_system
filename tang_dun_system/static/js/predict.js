// static/js/predict.js
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 predict.js 开始加载...');

    // 检查API是否可用
    if (!window.PredictAPI) {
        console.error('❌ PredictAPI未定义！请检查api.js是否加载成功');
        return;
    }

    console.log('✅ PredictAPI已加载，risk方法:', typeof window.PredictAPI.risk);
    console.log('✅ PredictAPI已加载，result方法:', typeof window.PredictAPI.result);

    // 直接预测开关交互
    const directPredictCheckbox = document.getElementById('direct-predict');
    const directPredictForm = document.getElementById('direct-predict-form');
    const predictHealthIdGroup = document.getElementById('predict-health-id')?.closest('.form-group');

    if (directPredictCheckbox && directPredictForm) {
        directPredictCheckbox.addEventListener('change', function() {
            if (this.checked) {
                directPredictForm.classList.remove('hidden');
                if (predictHealthIdGroup) predictHealthIdGroup.style.display = 'none';
            } else {
                directPredictForm.classList.add('hidden');
                if (predictHealthIdGroup) predictHealthIdGroup.style.display = 'block';
            }
        });
    }

    // 风险预测表单提交
    const predictForm = document.getElementById('predict-form');
    if (predictForm) {
        predictForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            console.log('📤 提交预测请求...');

            try {
                const isDirectPredict = document.getElementById('direct-predict')?.checked || false;
                let data = {};

                if (isDirectPredict) {
                    // 直接输入特征预测
                    data = {
                        user_id: parseInt(document.getElementById('predict-user-id')?.value || 0),
                        direct_predict: true,
                        HighBP: parseInt(document.getElementById('direct-high-bp')?.value || 0),
                        HighChol: parseInt(document.getElementById('direct-high-chol')?.value || 0),
                        BMI: parseFloat(document.getElementById('direct-bmi')?.value || 0),
                        Smoker: parseInt(document.getElementById('direct-smoker')?.value || 0),
                        PhysActivity: parseInt(document.getElementById('direct-phys-activity')?.value || 0),
                        Age: parseInt(document.getElementById('direct-age-group')?.value || 1)
                    };
                } else {
                    // 基于健康数据ID预测
                    data = {
                        health_id: parseInt(document.getElementById('predict-health-id')?.value || 0),
                        user_id: parseInt(document.getElementById('predict-user-id')?.value || 0),
                        direct_predict: false
                    };
                }

                // 验证必要字段
                if (!data.user_id) {
                    alert('请输入用户ID');
                    return;
                }

                if (!isDirectPredict && !data.health_id) {
                    alert('请输入健康数据ID');
                    return;
                }

                console.log('📤 预测数据:', data);

                // 显示加载状态
                const submitBtn = this.querySelector('button[type="submit"]');
                const originalText = submitBtn.textContent;
                submitBtn.disabled = true;
                submitBtn.textContent = '预测中...';

                // 调用预测接口
                const result = await window.PredictAPI.risk(data);

                if (result && result.code === 200) {
                    // 显示预测结果
                    const predictResult = document.getElementById('predict-result');
                    if (predictResult) {
                        predictResult.classList.remove('hidden');
                        document.getElementById('risk-level').textContent = result.data.risk_level || '未知';
                        document.getElementById('risk-score').textContent = result.data.risk_score || '0';
                        document.getElementById('risk-suggestion').textContent = result.data.suggestion || '暂无建议';
                    }
                    console.log('✅ 预测成功:', result.data);
                } else {
                    alert(result?.msg || '预测失败');
                }

                // 恢复按钮状态
                submitBtn.disabled = false;
                submitBtn.textContent = originalText;

            } catch (error) {
                console.error('❌ 预测失败:', error);
                alert('预测失败：' + error.message);
            }
        });
    }

    console.log('✅ predict.js 初始化完成');
});