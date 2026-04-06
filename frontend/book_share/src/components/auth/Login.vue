<template>
    <div class="login-box">
        <h2 class="title">阅读清单分享平台</h2>
        <el-form ref="formRef" :model="form" :rules="rules" label-width="auto"> 
            <el-form-item label="用户名/邮箱" prop="username">
                <el-input 
                    v-model="form.username" 
                    placeholder="请输入用户名或邮箱" 
                    size="large"
                    @keyup.enter="handleLogin"
                    clearable
                />
            </el-form-item>
            <el-form-item label="密码" prop="password">
                <el-input 
                    v-model="form.password" 
                    type="password" 
                    placeholder="请输入密码" 
                    size="large"
                    show-password
                    @keyup.enter="handleLogin"
                />
            </el-form-item>
            <el-form-item>
                <el-button 
                    type="primary" 
                    @click="handleLogin" 
                    :loading="loading"
                    size="large"
                    style="width: 100%"
                >
                    登录
                </el-button>
            </el-form-item>
            <div class="extra-links">
                <router-link to="/register" class="link">注册账号</router-link>
                <router-link to="/forgot-password" class="link">忘记密码？</router-link>
            </div>
        </el-form>
    </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import type { FormInstance, FormRules } from 'element-plus';
import { ElMessage, ElNotification } from 'element-plus';
import router from '@/router';
import { useUserStore } from '@/stores/user';
import { authApi } from '../../utils/requests';

const loading = ref(false);
const formRef = ref<FormInstance>();
const userStore = useUserStore(); // 使用 Pinia store

// 检查token是否有效的方法
const validateToken = async () => {
  try {
    // 使用后端提供的验证token接口
    const result = await authApi.validateToken();
    if (result.code === 200) {
      // Token有效，更新用户信息
      userStore.setUser(result.data);
      localStorage.setItem('user_info', JSON.stringify(result.data));
      return true;
    }
  } catch (error) {
    console.error('Token validation failed:', error);
  }
  return false;
};

// 页面加载时检查是否有有效的token，如果有则自动跳转
const checkAndAutoLogin = async () => {
  if (userStore.token) {
    const isValid = await validateToken();
    if (isValid) {
      // Token有效，直接跳转到首页
      ElNotification({
        title: '自动登录',
        message: `欢迎回来，${userStore.userInfo?.username}！`,
        type: 'success',
        duration: 3000
      });
      
      const redirectPath = router.currentRoute.value.query.redirect?.toString() || '/';
      router.push(redirectPath);
      return true;
    } else {
      // Token无效，清除本地存储
      userStore.clearUser();
    }
  }
  return false;
};

onMounted(() => {
  checkAndAutoLogin();
});

const form = reactive({
    username: '',
    password: ''
});

// 表单验证规则
const rules: FormRules = {
    username: [
        { required: true, message: '请输入用户名或邮箱', trigger: 'blur' },
    ],
    password: [
        { required: true, message: '请输入密码', trigger: 'blur' },
    ]
};

// 登录处理函数
const handleLogin = async () => {
    if (!formRef.value) return;
    
    // 验证表单
    const valid = await formRef.value.validate().catch(() => false);
    if (!valid) {
        return;
    }

    loading.value = true;

    try {
        // 调用后端登录API
        const result = await authApi.login({
            username: form.username.trim(),
            password: form.password
        });
        
        if (result.code === 200) {
            // 登录成功
            ElMessage.success(result.message);
            
            // 存储用户信息和token到Pinia store
            const { data, token: userToken } = result;
            userStore.setUser(data);
            userStore.setToken(userToken);
            
            // 同时存储到本地存储，以便刷新页面后还能恢复
            localStorage.setItem('token', userToken);
            localStorage.setItem('user_info', JSON.stringify(data));
            
            // 显示欢迎通知
            ElNotification({
                title: '登录成功',
                message: `欢迎回来，${data.username}！`,
                type: 'success',
                duration: 3000
            });
            
            // 跳转到首页或之前访问的页面
            const redirectPath = router.currentRoute.value.query.redirect?.toString() || '/';
            router.push(redirectPath);
        } else {
            // 登录失败
            ElMessage.error(result.message || '登录失败');
        }
    } catch (error) {
        console.error('登录请求失败:', error);
        // 错误已在 request 方法中处理
    } finally {
        loading.value = false;
    }
};

// 页面加载时从本地存储恢复用户状态
userStore.restoreUserFromStorage();
</script>

<style scoped>
/* 登录框样式 */
.login-box {
    width: 100%;
    max-width: 420px; /* 最大宽度限制 */
    background: white;
    border-radius: 10px;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
    padding: 40px;
    box-sizing: border-box;
}

.title {
    text-align: center;
    margin-bottom: 30px;
    color: #303133;
    font-size: 24px;
    font-weight: 500;
}

.extra-links {
    display: flex;
    justify-content: space-between;
    margin-top: -10px;
}

.link {
    color: #409eff;
    text-decoration: none;
    font-size: 14px;
}

.link:hover {
    color: #66b1ff;
    text-decoration: underline;
}
</style>