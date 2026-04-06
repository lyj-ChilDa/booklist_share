<template>
    <div class="box">
        <el-result
            icon="success"
            title="注册成功"
            sub-title="请留意邮箱中的验证邮件"
        >
        <template #extra>
            <el-button type="primary" @click="to_login">已验证邮箱，前往登录</el-button>
        </template>
        </el-result>
    </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router';
const router = useRouter();
function to_login(){
    router.push('/login')
}
</script>

<style scoped>
.box {
    width: 100%;
    max-width: 420px;
    background: white;
    border-radius: 10px;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
    padding: 40px;
    box-sizing: border-box;
}
</style>