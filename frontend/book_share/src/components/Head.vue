<!-- src/components/Head.vue -->
<template>
  <header class="header">
    <div class="header-content">
      <h1 class="site-title" @click="toHome">阅读清单分享平台</h1>
      
      <div class="user-section">
        <!-- 用户已登录状态 -->
        <template v-if="userStore.isAuthenticated && userStore.userInfo">
          <el-dropdown @command="handleCommand" placement="bottom-end">
            <div class="user-info">
              <el-avatar 
                :size="40" 
                :src="userStore.userInfo.avatar_url?userStore.userInfo.avatar_url:defaultAvatar" 
                class="user-avatar"
              />
              <span class="username">{{ userStore.userInfo.nickname || userStore.userInfo.username }}</span>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="user">个人主页</el-dropdown-item>
                <el-dropdown-item command="profile" divided>个人中心</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        
        <!-- 用户未登录状态 -->
        <template v-else>
          <div class="auth-buttons">
            <el-button 
              type="default" 
              @click="goToLogin"
              size="default"
            >
              登录
            </el-button>
            <el-button 
              type="primary" 
              @click="goToRegister"
              size="default"
              class="register-btn"
            >
              注册
            </el-button>
          </div>
        </template>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElDropdown, ElDropdownMenu, ElDropdownItem, ElButton, ElAvatar } from 'element-plus';
import { useUserStore } from '@/stores/user';

const router = useRouter();
const userStore = useUserStore();

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';
// 处理下拉菜单命令
const handleCommand = (command: string) => {
  switch (command) {
    case 'profile':
      router.push('/profile');
      break;
    case 'logout':
      handleLogout();
      break;
    case 'user':
      router.push(`/user/${userStore.userInfo?.id}`);
      break;
    default:
      break;
  }
};

// 登出处理
const handleLogout = () => {
  userStore.clearUser();
  router.push('/login');
};

const toHome = () => {
  router.push('/');
};
// 跳转到登录页面
const goToLogin = () => {
  router.push('/login');
};

// 跳转到注册页面
const goToRegister = () => {
  router.push('/register');
};
userStore.restoreUserFromStorage();
</script>

<style scoped>
.header {
  background-color: #ffffff;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 0 20px;
  position: sticky;
  top: 0;
  z-index: 1000;
}

.header-content {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 60px;
}

.site-title {
  margin: 0;
  font-size: 1.5rem;
  font-weight: bold;
  color: #303133;
  cursor: pointer;
}

.user-section {
  display: flex;
  align-items: center;
  gap: 15px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 5px 10px;
  border-radius: 20px;
  transition: background-color 0.3s;
  outline: none; /* 去除焦点轮廓 */
  border: none; /* 确保没有边框 */
}

.user-info:focus {
  outline: none; /* 明确指定焦点时无轮廓 */
}

.user-info:hover {
  background-color: #f5f7fa;
}

.username {
  font-size: 14px;
  color: #606266;
}

.user-avatar {
  cursor: pointer;
}

.auth-buttons {
  display: flex;
  gap: 10px;
}

.register-btn {
  margin-left: 8px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .header-content {
    padding: 0 15px;
  }
  
  .site-title {
    font-size: 1.2rem;
  }
  
  .user-info .username {
    display: none; /* 在小屏幕上隐藏用户名 */
  }
  
  .auth-buttons {
    gap: 8px;
  }
  
  .register-btn {
    margin-left: 5px;
  }
}
</style>