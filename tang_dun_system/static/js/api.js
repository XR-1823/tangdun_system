// static/js/api.js
// 动态获取当前域名
const getBaseUrl = () => {
    // 获取当前页面的协议和主机名
    const protocol = window.location.protocol;
    const hostname = window.location.hostname;
    const port = window.location.port ? `:${window.location.port}` : '';
    return `${protocol}//${hostname}${port}/api`;
};

const API_BASE_URL = getBaseUrl();
console.log('✅ API基础URL:', API_BASE_URL);
// 通用请求函数
async function request(url, method = 'GET', data = {}) {
    try {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            },
            mode: 'cors',
            credentials: 'include'
        };

        let fullUrl = `${API_BASE_URL}${url}`;

        if (method === 'GET') {
            const params = new URLSearchParams();
            for (let key in data) {
                if (data[key] !== undefined && data[key] !== null) {
                    params.append(key, data[key]);
                }
            }
            const queryString = params.toString();
            if (queryString) {
                fullUrl += `?${queryString}`;
            }
        } else {
            options.body = JSON.stringify(data);
        }

        console.log(`📤 ${method} ${fullUrl}`, method === 'GET' ? data : { body: data });

        const response = await fetch(fullUrl, options);
        const result = await response.json();
        console.log(`📥 响应:`, result);

        if (result.code === 401) {
            alert('登录已过期，请重新登录');
            localStorage.clear();
            window.location.reload();
            return null;
        }

        if (result.code === 403) {
            alert('无权操作，只能操作自己的数据');
            return null;
        }

        return result;
    } catch (error) {
        console.error('❌ API请求错误:', error);
        return {
            code: 500,
            msg: `网络请求失败: ${error.message}`
        };
    }
}

// ============= 定义API对象 =============
const AuthAPI = {
    register: (data) => request('/auth/register', 'POST', data),
    login: (data) => request('/auth/login', 'POST', data),
    logout: () => request('/auth/logout', 'POST', {}),
    sendCaptcha: (data) => request('/auth/send-captcha', 'POST', data),
    getProfile: (userId) => request(`/auth/profile/${userId}`, 'GET'),
    updateProfile: (data) => request('/auth/profile/update', 'POST', data),
    getStats: (userId) => request(`/auth/profile/stats/${userId}`, 'GET')
};

const HealthAPI = {
    submit: (data) => request('/health/submit', 'POST', data),
    list: (userId) => request('/health/list', 'GET', { user_id: userId })
};

const PredictAPI = {
    risk: (data) => request('/predict/risk', 'POST', data),
    result: (healthId) => request('/predict/result', 'GET', { health_id: healthId })
};

const AIDialogAPI = {
    dialog: (data) => request('/ai/dialog', 'POST', data),
    logs: (userId) => request('/ai/logs', 'GET', { user_id: userId }),
    getResult: (taskId, userId) => request(`/ai/result/${taskId}`, 'GET', { user_id: userId })
};

const TrackingAPI = {
    add: (data) => request('/tracking/add', 'POST', data),
    checkin: (data) => request('/tracking/checkin', 'POST', data),
    list: (params) => request('/tracking/list', 'GET', params),
    checkToday: (userId) => request(`/tracking/check-today/${userId}`, 'GET')  // 新增
};

// ============= 挂载到window对象 =============
window.AuthAPI = AuthAPI;
window.HealthAPI = HealthAPI;
window.PredictAPI = PredictAPI;
window.AIDialogAPI = AIDialogAPI;
window.TrackingAPI = TrackingAPI;

console.log('✅ API对象挂载完成');
console.log('✅ AuthAPI:', typeof window.AuthAPI);
console.log('✅ HealthAPI:', typeof window.HealthAPI);
console.log('✅ PredictAPI:', typeof window.PredictAPI);
