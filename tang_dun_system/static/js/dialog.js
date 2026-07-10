// static/js/dialog.js
console.log('🚀 dialog.js 开始加载...');

// ============= 全局变量 =============
// 存储当前会话的对话历史
let conversationHistory = [];

// ============= 页面加载初始化 =============
document.addEventListener('DOMContentLoaded', function() {
    console.log('dialog.js DOM加载完成');

    // 检查用户是否登录，如果登录则自动填充用户ID
    const userId = localStorage.getItem('current_user_id');
    if (userId) {
        autoFillUserIds(userId);
        // 加载该用户的对话历史
        loadConversationHistory(userId);
    }

    // 初始化所有表单事件
    initChatForm();
    initCheckinForm();
    initTrackingForm();

    // 检查今日打卡状态
    setTimeout(checkTodayCheckinStatus, 500);
});

// ============= 加载用户的历史对话 =============
async function loadConversationHistory(userId) {
    try {
        const result = await window.AIDialogAPI.logs(userId);
        if (result && result.code === 200 && result.data) {
            // 将历史对话存入 conversationHistory（只存最近10条）
            conversationHistory = result.data.slice(0, 10).map(log => ({
                role: log.question ? 'user' : 'assistant',
                content: log.question || log.ai_answer
            }));
            console.log('✅ 已加载历史对话:', conversationHistory.length, '条');
        }
    } catch (error) {
        console.error('❌ 加载历史对话失败:', error);
    }
}

// ============= 自动填充所有用户ID =============
function autoFillUserIds(userId) {
    // AI问诊表单
    const chatUserId = document.getElementById('chat-user-id');
    if (chatUserId) chatUserId.value = userId;

    // 健康打卡表单
    const checkinUserId = document.getElementById('checkin-user-id');
    if (checkinUserId) checkinUserId.value = userId;

    // 追踪记录表单
    const trackingHealthId = document.getElementById('tracking-health-id');
    // 不自动填充 health_id，因为需要用户选择

    console.log('✅ 已自动填充用户ID:', userId);
}

// ============= AI问诊表单处理（异步版）=============
function initChatForm() {
    const chatForm = document.getElementById('chat-form');
    if (!chatForm) {
        console.warn('⚠️ 找不到chat-form元素');
        return;
    }

    chatForm.addEventListener('submit', async function(e) {
        e.preventDefault();

        const userId = document.getElementById('chat-user-id')?.value;
        const question = document.getElementById('chat-question')?.value;
        const healthId = document.getElementById('chat-health-id')?.value;

        if (!userId) {
            alert('请先登录');
            const loginModal = document.getElementById('login-modal');
            if (loginModal) loginModal.style.display = 'block';
            return;
        }

        if (!question) {
            alert('请输入问题');
            return;
        }

        // 添加用户消息到聊天记录
        const chatHistory = document.getElementById('chat-history');
        if (chatHistory) {
            const userMessage = document.createElement('div');
            userMessage.className = 'chat-message user-message';
            userMessage.textContent = question;
            chatHistory.appendChild(userMessage);

            // 清空输入框
            const chatQuestionInput = document.getElementById('chat-question');
            if (chatQuestionInput) chatQuestionInput.value = '';

            // 滚动到底部
            chatHistory.scrollTop = chatHistory.scrollHeight;
        }

        // 显示加载状态
        const submitBtn = chatForm.querySelector('button[type="submit"]');
        let originalText = '发送';
        if (submitBtn) {
            originalText = submitBtn.textContent;
            submitBtn.disabled = true;
            submitBtn.textContent = '发送中...';
        }

        try {
            // 调用异步AI问诊（带上历史对话）
            await getAIAnswerAsync(userId, question, healthId, chatHistory);
        } catch (error) {
            console.error('❌ AI问诊失败:', error);

            // 添加错误消息
            if (chatHistory) {
                const errorMessage = document.createElement('div');
                errorMessage.className = 'chat-message ai-message';
                errorMessage.textContent = '❌ 网络错误，请重试';
                chatHistory.appendChild(errorMessage);
                chatHistory.scrollTop = chatHistory.scrollHeight;
            }
        } finally {
            // 恢复按钮状态
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.textContent = originalText;
            }
        }
    });
}

// ============= 健康打卡表单处理 =============
function initCheckinForm() {
    const checkinForm = document.getElementById('checkin-form');
    if (!checkinForm) {
        console.warn('⚠️ 找不到checkin-form元素');
        return;
    }

    checkinForm.addEventListener('submit', async function(e) {
        e.preventDefault();

        const userId = document.getElementById('checkin-user-id')?.value;
        const content = document.getElementById('checkin-content')?.value;

        if (!userId) {
            alert('请先登录');
            const loginModal = document.getElementById('login-modal');
            if (loginModal) loginModal.style.display = 'block';
            return;
        }

        // 检查API是否存在
        if (!window.TrackingAPI || !window.TrackingAPI.checkin) {
            alert('系统错误：打卡功能不可用');
            console.error('❌ TrackingAPI.checkin 不存在');
            return;
        }

        const data = {
            user_id: parseInt(userId, 10),
            checkin_content: content || "今日已完成健康打卡"
        };

        // 显示加载状态
        const submitBtn = checkinForm.querySelector('button[type="submit"]');
        let originalText = '立即打卡';
        if (submitBtn) {
            originalText = submitBtn.textContent;
            submitBtn.disabled = true;
            submitBtn.textContent = '打卡中...';
        }

        try {
            console.log('📤 发送打卡请求:', data);
            const result = await window.TrackingAPI.checkin(data);
            console.log('📥 打卡响应:', result);

            // 处理不同的返回码
            if (!result) {
                alert('请求失败，请重试');
            } else if (result.code === 200) {
                // 打卡成功
                alert(`✅ 打卡成功！打卡ID：${result.data.checkin_id}`);
                checkinForm.reset();
                const checkinUserIdInput = document.getElementById('checkin-user-id');
                if (checkinUserIdInput) checkinUserIdInput.value = userId;

                // 更新打卡状态
                await checkTodayCheckinStatus();
            } else if (result.code === 400) {
                // 重复打卡
                alert(`❌ ${result.msg}`);

                // 如果返回了已有的打卡信息，可以显示
                if (result.data && result.data.existing_checkin) {
                    console.log('已打卡时间:', result.data.existing_checkin.time);
                    console.log('打卡内容:', result.data.existing_checkin.content);
                }

                // 更新打卡状态
                await checkTodayCheckinStatus();
            } else if (result.code === 403) {
                alert('❌ 无权操作');
            } else if (result.code === 401) {
                alert('登录已过期，请重新登录');
                localStorage.clear();
                window.location.reload();
            } else {
                alert(result?.msg || '打卡失败，请重试');
            }
        } catch (error) {
            console.error('❌ 打卡失败:', error);
            alert('打卡失败：' + (error.message || '未知错误'));
        } finally {
            // 恢复按钮状态
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.textContent = originalText;
            }
        }
    });
}

// ============= 健康追踪表单处理 =============
function initTrackingForm() {
    const trackingForm = document.getElementById('tracking-form');
    if (!trackingForm) {
        console.warn('⚠️ 找不到tracking-form元素');
        return;
    }

    trackingForm.addEventListener('submit', async function(e) {
        e.preventDefault();

        const healthId = document.getElementById('tracking-health-id')?.value;
        const trackType = document.getElementById('tracking-type')?.value;
        const trackValue = document.getElementById('tracking-value')?.value;
        const content = document.getElementById('tracking-content')?.value;
        const remark = document.getElementById('tracking-remark')?.value;
        const nextTime = document.getElementById('next-tracking-time')?.value;
        const userId = localStorage.getItem('current_user_id');

        // 验证用户登录
        if (!userId) {
            alert('请先登录');
            const loginModal = document.getElementById('login-modal');
            if (loginModal) loginModal.style.display = 'block';
            return;
        }

        // 验证必填字段
        if (!trackType) {
            alert('请选择记录类型');
            return;
        }

        if (!content) {
            alert('请输入详细描述');
            return;
        }

        // 构建显示值（结合数值和描述）
        let displayValue = trackValue || content;
        if (trackValue && content) {
            displayValue = `${trackValue} - ${content}`;
        }

        const data = {
            user_id: parseInt(userId, 10),
            health_id: healthId ? parseInt(healthId, 10) : null,
            track_type: parseInt(trackType, 10),
            tracking_content: displayValue,
            track_value: trackValue,
            remark: remark || content
        };

        // 如果填写了下次追踪时间，添加到数据中
        if (nextTime) {
            data.next_tracking_time = nextTime;
        }

        console.log('📤 发送追踪记录:', data);

        // 显示加载状态
        const submitBtn = trackingForm.querySelector('button[type="submit"]');
        let originalText = '添加记录';
        if (submitBtn) {
            originalText = submitBtn.textContent;
            submitBtn.disabled = true;
            submitBtn.textContent = '添加中...';
        }

        try {
            const result = await window.TrackingAPI.add(data);
            console.log('📥 追踪记录响应:', result);

            if (result && result.code === 200) {
                let successMsg = `✅ 添加成功！记录ID：${result.data.tracking_id}`;
                if (result.data.next_tracking_time) {
                    successMsg += `\n下次追踪时间：${result.data.next_tracking_time}`;
                }
                alert(successMsg);

                trackingForm.reset();

                // 如果当前在个人中心且显示了追踪记录，刷新列表
                const trackingHistory = document.getElementById('tracking-history');
                if (trackingHistory && trackingHistory.style.display === 'block') {
                    if (typeof loadTrackingHistory === 'function') {
                        loadTrackingHistory(userId);
                    }
                }
            } else if (result && result.code === 400) {
                alert(`❌ ${result.msg}`);
            } else if (result && result.code === 403) {
                alert('❌ 无权操作');
            } else {
                alert(result?.msg || '添加失败');
            }
        } catch (error) {
            console.error('❌ 添加追踪记录失败:', error);
            alert('添加失败：' + (error.message || '未知错误'));
        } finally {
            // 恢复按钮状态
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.textContent = originalText;
            }
        }
    });
}

// ============= 打卡状态检查功能 =============
async function checkTodayCheckinStatus() {
    const userId = localStorage.getItem('current_user_id');
    if (!userId) {
        console.log('用户未登录，不检查打卡状态');
        return;
    }

    try {
        console.log('📤 检查今日打卡状态, userId:', userId);

        if (!window.TrackingAPI || !window.TrackingAPI.checkToday) {
            console.error('❌ TrackingAPI.checkToday 方法不存在');
            return;
        }

        const result = await window.TrackingAPI.checkToday(userId);
        console.log('📥 打卡状态响应:', result);

        if (result && result.code === 200) {
            const statusDiv = document.getElementById('today-checkin-status');
            if (!statusDiv) {
                console.warn('⚠️ 找不到 today-checkin-status 元素');
                return;
            }

            const checkinBtn = document.querySelector('#checkin-form button[type="submit"]');

            if (result.data.has_checkin) {
                statusDiv.innerHTML = `✅ 今日已打卡 (${result.data.checkin_time}) - ${result.data.content || ''}`;
                statusDiv.style.display = 'block';
                statusDiv.className = 'alert alert-success';

                if (checkinBtn) {
                    checkinBtn.disabled = true;
                    checkinBtn.textContent = '今日已打卡';
                    checkinBtn.style.backgroundColor = '#6c757d';
                    checkinBtn.style.cursor = 'not-allowed';
                }
                console.log('✅ 今日已打卡，按钮已禁用');
            } else {
                statusDiv.innerHTML = '📝 今日还未打卡，快来打卡吧！';
                statusDiv.style.display = 'block';
                statusDiv.className = 'alert alert-info';

                if (checkinBtn) {
                    checkinBtn.disabled = false;
                    checkinBtn.textContent = '立即打卡';
                    checkinBtn.style.backgroundColor = '';
                    checkinBtn.style.cursor = 'pointer';
                }
                console.log('📝 今日未打卡，按钮已启用');
            }
        }
    } catch (error) {
        console.error('❌ 检查打卡状态失败:', error);
    }
}

// ============= 异步获取AI回答（带历史对话）=============
async function getAIAnswerAsync(userId, question, healthId, chatHistory) {
    try {
        // 把当前问题加入历史记录
        conversationHistory.push({
            role: "user",
            content: question
        });

        // 1. 提交任务（带上历史对话）
        const taskResult = await window.AIDialogAPI.dialog({
            user_id: parseInt(userId, 10),
            question: question,
            health_id: healthId ? parseInt(healthId, 10) : null,
            history: conversationHistory.slice(-6) // 只传最近6条对话（3轮）
        });

        if (taskResult.code === 202) {
            const taskId = taskResult.data.task_id;

            // 添加生成中的提示
            if (chatHistory) {
                const generatingMsg = document.createElement('div');
                generatingMsg.className = 'chat-message ai-message';
                generatingMsg.id = `generating-${taskId}`;
                generatingMsg.textContent = '⏳ AI正在思考中，请稍候...';
                chatHistory.appendChild(generatingMsg);
                chatHistory.scrollTop = chatHistory.scrollHeight;
            }

            // 2. 轮询结果
            const pollInterval = 2000;
            const maxAttempts = 30;
            let attempts = 0;

            const pollResult = async () => {
                if (attempts >= maxAttempts) {
                    const generatingElement = document.getElementById(`generating-${taskId}`);
                    if (generatingElement) {
                        generatingElement.textContent = '⏳ 生成超时，请稍后重试';
                        generatingElement.style.color = '#f56c6c';
                    }
                    return;
                }

                try {
                    const result = await window.AIDialogAPI.getResult(taskId, userId);

                    if (result.code === 200) {
                        console.log('✅ 获取到结果，完整数据:', result);

                        const generatingElement = document.getElementById(`generating-${taskId}`);
                        if (generatingElement) {
                            generatingElement.remove();
                        }

                        if (chatHistory) {
                            const aiMessage = document.createElement('div');
                            aiMessage.className = 'chat-message ai-message';

                            // 正确获取AI回答
                            let aiAnswer = '获取回答失败';
                            if (result?.data?.result?.ai_answer) {
                                aiAnswer = result.data.result.ai_answer;

                                // 把AI回答加入历史记录
                                conversationHistory.push({
                                    role: "assistant",
                                    content: aiAnswer
                                });

                                console.log('✅ 成功获取AI回答:', aiAnswer.substring(0, 50));
                            } else {
                                console.error('❌ 返回数据格式异常:', result);
                                aiAnswer = '❌ 返回数据格式异常';
                            }

                            // 使用 innerHTML 支持换行
                            aiMessage.innerHTML = aiAnswer.replace(/\n/g, '<br>');
                            chatHistory.appendChild(aiMessage);
                            chatHistory.scrollTop = chatHistory.scrollHeight;
                        }
                        return;
                    } else if (result.code === 202) {
                        attempts++;
                        const generatingElement = document.getElementById(`generating-${taskId}`);
                        if (generatingElement) {
                            const dots = '.'.repeat((attempts % 3) + 1);
                            generatingElement.textContent = `⏳ AI正在思考中${dots}`;
                        }
                        setTimeout(pollResult, pollInterval);
                    } else {
                        const generatingElement = document.getElementById(`generating-${taskId}`);
                        if (generatingElement) {
                            generatingElement.textContent = `❌ ${result.msg || '生成失败'}`;
                            generatingElement.style.color = '#f56c6c';
                        }
                        return;
                    }
                } catch (error) {
                    console.error('❌ 轮询结果失败:', error);
                    const generatingElement = document.getElementById(`generating-${taskId}`);
                    if (generatingElement) {
                        generatingElement.textContent = '❌ 获取结果失败';
                        generatingElement.style.color = '#f56c6c';
                    }
                    return;
                }
            };

            // 开始轮询
            setTimeout(pollResult, pollInterval);
        } else {
            // 直接返回结果（非异步模式）
            if (taskResult.code === 200 && chatHistory) {
                const aiMessage = document.createElement('div');
                aiMessage.className = 'chat-message ai-message';
                aiMessage.innerHTML = taskResult.data.ai_answer.replace(/\n/g, '<br>');

                // 把AI回答加入历史记录
                conversationHistory.push({
                    role: "assistant",
                    content: taskResult.data.ai_answer
                });

                chatHistory.appendChild(aiMessage);
                chatHistory.scrollTop = chatHistory.scrollHeight;
            } else if (chatHistory) {
                const errorMessage = document.createElement('div');
                errorMessage.className = 'chat-message ai-message';
                errorMessage.textContent = '❌ ' + (taskResult?.msg || '请求失败');
                chatHistory.appendChild(errorMessage);
                chatHistory.scrollTop = chatHistory.scrollHeight;
            }
        }
    } catch (error) {
        console.error('❌ 异步AI问诊失败:', error);
        throw error;
    }
}

// ============= 导出全局函数 =============
window.checkTodayCheckinStatus = checkTodayCheckinStatus;
window.autoFillUserIds = autoFillUserIds;

console.log('✅ dialog.js 初始化完成');