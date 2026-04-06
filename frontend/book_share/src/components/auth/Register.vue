<!-- src/components/auth/Register.vue -->
<template>
    <div class="register-box">
        <h2 class="title">注册新账号</h2>
        <el-form ref="formRef" :model="form" :rules="rules" label-width="auto">
            <el-form-item label="用户名" prop="username">
                <el-input 
                    v-model="form.username" 
                    placeholder="请输入用户名" 
                    size="large" 
                    clearable 
                />
            </el-form-item>
            <el-form-item label="邮箱" prop="email">
                <el-input 
                    v-model="form.email" 
                    placeholder="请输入邮箱" 
                    size="large" 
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
                />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirmPassword">
                <el-input 
                    v-model="form.confirmPassword" 
                    type="password" 
                    placeholder="请再次输入密码" 
                    size="large"
                    show-password 
                />
            </el-form-item>
            <el-form-item>
                <el-button type="primary" @click="handleRegister" :loading="loading" size="large" style="width: 100%">
                    注册
                </el-button>
            </el-form-item>
            <div class="extra-links">
                <span>已有账号？</span>
                <router-link to="/login" class="link">立即登录</router-link>
            </div>
        </el-form>
    </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue';
import type { FormInstance, FormRules } from 'element-plus';
import { ElMessage } from 'element-plus';
import { useRouter } from 'vue-router';
import { authApi } from '../../utils/requests';

const loading = ref(false);
const formRef = ref<FormInstance>();
const router = useRouter();

const form = reactive({
    username: '',
    email: '',
    password: '',
    confirmPassword: ''
});

// 表单验证规则
const rules: FormRules = {
    username: [
        { required: true, message: '请输入用户名', trigger: 'blur' },
        { min: 3, max: 20, message: '用户名长度在3-20个字符之间', trigger: 'blur' },
        { pattern: /^[a-zA-Z0-9_\u4e00-\u9fa5]+$/, message: '用户名只能包含字母、数字、下划线和中文', trigger: 'blur' }
    ],
    email: [
        { required: true, message: '请输入邮箱', trigger: 'blur' },
        { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
    ],
    password: [
        { required: true, message: '请输入密码', trigger: 'blur' },
        { min: 6, max: 20, message: '密码长度在6-20个字符之间', trigger: 'blur' },
        {
            pattern: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d@$!%*?&]{6,}$/,
            message: '密码必须包含大小写字母和数字',
            trigger: 'blur'
        }
    ],
    confirmPassword: [
        { required: true, message: '请再次输入密码', trigger: 'blur' },
        {
            validator: (rule, value, callback) => {
                if (value !== form.password) {
                    callback(new Error('两次输入的密码不一致'));
                } else {
                    callback();
                }
            },
            trigger: 'blur'
        }
    ]
};

// 注册处理函数
const handleRegister = async () => {
    if (!formRef.value) return;

    // 验证表单
    const valid = await formRef.value.validate().catch(() => false);
    if (!valid) {
        return;
    }

    loading.value = true;

    try {
        // 调用后端注册API
        const result = await authApi.register({
            username: form.username.trim(),
            email: form.email.trim(),
            password: form.password
        });

        // 检查API返回的状态码
        if (result.code === 201 || result.code === 200) {
            // 注册成功
            ElMessage.success(result.message || '注册成功');

            // 跳转到登录页面
            setTimeout(() => {
                router.push('/register-success');
            }, 1500);
        } else {
            // 注册失败，显示后端返回的具体错误信息
            ElMessage.error(result.message || '注册失败');
        }
    } catch (error) {
        console.error('注册请求失败:', error);
        // 这里处理网络错误等
        if (error instanceof TypeError) {
            ElMessage.error('网络连接失败，请检查网络');
        } else {
            ElMessage.error('请求失败，请稍后重试');
        }
    } finally {
        loading.value = false;
    }
};
</script>

<style scoped>
.register-box {
    width: 100%;
    max-width: 420px;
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
    justify-content: center;
    align-items: center;
    gap: 5px;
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

/* 响应式设计
@media screen and (max-width: 768px) {
  .register-box {
    padding: 30px 20px;
    margin: 0 10px;
  }
  
  .register-container {
    padding: 10px;
  }
}

@media screen and (max-width: 480px) {
  .register-box {
    padding: 25px 15px;
  }
} */
</style>