// static/js/auth.js
console.log('🚀 auth.js 开始加载...');

document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ DOM加载完成，开始初始化认证模块');

    // 检查AuthAPI是否可用
    console.log('🔍 检查AuthAPI:', window.AuthAPI);

    if (!window.AuthAPI) {
        console.error('❌ AuthAPI未定义！请检查api.js是否加载成功');
        return;
    }

    // 获取元素
    const loginModal = document.getElementById('login-modal');
    const registerModal = document.getElementById('register-modal');
    const loginBtn = document.getElementById('login-btn');
    const registerBtn = document.getElementById('register-btn');
    const logoutBtn = document.getElementById('logout-btn');
    const closeBtns = document.querySelectorAll('.close');
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const sendCaptchaBtn = document.getElementById('send-captcha-btn');
    const profileLink = document.getElementById('profile-link');

    console.log('📌 登录按钮:', loginBtn);
    console.log('📌 注册按钮:', registerBtn);
    console.log('📌 退出按钮:', logoutBtn);

    // ============= 发送验证码 =============
    if (sendCaptchaBtn) {
        sendCaptchaBtn.addEventListener('click', async function() {
            const email = document.getElementById('reg-email')?.value;
            if (!email) {
                alert('请先输入邮箱');
                return;
            }

            // 简单的邮箱格式验证
            if (!email.includes('@') || !email.includes('.')) {
                alert('请输入正确的邮箱格式');
                return;
            }

            // 倒计时60秒
            let countdown = 60;
            sendCaptchaBtn.disabled = true;
            sendCaptchaBtn.textContent = `${countdown}秒后重发`;

            const timer = setInterval(() => {
                countdown--;
                sendCaptchaBtn.textContent = `${countdown}秒后重发`;
                if (countdown <= 0) {
                    clearInterval(timer);
                    sendCaptchaBtn.disabled = false;
                    sendCaptchaBtn.textContent = '发送验证码';
                }
            }, 1000);

            try {
                console.log('📤 发送验证码请求:', { email });
                const result = await window.AuthAPI.sendCaptcha({ email });
                console.log('📥 验证码响应:', result);

                if (result && result.code === 200) {
                    alert(`✅ 验证码已发送至 ${email}`);
                } else {
                    alert(result?.msg || '发送失败');
                    // 如果发送失败，恢复按钮
                    clearInterval(timer);
                    sendCaptchaBtn.disabled = false;
                    sendCaptchaBtn.textContent = '发送验证码';
                }
            } catch (error) {
                console.error('❌ 发送验证码失败:', error);
                alert('发送失败：' + error.message);
                clearInterval(timer);
                sendCaptchaBtn.disabled = false;
                sendCaptchaBtn.textContent = '发送验证码';
            }
        });
    }

    // ============= 退出按钮点击事件 =============
    if (logoutBtn) {
        logoutBtn.addEventListener('click', function(e) {
            e.preventDefault();
            handleLogout();
        });
    }

    // 打开登录模态框
    if (loginBtn) {
        loginBtn.addEventListener('click', function(e) {
            e.preventDefault();
            console.log('👆 点击登录按钮');
            if (loginModal) {
                loginModal.style.display = 'block';
            }
        });
    }

    // 打开注册模态框
    if (registerBtn) {
        registerBtn.addEventListener('click', function(e) {
            e.preventDefault();
            console.log('👆 点击注册按钮');
            if (registerModal) {
                registerModal.style.display = 'block';
            }
        });
    }

    // 关闭模态框
    closeBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            if (loginModal) loginModal.style.display = 'none';
            if (registerModal) registerModal.style.display = 'none';
        });
    });

    // 点击外部关闭
    window.addEventListener('click', function(e) {
        if (e.target === loginModal) loginModal.style.display = 'none';
        if (e.target === registerModal) registerModal.style.display = 'none';
    });

    // ============= 登录表单提交 =============
    if (loginForm) {
        loginForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const email = document.getElementById('login-email')?.value;
            const password = document.getElementById('login-password')?.value;

            if (!email || !password) {
                alert('邮箱和密码不能为空');
                return;
            }

            // 简单的邮箱格式验证
            if (!email.includes('@') || !email.includes('.')) {
                alert('请输入正确的邮箱格式');
                return;
            }

            try {
                console.log('📤 发送登录请求:', { email, password });
                const result = await window.AuthAPI.login({ email, password });
                console.log('📥 登录响应:', result);

                if (result && result.code === 200) {
                    alert(`登录成功！欢迎 ${result.data.username || result.data.email}`);
                    loginModal.style.display = 'none';
                    loginForm.reset();

                    // 保存用户信息到本地存储
                    localStorage.setItem('current_user_id', result.data.user_id);
                    localStorage.setItem('current_email', result.data.email);
                    localStorage.setItem('current_username', result.data.username || result.data.email);

                    // 更新UI为已登录状态
                    showLoggedInUI(result.data.username || result.data.email);

                    // 自动填充所有需要用户ID的表单
                    autoFillUserId();

                    // 刷新页面以加载个人中心数据
                    window.location.reload();
                } else {
                    alert(result?.msg || '登录失败');
                }
            } catch (error) {
                console.error('❌ 登录失败:', error);
                alert('登录失败：' + error.message);
            }
        });
    }

    // ============= 注册表单提交 =============
    if (registerForm) {
        registerForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const email = document.getElementById('reg-email')?.value;
            const password = document.getElementById('reg-password')?.value;
            const username = document.getElementById('reg-username')?.value;
            const phone = document.getElementById('reg-phone')?.value;
            const captcha = document.getElementById('reg-captcha')?.value;

            if (!email || !password) {
                alert('邮箱和密码不能为空');
                return;
            }

            // 邮箱格式验证
            if (!email.includes('@') || !email.includes('.')) {
                alert('请输入正确的邮箱格式');
                return;
            }

            if (password.length < 6) {
                alert('密码至少6个字符');
                return;
            }

            try {
                console.log('📤 发送注册请求:', { email, password, username, phone, captcha });
                const result = await window.AuthAPI.register({
                    email,
                    password,
                    username,
                    phone,
                    captcha
                });
                console.log('📥 注册响应:', result);

                if (result && result.code === 200) {
                    alert(`注册成功！您的用户ID是：${result.data.user_id}`);
                    registerModal.style.display = 'none';
                    registerForm.reset();

                    // 保存用户信息到本地存储（可选，可以直接跳转登录）
                    localStorage.setItem('current_user_id', result.data.user_id);
                    localStorage.setItem('current_email', result.data.email);
                    localStorage.setItem('current_username', result.data.username || result.data.email);

                    // 自动打开登录框并填充邮箱
                    loginModal.style.display = 'block';
                    document.getElementById('login-email').value = email;
                } else {
                    alert(result?.msg || '注册失败');
                }
            } catch (error) {
                console.error('❌ 注册失败:', error);
                alert('注册失败：' + error.message);
            }
        });
    }

    // ============= 处理退出登录 =============
    async function handleLogout() {
        try {
            console.log('👆 点击退出按钮');

            // 调用后端退出接口
            if (window.AuthAPI && window.AuthAPI.logout) {
                await window.AuthAPI.logout();
            }

            // 清除本地存储
            localStorage.removeItem('current_user_id');
            localStorage.removeItem('current_email');
            localStorage.removeItem('current_username');
            localStorage.removeItem('current_real_name');

            // 更新UI为未登录状态
            showLoggedOutUI();

            // 跳转到首页
            switchToHome();

            alert('退出成功！');
        } catch (error) {
            console.error('❌ 退出失败:', error);
            // 即使接口调用失败，也清除本地存储
            localStorage.clear();
            showLoggedOutUI();
            alert('退出成功！');
        }
    }

    // ============= UI状态管理函数 =============
    function showLoggedInUI(username) {
        if (loginBtn) {
            loginBtn.style.display = 'none';
        }
        if (registerBtn) {
            registerBtn.style.display = 'none';
        }
        if (logoutBtn) {
            logoutBtn.style.display = 'inline-block';
        }
        if (profileLink) {
            profileLink.style.display = 'inline-block';
        }
        // 可选：在某个地方显示用户名
        console.log('✅ 已切换到登录状态UI，用户:', username);
    }

    function showLoggedOutUI() {
        if (loginBtn) {
            loginBtn.style.display = 'inline-block';
            loginBtn.textContent = '登录';
        }
        if (registerBtn) {
            registerBtn.style.display = 'inline-block';
        }
        if (logoutBtn) {
            logoutBtn.style.display = 'none';
        }
        if (profileLink) {
            profileLink.style.display = 'none';
        }
        console.log('✅ 已切换到未登录状态UI');
    }

    function switchToHome() {
        document.querySelectorAll('.nav-menu a').forEach(l => l.classList.remove('active'));
        document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));

        const homeLink = document.querySelector('.nav-menu a[href="#home"]');
        if (homeLink) homeLink.classList.add('active');

        const homeSection = document.getElementById('home');
        if (homeSection) homeSection.classList.add('active');
    }

    // 自动填充用户ID到各个表单
    function autoFillUserId() {
        const userId = localStorage.getItem('current_user_id');
        if (userId) {
            // 健康数据表单
            const healthUserId = document.getElementById('health-user-id');
            if (healthUserId) healthUserId.value = userId;

            // 预测表单
            const predictUserId = document.getElementById('predict-user-id');
            if (predictUserId) predictUserId.value = userId;

            // AI问诊表单
            const chatUserId = document.getElementById('chat-user-id');
            if (chatUserId) chatUserId.value = userId;

            // 健康打卡表单
            const checkinUserId = document.getElementById('checkin-user-id');
            if (checkinUserId) checkinUserId.value = userId;

            console.log('✅ 已自动填充用户ID:', userId);
        }
    }

    // 检查登录状态
    function checkLoginStatus() {
        const userId = localStorage.getItem('current_user_id');
        const email = localStorage.getItem('current_email');

        if (userId && email) {
            // 已登录状态
            showLoggedInUI(email);
            // 自动填充表单
            autoFillUserId();
        } else {
            // 未登录状态
            showLoggedOutUI();
        }
    }

    // 页面加载时检查登录状态
    checkLoginStatus();

    console.log('✅ auth.js 初始化完成');
});