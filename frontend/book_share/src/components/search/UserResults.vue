<template>
  <div class="search-results">
    <el-skeleton v-if="loading" :rows="4" animated />

    <div v-else-if="users.length > 0" class="users-grid">
      <el-card v-for="user in users" :key="user.id" class="user-card">
        <div class="user-header">
          <el-avatar :src="user.avatar_url || defaultAvatar" :size="80"
            @click="goToUserProfile(user.id)" />
          <div class="user-basic-info">
            <h3 class="user-name" @click="goToUserProfile(user.id)">
              {{ user.nickname || user.username }}
            </h3>
            <p class="user-username">@{{ user.username }}</p>
            <p class="user-bio" v-if="user.bio">{{ user.bio }}</p>

            <div class="user-actions">
              <el-button v-if="!user.is_followed" type="primary" size="small"
                @click="followUser(user.id)">
                关注
              </el-button>
              <el-button v-else type="success" size="small" plain @click="unfollowUser(user.id)">
                已关注
              </el-button>

              <el-button type="text" size="small" @click="goToUserProfile(user.id)">
                查看资料
              </el-button>
            </div>
          </div>
        </div>

        <div class="user-stats">
          <div class="stat-item">
            <span class="stat-number">{{ user.book_lists_count }}</span>
            <span class="stat-label">书单</span>
          </div>
          <div class="stat-item">
            <span class="stat-number">{{ user.collected_count }}</span>
            <span class="stat-label">收藏</span>
          </div>
          <div class="stat-item">
            <span class="stat-number">--</span>
            <span class="stat-label">关注</span>
          </div>
        </div>
      </el-card>
    </div>

    <el-empty v-else-if="!loading && users.length === 0" description="没有找到相关用户" />

    <div class="search-pagination" v-if="pagination.total > pagination.limit">
      <el-pagination v-model:current-page="pagination.page" v-model:page-size="pagination.limit"
        :page-sizes="[10, 20, 30, 50]" layout="total, sizes, prev, pager, next, jumper"
        :total="pagination.total" @size-change="handleSizeChange" @current-change="handleCurrentChange" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { userapi, socialApi } from '@/utils/requests';

const router = useRouter();

// 定义用户类型
export interface User {
  id: number;
  username: string;
  nickname: string;
  avatar_url: string | null;
  bio: string;
  book_lists_count: number;
  collected_count: number;
  is_followed: boolean;
  [key: string]: any;
}

// 定义分页类型
interface Pagination {
  page: number;
  limit: number;
  total: number;
}

// Props
const props = withDefaults(defineProps<{
  searchQuery: string;
  loading: boolean;
  users: User[];
  pagination: Pagination;
}>(), {
  users: () => [],
  pagination: () => ({
    page: 1,
    limit: 20,
    total: 0
  })
});

// Emits
const emit = defineEmits<{
  'update:loading': [boolean];
  'update:users': [User[]];
  'update:pagination': [Pagination];
}>();

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

// 加载用户
const loadUsers = async () => {
  emit('update:loading', true);

  try {
    const response = await userapi.searchUsers(props.searchQuery);

    if (response.code === 200) {
      emit('update:users', response.data.users as User[]);
      emit('update:pagination', {
        ...props.pagination,
        total: response.data.total
      });
    } else {
      ElMessage.error(response.message || '搜索失败');
    }
  } catch (error) {
    console.error('搜索失败:', error);
    ElMessage.error('搜索失败，请稍后再试');
  } finally {
    emit('update:loading', false);
  }
};

// 执行搜索
const performSearch = async () => {
  // 重置分页和结果
  emit('update:users', []);
  emit('update:pagination', {
    ...props.pagination,
    page: 1
  });

  await loadUsers();
};

// 关注用户
const followUser = async (userId: number) => {
  try {
    const response = await socialApi.followUser(userId);

    if (response.code === 200) {
      // 更新用户关注状态
      const user = props.users.find(u => u.id === userId);
      if (user) {
        user.is_followed = true;
      }
      ElMessage.success('关注成功');
    } else {
      ElMessage.error(response.message || '关注失败');
    }
  } catch (error) {
    console.error('关注失败:', error);
    ElMessage.error('关注失败，请稍后再试');
  }
};

// 取消关注用户
const unfollowUser = async (userId: number) => {
  try {
    const response = await socialApi.unfollowUser(userId);

    if (response.code === 200) {
      // 更新用户关注状态
      const user = props.users.find(u => u.id === userId);
      if (user) {
        user.is_followed = false;
      }
      ElMessage.success('已取消关注');
    } else {
      ElMessage.error(response.message || '取消关注失败');
    }
  } catch (error) {
    console.error('取消关注失败:', error);
    ElMessage.error('取消关注失败，请稍后再试');
  }
};

// 跳转到用户资料页面
const goToUserProfile = (userId: number) => {
  router.push({ name: 'UserProfile', params: { id: userId } });
};

// 处理页面大小改变
const handleSizeChange = (newSize: number) => {
  emit('update:pagination', {
    ...props.pagination,
    limit: newSize
  });
  loadUsers();
};

// 处理当前页改变
const handleCurrentChange = (newPage: number) => {
  emit('update:pagination', {
    ...props.pagination,
    page: newPage
  });
  loadUsers();
};

// 暴露方法给父组件
defineExpose({
  performSearch,
  handleSizeChange,
  handleCurrentChange
});
</script>

<style scoped>
.users-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
}

.user-card {
  display: flex;
  flex-direction: column;
}

.user-header {
  display: flex;
  gap: 15px;
  padding-bottom: 15px;
  border-bottom: 1px solid #eee;
}

.user-basic-info {
  flex: 1;
}

.user-name {
  margin: 0 0 5px;
  font-size: 18px;
  font-weight: bold;
  cursor: pointer;
  color: #333;
}

.user-name:hover {
  color: #409eff;
}

.user-username {
  margin: 0 0 5px;
  font-size: 14px;
  color: #666;
}

.user-bio {
  margin: 5px 0;
  font-size: 14px;
  color: #999;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.user-actions {
  margin-top: 10px;
}

.user-stats {
  display: flex;
  justify-content: space-around;
  padding-top: 15px;
}

.stat-item {
  text-align: center;
}

.stat-number {
  display: block;
  font-size: 18px;
  font-weight: bold;
  color: #333;
}

.stat-label {
  display: block;
  font-size: 12px;
  color: #999;
}

.search-pagination {
  margin-top: 30px;
  text-align: center;
}
</style>