<template>
  <el-main>
    <el-scrollbar height="500px">
    <div class="setting-header">
      <h2 class="section-title">设置</h2>
    </div>
    <!-- 修改密码 -->
    <el-card class="setting-section">
      <template #header>
        <div class="card-header">
          <span class="section-subtitle">修改密码</span>
        </div>
      </template>
      <el-form 
        :model="passwordForm" 
        :rules="passwordRules" 
        ref="passwordFormRef" 
        label-width="100px"
        class="setting-form"
      >
        <el-form-item label="当前密码" prop="current_password">
          <el-input 
            v-model="passwordForm.current_password" 
            type="password" 
            placeholder="请输入当前密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <el-input 
            v-model="passwordForm.new_password" 
            type="password" 
            placeholder="请输入新密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_new_password">
          <el-input 
            v-model="passwordForm.confirm_new_password" 
            type="password" 
            placeholder="请再次输入新密码"
            show-password
          />
        </el-form-item>
        <el-form-item>
          <el-button 
            type="primary" 
            @click="handleChangePassword"
            :loading="changePasswordLoading"
          >
            修改密码
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 隐私设置 -->
    <el-card class="setting-section">
      <template #header>
        <div class="card-header">
          <span class="section-subtitle">隐私设置</span>
        </div>
      </template>
      <el-form label-width="100px" class="setting-form">
        <el-form-item label="隐藏活动">
          <el-switch
            v-model="privacySettings.hide_activity"
            active-text="开启"
            inactive-text="关闭"
            @change="handlePrivacyChange"
          />
          <div class="privacy-desc">开启后，您的阅读状态将不会显示在公共时间线上</div>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 账户管理 -->
    <el-card class="setting-section">
      <template #header>
        <div class="card-header">
          <span class="section-subtitle">账户管理</span>
        </div>
      </template>
      <div class="account-actions">
        <el-button 
          type="danger" 
          plain 
          @click="handleDeleteAccount"
        >
          删除账户
        </el-button>
        <div class="warning-text">
          <p>注意：删除账户将会停用您的账号。</p>
        </div>
      </div>
    </el-card>
    </el-scrollbar>
  </el-main>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import type { FormInstance, FormRules } from 'element-plus';
import { authApi, userapi } from '@/utils/requests';
import { useUserStore } from '@/stores/user';

// 密码表单
const passwordForm = reactive({
  current_password: '',
  new_password: '',
  confirm_new_password: ''
});

// 隐私设置
const privacySettings = reactive({
  hide_activity: false
});

// 加载状态
const changePasswordLoading = ref(false);

// 用户仓库
const userStore = useUserStore();

// 表单验证规则
const passwordRules: FormRules = {
  current_password: [
    { required: true, message: '请输入当前密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6位', trigger: 'blur' }
  ],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 8, message: '密码长度至少8位', trigger: 'blur' },
    { 
      pattern: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)/,
      message: '密码必须包含大小写字母和数字',
      trigger: 'blur'
    }
  ],
  confirm_new_password: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { 
      validator: (rule, value, callback) => {
        if (value !== passwordForm.new_password) {
          callback(new Error('两次输入的密码不一致'));
        } else {
          callback();
        }
      },
      trigger: 'blur'
    }
  ]
};

// 表单引用
const passwordFormRef = ref<FormInstance>();

// 初始化隐私设置
onMounted(async () => {
  try {
    const response = await userapi.getProfile();
    if (response.code === 200) {
      privacySettings.hide_activity = response.data.hide_activity;
    } else {
      console.error('获取用户资料失败:', response.message);
    }
  } catch (error) {
    console.error('获取用户资料失败:', error);
  }
});

// 处理隐私设置变更
const handlePrivacyChange = async () => {
  try {
    const response = await userapi.updateProfile({
      hide_activity: privacySettings.hide_activity
    });
    
    if (response.code === 200) {
      ElMessage.success(privacySettings.hide_activity ? '已开启隐藏活动' : '已关闭隐藏活动');
      
    } else {
      ElMessage.error(response.message || '设置更新失败');
      // 恢复原值
      privacySettings.hide_activity = !privacySettings.hide_activity;
    }
  } catch (error) {
    console.error('更新隐私设置失败:', error);
    ElMessage.error('设置更新失败，请稍后重试');
    // 恢复原值
    privacySettings.hide_activity = !privacySettings.hide_activity;
  }
};

// 删除账户
const handleDeleteAccount = async () => {
  // 使用双重确认机制替代之前的计数器逻辑
  ElMessageBox.confirm(
    '这是重要操作！您确定要删除账户吗？此操作将停用您的账号。',
    '账户删除确认',
    {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    // 第二层确认，增加安全性
    return ElMessageBox.prompt(
      '请输入您的用户名以确认删除操作',
      '账户删除确认',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        inputPlaceholder: '请输入您的用户名',
        inputValidator: (value) => {
          if (!value) return '请输入用户名';
          if (value !== userStore.userInfo?.username) return '用户名不匹配';
          return true;
        },
        inputErrorMessage: '用户名不匹配',
        type: 'warning'
      }
    );
  })
  .then(async () => {
    try {
      const response = await userapi.deleteAccount();
      
      if (response.code === 200) {
        ElMessage.success('账户删除成功，您的数据将在一段时间内被保留');
        
        // 清除用户信息和token
        userStore.clearUser();
        
        // 重定向到首页
        window.location.href = '/';
      } else {
        ElMessage.error(response.message || '删除账户失败');
      }
    } catch (error) {
      console.error('删除账户失败:', error);
      ElMessage.error('删除账户失败，请稍后重试');
    }
  })
  .catch((err) => {
    if (err !== 'cancel' && err !== 'closed') {
      // 只有当错误不是取消操作时才显示错误信息
      if (err?.message?.includes('用户名不匹配')) {
        ElMessage.error('用户名验证失败，请确保输入正确的用户名');
      } else {
        ElMessage.info('操作已取消');
      }
    }
  });
};

// 修改密码
const handleChangePassword = async () => {
  if (!passwordFormRef.value) return;
  
  // 验证表单
  const valid = await passwordFormRef.value.validate().catch(() => false);
  if (!valid) return;
  
  // 确认修改密码
  ElMessageBox.confirm(
    '确定要修改密码吗？修改后需要重新登录。',
    '确认修改',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    changePasswordLoading.value = true;
    
    try {
      const response = await authApi.changePassword({
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password
      });
      
      if (response.code === 200) {
        ElMessage.success('密码修改成功！');
        
        // 清空表单
        Object.assign(passwordForm, {
          current_password: '',
          new_password: '',
          confirm_new_password: ''
        });
        
        // 提示用户重新登录
        setTimeout(() => {
          ElMessageBox.confirm(
            '密码修改成功，需要重新登录以应用更改。',
            '重新登录',
            {
              confirmButtonText: '立即登录',
              cancelButtonText: '稍后登录',
              type: 'info'
            }
          ).then(() => {
            // 清除用户信息和token
            userStore.clearUser();
            // 重定向到登录页
            window.location.href = '/login';
          }).catch(() => {
            // 用户选择稍后登录
            ElMessage.info('请尽快重新登录以确保账户安全');
          });
        }, 1000);
      } else {
        ElMessage.error(response.message || '密码修改失败');
      }
    } catch (error) {
      console.error('修改密码失败:', error);
      ElMessage.error('密码修改失败，请稍后重试');
    } finally {
      changePasswordLoading.value = false;
    }
  }).catch(() => {
    // 用户取消操作
    console.log('用户取消密码修改');
  });
};
</script>

<style scoped>
.setting-header {
  margin-top: 22px;
}

.section-title {
  margin: 0;
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}

.section-subtitle {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.setting-section {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.setting-form {
  max-width: 500px;
}

.account-actions {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.warning-text {
  color: #e6a23c;
  font-size: 14px;
  line-height: 1.5;
}

.privacy-desc {
  margin-top: 10px;
  color: #909399;
  font-size: 14px;
}
</style>