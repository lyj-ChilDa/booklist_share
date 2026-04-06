<template>
    <el-main class="main">
        <div class="simple-info">
            <el-upload
                ref="uploadRef"
                class="avatar-uploader"
                :auto-upload="true"
                :show-file-list="false"
                :http-request="upload"
                accept=".jpg,.jpeg,.png,.gif"
            >
                <img 
                v-if="userInfo" 
                :src="userInfo.avatar_url?userInfo.avatar_url:defaultAvatar" 
                class="avatar" 
                alt="头像"
                />
            </el-upload>
            <div class="text-info">
                <el-text type="primary" class="username">
                    {{ userInfo?.nickname == null ? '无昵称' : userInfo?.nickname}}(@{{ userInfo?.username }})
                    <el-icon size="32px" style="margin-left: 10px; cursor: pointer;" @click="openEditDialog">
                        <Edit />
                    </el-icon>
                </el-text>
                <el-text type="primary" class="email">{{ userInfo?.email }}</el-text>
                <el-text type="normal" class="bio">{{ userInfo?.bio || '这个人很懒，什么都没有留下' }}</el-text>
            </div>
        </div>
    </el-main>
    <!-- 编辑用户信息对话框 -->
    <el-dialog v-model="dialogVisible" title="编辑个人信息" width="500px" :before-close="closeDialog">
        <el-form :model="editForm" :rules="formRules" ref="editFormRef" label-width="80px">
            <el-form-item label="昵称" prop="nickname">
                <el-input v-model="editForm.nickname" placeholder="请输入昵称"></el-input>
            </el-form-item>
            <el-form-item label="个人简介" prop="bio">
                <el-input 
                    v-model="editForm.bio" 
                    type="textarea" 
                    :rows="4"
                    maxlength="200"
                    show-word-limit
                    placeholder="请输入个人简介"
                ></el-input>
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="closeDialog">取消</el-button>
                <el-button type="primary" @click="submitEditForm">确认修改</el-button>
            </span>
        </template>
    </el-dialog>
</template>

<script setup lang="ts">
import { userapi } from '@/utils/requests';
import { ElMessage} from 'element-plus';
import { ref, reactive } from 'vue';
import { Edit } from '@element-plus/icons-vue';
import { useUserStore } from '@/stores/user';
import type { UploadRequestOptions } from 'element-plus';

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

const userStore = useUserStore();

const dialogVisible = ref(false)
const editFormRef = ref()

const props = defineProps({
    userInfo: {
        type: Object,
        required: true
    }
})

// 编辑表单数据
const editForm = reactive({
    nickname: '',
    bio: ''
})

// 表单验证规则
const formRules = {
    nickname: [
        { required: true, message: '请输入昵称', trigger: 'blur' },
        { min: 2, max: 20, message: '昵称长度在2-20个字符之间', trigger: 'blur' }
    ]
}

async function upload(options: UploadRequestOptions) {
  try {
    const formData = new FormData();
    console.log(options.file)
    formData.append('avatar', options.file);

    const response = await userapi.uploadAvatar(formData);
    
    if (response.code === 200) {
      // 更新用户信息中的头像URL
      if (userStore.userInfo) {
        userStore.userInfo.avatar_url = response.data.avatar_url;
        // 同时更新本地存储中的用户信息
        localStorage.setItem('user_info', JSON.stringify(userStore.userInfo));
      }
      
      // 更新当前显示的用户信息
      if (props.userInfo) {
        props.userInfo.avatar_url = response.data.avatar_url;
      }
      
      ElMessage.success(response.message || '头像上传成功');
    } else {
      ElMessage.error(response.message || '头像上传失败');
    }
  } catch (error) {
    console.error('头像上传失败:', error);
    ElMessage.error('头像上传失败，请稍后重试');
  }
}

// 打开编辑对话框
const openEditDialog = () => {
    // 将当前用户信息复制到编辑表单
    if (props.userInfo) {
        editForm.nickname = props.userInfo.nickname || '';
        editForm.bio = props.userInfo.bio || '';
    }
    dialogVisible.value = true;
}

// 关闭对话框
const closeDialog = () => {
    dialogVisible.value = false;
    // 重置表单验证
    if (editFormRef.value) {
        editFormRef.value.clearValidate()
    }
}

// 提交编辑表单
const submitEditForm = () => {
    if (editFormRef.value) {
        editFormRef.value.validate((valid: boolean) => {
            if (valid) {
                // 发送更新请求
                userapi.updateProfile({
                    nickname: editForm.nickname,
                    bio: editForm.bio
                }).then(response => {
                    if (response.code === 200) {
                        ElMessage.success('个人信息更新成功');
                        
                        // 更新本地用户信息
                        if (props.userInfo) {
                            props.userInfo.nickname = editForm.nickname;
                            props.userInfo.bio = editForm.bio;
                        }
                        
                        if (userStore.userInfo) {
                            userStore.userInfo.nickname = editForm.nickname;
                            localStorage.setItem('userInfo', JSON.stringify(userStore.userInfo));
                        }
                        
                        dialogVisible.value = false;
                    } else {
                        ElMessage.error(response.message || '更新失败');
                    }
                }).catch(error => {
                    console.error('更新个人信息失败:', error);
                    ElMessage.error('更新失败，请稍后重试');
                });
            } else {
                console.log('表单验证失败');
            }
        });
    }
}
</script>

<style scoped>
.main{
    align-content: flex-start;
}
.email{
    align-self: flex-start;
    margin-left: 10px;
}
.simple-info{
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: center;
    margin-top: 50px;
    gap: 20px;
}
.text-info{
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    gap: 20px;
}
.username{
    font-size: 24px;
    font-weight: bold;
    align-self: flex-start;
}
.bio{
    margin-left: 10px;
    font-size: 16px;
    color: var(--el-text-color-secondary);
    align-self: flex-start;
    max-width: 400px;
    min-width: 350px;
}
.avatar-uploader {
    width: 200px;
    height: 200px;
    margin-top: 10px;
    border: 4px double var(--el-border-color);
    border-radius: 100px;
    cursor: pointer;
    position: relative;
    overflow: hidden;
    transition: var(--el-transition-duration-fast);
    display: flex;
    align-items: center;
    justify-content: center;
}

.avatar-uploader:hover {
    border-color: var(--el-color-primary);
}

.avatar-uploader-icon {
    font-size: 28px;
    color: #8c939d;
    width: 100px;
    height: 100px;
    display: flex;
    align-items: center;
    justify-content: center;
}

.avatar {
    width: 200px;
    height: 200px;
    display: block;
    object-fit: cover;
    border-radius: 100px;
}
</style>