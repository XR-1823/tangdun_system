// static/js/profile.js
console.log('🚀 profile.js 开始加载...');

// 全局变量
let currentUser = null;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ profile.js DOM加载完成');

    // 检查API是否可用
    if (!window.AuthAPI) {
        console.error('❌ AuthAPI未定义！请检查api.js是否加载成功');
        return;
    }

    console.log('✅ AuthAPI方法:', Object.keys(window.AuthAPI));

    // 检查登录状态
    checkLoginStatus();

    // 绑定编辑资料表单提交
    const editForm = document.getElementById('edit-profile-form');
    if (editForm) {
        editForm.addEventListener('submit', handleEditProfile);
    }

    // 绑定模态框关闭事件
    const closeBtns = document.querySelectorAll('#edit-profile-modal .close');
    closeBtns.forEach(btn => {
        btn.addEventListener('click', closeEditModal);
    });
});

// ============= 1. UI状态管理函数 =============
function checkLoginStatus() {
    const userId = localStorage.getItem('current_user_id');
    const username = localStorage.getItem('current_username');

    console.log('🔍 检查登录状态:', { userId, username });

    if (userId && username) {
        showLoggedInUI();
        window.AuthAPI.getProfile(userId).then(result => {
            if (result && result.code === 200) {
                console.log('✅ 用户验证成功');
                const currentSection = document.querySelector('.section.active');
                if (currentSection && currentSection.id === 'profile') {
                    loadUserProfile(userId);
                }
            } else {
                console.log('⚠️ 用户不存在，清除本地数据');
                localStorage.clear();
                window.location.reload();
            }
        }).catch(error => {
            console.error('❌ 验证用户失败:', error);
        });
    } else {
        showLoggedOutUI();
    }
}

function showLoggedInUI() {
    const profileLink = document.getElementById('profile-link');
    const loginBtn = document.getElementById('login-btn');
    const registerBtn = document.getElementById('register-btn');
    const logoutBtn = document.getElementById('logout-btn');

    if (profileLink) profileLink.style.display = 'inline-block';
    if (loginBtn) loginBtn.style.display = 'none';
    if (registerBtn) registerBtn.style.display = 'none';
    if (logoutBtn) logoutBtn.style.display = 'inline-block';
}

function showLoggedOutUI() {
    const profileLink = document.getElementById('profile-link');
    const loginBtn = document.getElementById('login-btn');
    const registerBtn = document.getElementById('register-btn');
    const logoutBtn = document.getElementById('logout-btn');

    if (profileLink) profileLink.style.display = 'none';
    if (loginBtn) loginBtn.style.display = 'inline-block';
    if (registerBtn) registerBtn.style.display = 'inline-block';
    if (logoutBtn) logoutBtn.style.display = 'none';

    const currentSection = document.querySelector('.section.active');
    if (currentSection && currentSection.id === 'profile') {
        switchToHome();
    }
}

function switchToHome() {
    document.querySelectorAll('.nav-menu a').forEach(l => l.classList.remove('active'));
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));

    const homeLink = document.querySelector('.nav-menu a[href="#home"]');
    if (homeLink) homeLink.classList.add('active');

    const homeSection = document.getElementById('home');
    if (homeSection) homeSection.classList.add('active');
}

// ============= 2. 用户信息加载函数 =============
async function loadUserProfile(userId) {
    try {
        console.log('📤 加载用户信息, userId:', userId);

        if (!window.AuthAPI.getProfile) {
            console.error('❌ AuthAPI.getProfile方法不存在');
            return;
        }

        const result = await window.AuthAPI.getProfile(userId);
        console.log('📥 用户信息:', result);

        if (result && result.code === 200) {
            currentUser = result.data;
            displayUserProfile(result.data);

            // 加载所有数据
            await loadUserStats(userId);
            await loadHealthHistory(userId);
            await loadPredictHistory(userId);     // 预加载预测历史

        } else {
            console.error('获取用户信息失败:', result?.msg);
            if (result?.code === 404 && result?.msg === '用户不存在') {
                alert('用户信息不存在，请重新登录');
                localStorage.clear();
                window.location.reload();
            } else {
                displayDefaultProfile();
            }
        }
    } catch (error) {
        console.error('❌ 加载用户信息失败:', error);
        displayDefaultProfile();
    }
}

function displayDefaultProfile() {
    const userId = localStorage.getItem('current_user_id');
    const username = localStorage.getItem('current_username');

    document.getElementById('profile-username').textContent = username || '未知用户';
    document.getElementById('profile-level').textContent = '个人用户';
    document.getElementById('profile-user-id').textContent = userId || '-';
    document.getElementById('info-user-id').textContent = userId || '-';
    document.getElementById('info-username').textContent = username || '-';
    document.getElementById('info-realname').textContent = username || '-';
}

function displayUserProfile(user) {
    document.getElementById('profile-username').textContent = user.username || '未知';
    document.getElementById('profile-level').textContent = user.role || '个人用户';
    document.getElementById('profile-user-id').textContent = user.user_id || '-';
    document.getElementById('info-user-id').textContent = user.user_id || '-';
    document.getElementById('info-username').textContent = user.username || '-';
    document.getElementById('info-realname').textContent = user.real_name || '-';
    document.getElementById('info-phone').textContent = user.phone || '-';
    document.getElementById('info-email').textContent = user.email || '-';
    document.getElementById('info-register-time').textContent = user.create_time || '-';
    document.getElementById('info-role').textContent = user.role || '个人用户';

    document.getElementById('edit-realname').value = user.real_name || '';
    document.getElementById('edit-phone').value = user.phone || '';
    document.getElementById('edit-email').value = user.email || '';
}

// ============= 3. 统计数据加载函数 =============
async function loadUserStats(userId) {
    try {
        if (!window.AuthAPI.getStats) {
            console.warn('⚠️ AuthAPI.getStats方法不存在');
            return;
        }

        const result = await window.AuthAPI.getStats(userId);
        console.log('📥 用户统计:', result);

        if (result && result.code === 200) {
            const stats = result.data;
            document.getElementById('profile-health-count').textContent = stats.health_count || 0;
            document.getElementById('profile-predict-count').textContent = stats.predict_count || 0;
            document.getElementById('profile-checkin-count').textContent = stats.checkin_count || 0;
        }
    } catch (error) {
        console.error('❌ 加载用户统计失败:', error);
    }
}

// ============= 4. 健康记录函数 =============
async function loadHealthHistory(userId) {
    try {
        if (!window.HealthAPI || !window.HealthAPI.list) {
            console.warn('⚠️ HealthAPI.list方法不存在');
            return;
        }

        const result = await window.HealthAPI.list(userId);
        console.log('📥 健康记录历史:', result);

        const tbody = document.getElementById('health-history-list');
        if (!tbody) return;

        if (!result || !result.data || result.data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;">暂无健康记录</td></tr>';
            return;
        }

        let html = '';
        result.data.slice(0, 10).forEach(item => {
            html += `
                <tr>
                    <td>${item.id || item.data_id || '-'}</td>
                    <td>${item.BMI || '-'}</td>
                    <td>${item.HighBP === 1 ? '是' : '否'}</td>
                    <td>${item.HighChol === 1 ? '是' : '否'}</td>
                    <td>${item.Smoker === 1 ? '是' : '否'}</td>
                    <td>${item.PhysActivity === 1 ? '有' : '无'}</td>
                    <td>${item.record_time || item.input_time || '-'}</td>
                </tr>
            `;
        });

        tbody.innerHTML = html;
    } catch (error) {
        console.error('❌ 加载健康记录失败:', error);
    }
}

// ============= 5. 预测历史函数 =============

// 查看预测历史
window.viewPredictHistory = function() {
    console.log('👆 点击查看预测历史');

    const healthHistory = document.getElementById('health-history');
    const predictHistory = document.getElementById('predict-history');
    const checkinHistory = document.getElementById('checkin-history');
    const trackingHistory = document.getElementById('tracking-history');

    if (!predictHistory) {
        console.error('❌ 找不到 predict-history 元素');
        return;
    }

    // 隐藏其他历史记录
    if (healthHistory) healthHistory.style.display = 'none';
    if (checkinHistory) checkinHistory.style.display = 'none';
    if (trackingHistory) trackingHistory.style.display = 'none';

    // 切换显示/隐藏预测历史
    if (predictHistory.style.display === 'none' || predictHistory.style.display === '') {
        predictHistory.style.display = 'block';
        // 加载预测数据
        const userId = localStorage.getItem('current_user_id');
        if (userId) {
            loadPredictHistory(userId);
        } else {
            alert('请先登录');
        }
    } else {
        predictHistory.style.display = 'none';
    }
};

// 加载预测历史
async function loadPredictHistory(userId) {
    try {
        console.log('📤 加载预测历史, userId:', userId);

        const tbody = document.getElementById('predict-history-list');
        if (!tbody) return;

        // 先获取用户的健康数据ID列表
        const healthResult = await window.HealthAPI.list(userId);
        console.log('📥 健康数据列表:', healthResult);

        if (!healthResult || !healthResult.data || healthResult.data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">暂无健康数据，请先提交健康数据</td></tr>';
            return;
        }

        // 遍历每个健康数据，获取预测结果
        let allPredictions = [];
        for (const health of healthResult.data) {
            const healthId = health.id || health.data_id;
            if (healthId) {
                const predictResult = await window.PredictAPI.result(healthId);
                console.log(`📥 健康ID ${healthId} 的预测结果:`, predictResult);

                if (predictResult && predictResult.code === 200 && predictResult.data) {
                    allPredictions.push(predictResult.data);
                }
            }
        }

        displayPredictHistory(allPredictions);

    } catch (error) {
        console.error('❌ 加载预测历史失败:', error);
        const tbody = document.getElementById('predict-history-list');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">加载失败</td></tr>';
        }
    }
}

// 显示预测历史
function displayPredictHistory(predictions) {
    const tbody = document.getElementById('predict-history-list');
    if (!tbody) return;

    if (!predictions || predictions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">暂无预测记录</td></tr>';
        return;
    }

    let html = '';
    predictions.slice(0, 20).forEach(pred => {
        html += `
            <tr>
                <td>${pred.result_id || pred.predict_id || '-'}</td>
                <td>${pred.risk_level || '-'}</td>
                <td>${pred.risk_score || '-'}</td>
                <td>${pred.predict_time || '-'}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="viewPredictDetail(${pred.result_id})">查看详情</button>
                </td>
            </tr>
        `;
    });

    tbody.innerHTML = html;
}

// 查看预测详情
window.viewPredictDetail = function(predictId) {
    alert(`查看预测详情功能开发中，预测ID：${predictId}`);
    // TODO: 跳转到预测详情页面
}

// ============= 6. 打卡历史函数 =============

// 查看打卡历史
window.viewCheckinHistory = function() {
    console.log('👆 点击查看打卡历史');

    const healthHistory = document.getElementById('health-history');
    const predictHistory = document.getElementById('predict-history');
    const checkinHistory = document.getElementById('checkin-history');
    const trackingHistory = document.getElementById('tracking-history');

    if (!checkinHistory) {
        console.error('❌ 找不到打卡历史元素');
        return;
    }

    // 隐藏其他历史记录
    if (healthHistory) healthHistory.style.display = 'none';
    if (predictHistory) predictHistory.style.display = 'none';
    if (trackingHistory) trackingHistory.style.display = 'none';

    // 切换显示/隐藏打卡历史
    if (checkinHistory.style.display === 'none' || checkinHistory.style.display === '') {
        checkinHistory.style.display = 'block';
        // 加载打卡数据
        const userId = localStorage.getItem('current_user_id');
        if (userId) {
            loadSimpleCheckinHistory(userId);
        } else {
            alert('请先登录');
        }
    } else {
        checkinHistory.style.display = 'none';
    }
};

// 加载简单的打卡历史（只有时间和内容）
async function loadSimpleCheckinHistory(userId) {
    try {
        console.log('📤 加载打卡历史, userId:', userId);

        if (!window.TrackingAPI || !window.TrackingAPI.list) {
            console.warn('⚠️ TrackingAPI.list方法不存在');
            const tbody = document.getElementById('checkin-history-list');
            if (tbody) {
                tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;">API不可用</td></tr>';
            }
            return;
        }

        const result = await window.TrackingAPI.list({ user_id: userId });
        console.log('📥 打卡历史:', result);

        const tbody = document.getElementById('checkin-history-list');
        if (!tbody) return;

        if (!result || !result.data || result.data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;">暂无打卡记录</td></tr>';
            return;
        }

        // 只显示打卡记录（is_checkin为true的）
        const checkinRecords = result.data.filter(record => record.is_checkin === true);

        if (checkinRecords.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;">暂无打卡记录</td></tr>';
            return;
        }

        let html = '';
        checkinRecords.slice(0, 20).forEach(record => {
            html += `
                <tr>
                    <td>${record.track_time || '-'}</td>
                    <td>${record.remark || record.track_value || '-'}</td>
                    <td>${record.track_id || '-'}</td>
                </tr>
            `;
        });

        tbody.innerHTML = html;
    } catch (error) {
        console.error('❌ 加载打卡历史失败:', error);
        const tbody = document.getElementById('checkin-history-list');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;">加载失败</td></tr>';
        }
    }
}

// ============= 7. 健康追踪记录功能 =============

// 查看健康追踪记录
window.viewTrackingHistory = function() {
    console.log('👆 点击查看健康追踪记录');

    const healthHistory = document.getElementById('health-history');
    const predictHistory = document.getElementById('predict-history');
    const checkinHistory = document.getElementById('checkin-history');
    const trackingHistory = document.getElementById('tracking-history');

    if (!trackingHistory) {
        console.error('❌ 找不到 tracking-history 元素');
        return;
    }

    // 隐藏其他历史记录
    if (healthHistory) healthHistory.style.display = 'none';
    if (predictHistory) predictHistory.style.display = 'none';
    if (checkinHistory) checkinHistory.style.display = 'none';

    // 切换显示/隐藏追踪记录
    if (trackingHistory.style.display === 'none' || trackingHistory.style.display === '') {
        trackingHistory.style.display = 'block';
        // 加载追踪数据
        const userId = localStorage.getItem('current_user_id');
        if (userId) {
            loadTrackingHistory(userId);
        } else {
            alert('请先登录');
        }
    } else {
        trackingHistory.style.display = 'none';
    }
};

// 加载健康追踪记录
async function loadTrackingHistory(userId) {
    try {
        console.log('📤 加载健康追踪记录, userId:', userId);

        if (!window.TrackingAPI || !window.TrackingAPI.list) {
            console.warn('⚠️ TrackingAPI.list方法不存在');
            const tbody = document.getElementById('tracking-history-list');
            if (tbody) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">API不可用</td></tr>';
            }
            return;
        }

        const result = await window.TrackingAPI.list({ user_id: userId });
        console.log('📥 健康追踪记录:', result);

        // 显示统计信息
        displayTrackingStats(result.data);

        // 显示记录列表
        displayTrackingRecords(result.data);

    } catch (error) {
        console.error('❌ 加载健康追踪记录失败:', error);
        const tbody = document.getElementById('tracking-history-list');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">加载失败</td></tr>';
        }
    }
}

// 显示追踪记录统计
function displayTrackingStats(data) {
    const statsDiv = document.getElementById('tracking-stats');
    if (!statsDiv) return;

    const records = data.records || data || [];
    const totalRecords = records.length;

    // 按类型统计
    const typeStats = {};
    const typeNames = {
        1: '血糖', 2: '血压', 3: '运动', 4: '饮食',
        5: '体重', 6: '睡眠', 7: '用药', 8: '其他'
    };

    records.forEach(record => {
        const type = record.track_type || 8;
        const typeName = typeNames[type] || '其他';
        typeStats[typeName] = (typeStats[typeName] || 0) + 1;
    });

    // 生成统计HTML
    let statsHtml = '<div class="tracking-stats-grid">';
    statsHtml += `
        <div class="stat-card">
            <div class="stat-value">${totalRecords}</div>
            <div class="stat-label">总记录数</div>
        </div>
    `;

    // 显示各类型统计（最多显示4个）
    let count = 0;
    for (let [type, num] of Object.entries(typeStats)) {
        if (count >= 4) break;
        statsHtml += `
            <div class="stat-card mini">
                <div class="stat-value">${num}</div>
                <div class="stat-label">${type}</div>
            </div>
        `;
        count++;
    }

    statsHtml += '</div>';
    statsDiv.innerHTML = statsHtml;
}

// 显示追踪记录列表
function displayTrackingRecords(data) {
    const tbody = document.getElementById('tracking-history-list');
    if (!tbody) return;

    const records = data.records || data || [];

    if (!records || records.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">暂无追踪记录</td></tr>';
        return;
    }

    const typeNames = {
        1: '血糖', 2: '血压', 3: '运动', 4: '饮食',
        5: '体重', 6: '睡眠', 7: '用药', 8: '其他'
    };

    let html = '';
    records.slice(0, 20).forEach(record => {
        const typeName = typeNames[record.track_type] || '其他';
        const value = record.track_value || '-';
        const time = record.track_time || '-';
        let remark = record.remark || '-';

        // 提取下次追踪时间（如果备注中有）
        const nextTimeMatch = remark.match(/\[下次追踪: (.*?)\]/);
        if (nextTimeMatch) {
            remark = remark.replace(/\[下次追踪: .*?\]/, '').trim();
            if (!remark) remark = '-';
        }

        // 添加颜色类
        const typeClass = `badge-${record.track_type || 8}`;

        html += `
            <tr>
                <td>${record.track_id || '-'}</td>
                <td><span class="badge ${typeClass}">${typeName}</span></td>
                <td>${value}</td>
                <td>${time}</td>
                <td>${remark}</td>
            </tr>
        `;
    });

    tbody.innerHTML = html;
}

// ============= 8. 编辑资料函数 =============
async function handleEditProfile(e) {
    e.preventDefault();

    const userId = localStorage.getItem('current_user_id');
    if (!userId) {
        alert('请先登录');
        return;
    }

    if (!window.AuthAPI.updateProfile) {
        alert('系统错误：更新资料功能不可用');
        console.error('❌ AuthAPI.updateProfile方法不存在');
        return;
    }

    const data = {
        user_id: parseInt(userId),
        real_name: document.getElementById('edit-realname').value,
        phone: document.getElementById('edit-phone').value,
        email: document.getElementById('edit-email').value
    };

    const submitBtn = e.target.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = '保存中...';

    try {
        console.log('📤 更新资料:', data);
        const result = await window.AuthAPI.updateProfile(data);
        console.log('📥 更新结果:', result);

        if (result && result.code === 200) {
            alert('资料更新成功！');
            closeEditModal();
            loadUserProfile(userId);
        } else {
            alert(result?.msg || '更新失败');
        }
    } catch (error) {
        console.error('❌ 更新资料失败:', error);
        alert('更新失败：' + error.message);
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
    }
}

// ============= 9. 全局函数 =============
window.showEditProfile = function() {
    const modal = document.getElementById('edit-profile-modal');
    if (modal) {
        modal.style.display = 'block';
    }
};

window.closeEditModal = function() {
    const modal = document.getElementById('edit-profile-modal');
    if (modal) {
        modal.style.display = 'none';
    }
};

// 重写 viewHealthRecords 函数
window.viewHealthRecords = function() {
    const healthHistory = document.getElementById('health-history');
    const predictHistory = document.getElementById('predict-history');
    const checkinHistory = document.getElementById('checkin-history');
    const trackingHistory = document.getElementById('tracking-history');

    if (healthHistory) {
        if (healthHistory.style.display === 'none' || healthHistory.style.display === '') {
            healthHistory.style.display = 'block';
            if (predictHistory) predictHistory.style.display = 'none';
            if (checkinHistory) checkinHistory.style.display = 'none';
            if (trackingHistory) trackingHistory.style.display = 'none';
        } else {
            healthHistory.style.display = 'none';
        }
    }
};

// 点击模态框外部关闭
window.onclick = function(event) {
    const modal = document.getElementById('edit-profile-modal');
    if (event.target === modal) {
        modal.style.display = 'none';
    }
};

console.log('✅ profile.js 初始化完成，全局函数已挂载');