<template>
    <div class="main-box">
        <Head />
        <el-card class="card">
            <el-scrollbar max-height="600px">
                <div class="user-info">
                    <el-avatar :size="100" :src="userInfo?.avatar_url?userInfo?.avatar_url:defaultAvatar" />
                    <div class="text-info">
                        <span style="font-size: 18px; font-weight: bold;">
                            {{ userInfo?.nickname }}(@{{ userInfo?.username }})
                        </span>
                        <el-text type="normal" style="align-self: flex-start;">{{ userInfo?.bio || '这个人很懒，什么都没有留下' }}</el-text>
                        
                        <!-- 添加关注按钮 -->
                        <el-button 
                          style="margin-top: 10px;" 
                          @click="followUser"
                          :type="userInfo?.is_followed ? 'info' : 'primary'"
                          :plain="!userInfo?.is_followed"
                        >
                          {{ userInfo?.is_followed ? '已关注' : '关注' }}
                        </el-button>
                    </div>
                </div>
                <el-tabs v-model="activeName">
                    <el-tab-pane label="动态" name="activity">
                        <ActivityTimeline :activities="activities" />
                    </el-tab-pane>
                    <el-tab-pane label="ta的书单" name="booklist">
                        <el-card v-for="booklist in bookLists" :key="booklist.id" style="margin-bottom: 15px;">
                            <Booklist 
                                :list="booklist" 
                                :id="booklist.id"
                            />
                        </el-card>
                    </el-tab-pane>
                </el-tabs>
            </el-scrollbar>
        </el-card>
    </div>
</template>

<script setup lang="ts">
import Booklist from '@/components/activity/Booklist.vue';
import Head from '@/components/Head.vue';
import ActivityTimeline from '@/components/ActivityTimeLine.vue'; // 导入新组件
import { userapi, socialApi, bookListApi } from '@/utils/requests';
import { onMounted, ref } from 'vue';
import { ElMessage } from 'element-plus';

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

// 定义类型
interface User {
  id: number;
  username: string;
  nickname: string;
  bio?: string;
  avatar_url?: string;
  is_followed?: boolean; // 添加关注状态字段
}

interface Activity {
  id: number;
  action_type: string;
  timestamp: string;
  target: any; // 可以进一步细化这个类型
  target_id: number;
}

interface BookList {
  id: number;
  title: string;
  description: string;
  // 可以添加更多字段
}

const props = defineProps({
  id: String,
})

const userInfo = ref<User | null>(null)

const activities = ref<Activity[]>([])

const bookLists = ref<BookList[]>([])

const activeName = ref('activity');

onMounted(() => {
  console.log('用户ID:', props.id);
  userapi.getUserPublicInfo(Number(props.id)).then(response => {
    if (response.code === 200) {
      userInfo.value = response.data;
      console.log('用户信息:', userInfo.value);
    } else {
      console.error('获取用户信息失败:', response.message);
    }
  }).catch(error => {
    console.error('获取用户信息失败:', error);
  });
  socialApi.getUserActivities(Number(props.id)).then(response => {
    if (response.code === 200) {
      activities.value = response.data.data;
      console.log('用户动态:', activities.value);
    } else {
      console.error('获取用户动态失败:', response.message);
    }
  }).catch(error => {
    console.error('获取用户动态失败:', error);
  });
  bookListApi.getPublicBookLists({ user_id: Number(props.id) }).then(response => {
    if (response.code === 200) {
      bookLists.value = response.data.book_lists;
      console.log('用户的书单:', bookLists.value);
    } else {
      console.error('获取用户书单失败:', response.message);
    }
  }).catch(error => {
    console.error('获取用户书单失败:', error);
  });
});

// 添加关注/取消关注功能
function followUser(){
  if (!userInfo.value) return;
  
  if (userInfo.value.is_followed){
    socialApi.unfollowUser(userInfo.value.id).then(response => {
      if (response.code === 200) {
        ElMessage({
          message:'取消关注',
          type:'success'
        })
        if (userInfo.value) {
          userInfo.value.is_followed = false
        }
      } else if (response.code === 400) {
        ElMessage({
          message: response.message,
          type: 'error'
        })
      }
    })
  }else{
    socialApi.followUser(userInfo.value!.id).then(response => {
      if (response.code === 200) {
        ElMessage({
          message:'关注成功！',
          type:'success'
        })
        if (userInfo.value) {
          userInfo.value.is_followed = true
        }
      } else if (response.code === 400) {
        ElMessage({
          message: response.message,
          type: 'error'
        })
      }
    })
  }
}
</script>

<style scoped>
.el-avatar {
    border: 2px solid gray;
}
.user-info {
    display: flex;
    align-items: center;
    gap: 15px;
    padding: 10px;
}
.text-info {
    display: flex;
    flex-direction: column;
    gap: 10px;
}
</style>