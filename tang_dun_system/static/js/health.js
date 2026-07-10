// static/js/health.js
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 health.js 开始加载...');

    // 检查API是否可用
    if (!window.HealthAPI) {
        console.error('❌ HealthAPI未定义！请检查api.js是否加载成功');
        return;
    }

    console.log('✅ HealthAPI已加载，submit方法:', typeof window.HealthAPI.submit);
    console.log('✅ HealthAPI已加载，list方法:', typeof window.HealthAPI.list);

    // 提交健康数据
    const healthForm = document.getElementById('health-form');
    if (healthForm) {
        healthForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            console.log('📤 提交健康数据表单...');

            try {
                // 构造包含模型核心特征的数据对象
                const data = {
                    user_id: parseInt(document.getElementById('health-user-id')?.value || 0),
                    HighBP: parseInt(document.getElementById('high-bp')?.value || 0),
                    HighChol: parseInt(document.getElementById('high-chol')?.value || 0),
                    BMI: parseFloat(document.getElementById('bmi')?.value || 0),
                    Smoker: parseInt(document.getElementById('smoker')?.value || 0),
                    PhysActivity: parseInt(document.getElementById('phys-activity')?.value || 0),
                    Age: parseInt(document.getElementById('age-group')?.value || 1),
                };

                console.log('📤 提交数据:', data);

                if (!window.HealthAPI || typeof window.HealthAPI.submit !== 'function') {
                    alert('系统错误：HealthAPI未正确加载');
                    return;
                }

                const result = await window.HealthAPI.submit(data);
                console.log('📥 提交结果:', result);

                if (result && result.code === 200) {
                    alert(`提交成功！健康数据ID：${result.data.health_id}`);
                    healthForm.reset();
                } else {
                    alert(result?.msg || '提交失败');
                }
            } catch (error) {
                console.error('❌ 健康数据提交失败:', error);
                alert('提交失败：' + error.message);
            }
        });
    }

    // 查询健康数据
    const queryHealthBtn = document.getElementById('query-health-btn');
    if (queryHealthBtn) {
        queryHealthBtn.addEventListener('click', async function() {
            const userId = document.getElementById('health-list-user-id')?.value;
            if (!userId) {
                alert('请输入用户ID');
                return;
            }

            try {
                console.log('📤 查询健康数据，用户ID:', userId);

                if (!window.HealthAPI || typeof window.HealthAPI.list !== 'function') {
                    alert('系统错误：HealthAPI未正确加载');
                    return;
                }

                const result = await window.HealthAPI.list(userId);
                console.log('📥 查询结果:', result);

                if (result && result.code === 200) {
                    displayHealthData(result.data);
                } else {
                    alert(result?.msg || '查询失败');
                }
            } catch (error) {
                console.error('❌ 查询失败:', error);
                alert('查询失败：' + error.message);
            }
        });
    }

    // 显示健康数据
    function displayHealthData(data) {
        const listElement = document.getElementById('health-data-list');
        if (!listElement) return;

        listElement.innerHTML = '';

        if (!data || data.length === 0) {
            listElement.innerHTML = '<tr><td colspan="10" style="text-align:center;">暂无数据</td></tr>';
            return;
        }

        data.forEach(item => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${item.id || item.data_id || '-'}</td>
                <td>${item.HighBP === 1 ? '是' : item.HighBP === 0 ? '否' : '-'}</td>
                <td>${item.HighChol === 1 ? '是' : item.HighChol === 0 ? '否' : '-'}</td>
                <td>${item.BMI || '-'}</td>
                <td>${item.Smoker === 1 ? '是' : item.Smoker === 0 ? '否' : '-'}</td>
                <td>${item.PhysActivity === 1 ? '有' : item.PhysActivity === 0 ? '无' : '-'}</td>
                <td>${getAgeGroupName(item.Age) || item.Age || '-'}</td>
                <td>${item.blood_glucose || '-'}</td>
                <td>${item.record_time || item.input_time || '-'}</td>
                <td>
                    <button class="btn btn-sm btn-primary predict-btn"
                            data-id="${item.id || item.data_id}"
                            data-user="${item.user_id}">预测风险</button>
                </td>
            `;
            listElement.appendChild(tr);
        });

        // 绑定预测按钮事件
        document.querySelectorAll('.predict-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                const healthId = this.getAttribute('data-id');
                const userId = this.getAttribute('data-user');
                predictWithData(healthId, userId);
            });
        });
    }

    // 跳转到预测页面
    function predictWithData(healthId, userId) {
        // 切换导航到预测页面
        document.querySelectorAll('.nav-menu a').forEach(l => l.classList.remove('active'));
        document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));

        const predictLink = document.querySelector('.nav-menu a[href="#predict"]');
        if (predictLink) predictLink.classList.add('active');

        const predictSection = document.getElementById('predict');
        if (predictSection) predictSection.classList.add('active');

        // 填充预测表单
        const healthIdInput = document.getElementById('predict-health-id');
        const userIdInput = document.getElementById('predict-user-id');
        const directPredict = document.getElementById('direct-predict');
        const directForm = document.getElementById('direct-predict-form');

        if (healthIdInput) healthIdInput.value = healthId;
        if (userIdInput) userIdInput.value = userId;
        if (directPredict) directPredict.checked = false;
        if (directForm) directForm.classList.add('hidden');
    }

    // 辅助函数：年龄组编码转中文名称
    function getAgeGroupName(ageCode) {
        const ageMap = {
            1: '18-24岁', 2: '25-29岁', 3: '30-34岁', 4: '35-39岁',
            5: '40-44岁', 6: '45-49岁', 7: '50-54岁', 8: '55-59岁',
            9: '60-64岁', 10: '65-69岁', 11: '70-74岁', 12: '75-79岁',
            13: '80岁以上'
        };
        return ageMap[ageCode] || '未知';
    }

    console.log('✅ health.js 初始化完成');
});