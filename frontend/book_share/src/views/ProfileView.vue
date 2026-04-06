<!-- 文件: d:\阅读清单管理系统\frontend\book_share\src\views\ProfileView.vue -->
<template>
    <div class="main-box">
        <Head />
        <div class="down-box">
            <el-container class="profile-box">
                <el-aside class="aside">
                    <el-menu default-active="1" class="el-menu" mode="vertical" @select="changeMenu">
                        <el-menu-item index="1">个人信息</el-menu-item>
                        <el-menu-item index="2">我的书单</el-menu-item>
                        <el-menu-item index="3">我的阅读清单</el-menu-item>
                        <el-menu-item index="4">设置</el-menu-item>
                    </el-menu>
                </el-aside>
                <UserInfo :user-info="userInfo" v-if="tab == 1"/>
                <KeepAlive>
                  <MyBookList 
                    :created-data="bookLists" 
                    :collected-data="collectedBookLists" 
                    v-if="tab == 2"
                    @update-created-lists="handleUpdateCreatedLists"
                    @update-collected-lists="handleUpdateCollectedLists"
                    @page-change="handlePageChange"
                  />
                </KeepAlive>
                <KeepAlive>
                  <MyReadingList
                    :reading-data="readingData"
                    :stats-data="readingStats"
                    v-show="tab == 3"
                    @refresh-data="fetchReadingData"
                  />
                </KeepAlive>
                <Settings
                  v-show="tab == 4"
                />
            </el-container>
        </div>
    </div>
</template>

<script setup lang="ts">
import { userapi, bookListApi, bookApi } from '@/utils/requests';
import Head from '@/components/Head.vue';
import UserInfo from '@/components/profile/UserInfo.vue';
import { onMounted, ref } from 'vue';
import { useUserStore } from '@/stores/user';
import { ElMessage } from 'element-plus';
import MyBookList from '@/components/profile/MyBookList.vue';
import MyReadingList from '@/components/profile/MyReadingList.vue';
import Settings from '@/components/profile/Settings.vue';

const userStore = useUserStore();
const userInfo = ref();
const bookLists = ref();
const collectedBookLists = ref();
const readingData = ref();
const readingStats = ref();
const tab = ref(1);

// 获取用户书单数据
const fetchUserBookLists = async () => {
  try {
    const response = await bookListApi.getUserBookLists();
    if (response.code === 200) {
      bookLists.value = response.data;
      console.log('我的书单:', bookLists.value);
    } else {
      ElMessage.error(response.message || '获取我的书单失败');
    }
  } catch (error) {
    console.error('获取我的书单失败:', error);
    ElMessage.error('获取我的书单失败，请稍后重试');
  }
};

// 获取用户收藏的书单数据
const fetchCollectedBookLists = async () => {
  try {
    const response = await bookListApi.getUserCollectedBookLists();
    if (response.code === 200) {
      collectedBookLists.value = response.data;
      console.log('我收藏的书单:', collectedBookLists.value);
    } else {
      ElMessage.error(response.message || '获取我收藏的书单失败');
    }
  } catch (error) {
    console.error('获取我收藏的书单失败:', error);
    ElMessage.error('获取我收藏的书单失败，请稍后重试');
  }
};

// 获取阅读清单数据
const fetchReadingData = async () => {
  try {
    // 获取阅读清单
    const readingResponse = await bookApi.getReadingList();
    if (readingResponse.code === 200) {
      readingData.value = readingResponse.data;
    } else {
      ElMessage.error(readingResponse.message || '获取阅读清单失败');
    }
    
    // 获取阅读统计
    const statsResponse = await bookApi.getReadingStats();
    if (statsResponse.code === 200) {
      readingStats.value = statsResponse.data;
    } else {
      ElMessage.error(statsResponse.message || '获取阅读统计失败');
    }
  } catch (error) {
    console.error('获取阅读数据失败:', error);
    ElMessage.error('获取阅读数据失败，请稍后重试');
  }
};

onMounted(() => {
  console.log('挂载');
  userapi.getProfile().then(response => {
    if (response.code === 200) {
      userInfo.value = response.data;
      if (userStore.userInfo) {
        userStore.userInfo.avatar_url = response.data.avatar_url;
        userStore.userInfo.nickname = response.data.nickname;
        userStore.userInfo.username = response.data.username;
        localStorage.setItem('userInfo', JSON.stringify(userStore.userInfo));
      }

      console.log('用户信息:', userInfo.value);
    } else {
      ElMessage.error(response.message || '获取用户信息失败');
    }
  }).catch(error => {
    console.error('获取用户信息失败:', error);
    ElMessage.error('获取用户信息失败，请稍后重试');
  });
  
  fetchUserBookLists();
  fetchCollectedBookLists();
  fetchReadingData();
});

function changeMenu(index: string) {
    tab.value = Number(index);
}

// 处理创建的书单数据更新
const handleUpdateCreatedLists = (data: any) => {
  bookLists.value = data;
};

// 处理收藏的书单数据更新
const handleUpdateCollectedLists = (data: any) => {
  collectedBookLists.value = data;
};

// 处理分页变化
const handlePageChange = async (payload: { type: string; page: number }) => {
  console.log('分页变化:', payload);
  try {
    if (payload.type === 'created') {
      const response = await bookListApi.getUserBookLists({ page: payload.page });
      if (response.code === 200) {
        bookLists.value = response.data;
      }
    } else if (payload.type === 'collected') {
      const response = await bookListApi.getUserCollectedBookLists({ page: payload.page });
      if (response.code === 200) {
        collectedBookLists.value = response.data;
      }
    }
  } catch (error) {
    console.error('分页加载失败:', error);
    ElMessage.error('分页加载失败，请稍后重试');
  }
};
</script>

<style scoped>
.down-box{
    min-height:calc(100vh - 60px);
    display: flex;
    align-items: center;
}
.profile-box{
    max-width: 1200px;
    width: 100%;
    height: 550px;
    margin: 0 auto;
    box-sizing: border-box;
    box-shadow: 0 15px 30px 15px rgba(0, 0, 0, 0.12);
}
.aside{
    padding: 20px;
}
.el-menu{
    height: 100%;
}
</style>