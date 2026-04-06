<template>
    <div class="login-container">
        <router-view />
    </div>
</template>

<script setup lang="ts">
import { RouterView } from 'vue-router';
</script>

<style scoped>
/* 全屏容器，支持多种屏幕尺寸 */
.login-container {
    min-height: 100vh;
    min-width: 100%;
    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    /* padding: 20px; */
    box-sizing: border-box;
}



/* 响应式设计
@media screen and (max-width: 768px) {
    .login-box {
        padding: 30px 20px;
        margin: 0 10px;
    }
    
    .login-container {
        padding: 10px;
    }
}

@media screen and (max-width: 480px) {
    .login-box {
        padding: 25px 15px;
    }
    
    .extra-links {
        flex-direction: column;
        gap: 10px;
        align-items: center;
    }
} */
</style>