<template>
    <div class="main-box">
        <Head />
        <el-card class="card">
            <div class="search-header">
                <el-input :placeholder="searchPlaceholder" v-model="searchQuery" size="large" @keyup.enter="performSearch"
                    clearable>
                    <template #append>
                        <el-button @click="performSearch">
                            <el-icon>
                                <Search />
                            </el-icon>
                        </el-button>
                    </template>
                    <template #prepend>
                        <el-tree-select 
                            v-model="searchTypeValue" 
                            :data="searchType"
                            placeholder="搜索类型" 
                            size="large" 
                            :render-after-expand="false"
                            check-strictly
                            style="width: 160px;"
                            @change="onSearchTypeChange"
                        />
                    </template>
                </el-input>
            </div>
            <el-scrollbar height="550px">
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

                    </el-card>
                </div>

                <el-empty v-else-if="!loading && users.length === 0" description="没有找到相关用户" />

                <div class="search-pagination" v-if="pagination.total > pagination.limit">
                    <el-pagination v-model:current-page="pagination.page" v-model:page-size="pagination.limit"
                        :page-sizes="[10, 20, 30, 50]" layout="total, sizes, prev, pager, next, jumper"
                        :total="pagination.total" @size-change="handleSizeChange" @current-change="handleCurrentChange" />
                </div>
            </div>
            </el-scrollbar>
        </el-card>
    </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { Search } from '@element-plus/icons-vue';
import { userapi, socialApi } from '@/utils/requests';
import Head from '@/components/Head.vue';

const route = useRoute();
const router = useRouter();

// 搜索参数
const searchQuery = ref('');
const searchPlaceholder = ref('搜索用户...');
const loading = ref(false);
const searchTypeValue = ref('user'); // 默认设置为用户搜索
const searchType = [
  {
    value:'book',
    label:'书籍-综合',
  },
  {
    value:'book-isbn',
    label:'书籍-ISBN',
  },
  {
    value:'user',
    label:'用户',
  },
  {
    value:'book-list',
    label:'书单',
  },
]

// 搜索结果
const users = ref<any[]>([]);

// 分页信息
const pagination = reactive({
    page: 1,
    limit: 20,
    total: 0
});

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

// 初始化搜索
onMounted(() => {
    // 从路由参数恢复搜索状态
    const queryParam = route.query.q as string || '';
    
    if (queryParam) {
        searchQuery.value = queryParam;
        performSearch();
    }
});

// 监听路由变化
watch(
    () => route.query,
    (newQuery) => {
        if (newQuery.q && newQuery.q !== searchQuery.value) {
            searchQuery.value = newQuery.q as string;
        }
    }
);

// 执行搜索
const performSearch = async () => {
    if (searchTypeValue.value === 'book-list') {
        router.push({ name: 'SearchBookLists', query: { q: searchQuery.value } });
        return;
    }
    if (searchTypeValue.value === 'book-isbn') {
        router.push({ name: 'SearchBooks', query: { isbn: searchQuery.value, type: 'isbn' } });
        return;
    }
    if (searchTypeValue.value === 'book') {
        router.push({ name: 'SearchBooks', query: { q: searchQuery.value, type: 'all' } });
        return;
    }
    if (!searchQuery.value.trim()) {
        ElMessage.warning('请输入搜索关键词');
        return;
    }
    
    // 更新路由参数
    const params: any = { q: searchQuery.value };
    router.push({ name: 'SearchUsers', query: params });

    // 重置分页和结果
    users.value = [];
    pagination.page = 1;

    await loadUsers();
};

// 搜索类型变更处理
const onSearchTypeChange = () => {
    if (searchTypeValue.value === 'book-isbn') {
        searchPlaceholder.value = '输入ISBN号码精确搜索';
    } else if (searchTypeValue.value === 'book') {
        searchPlaceholder.value = '搜索书籍、作者、标签、出版社...';
    } else if (searchTypeValue.value === 'user') {
        searchPlaceholder.value = '搜索用户...';
    } else if (searchTypeValue.value === 'book-list') {
        searchPlaceholder.value = '搜索书单...';
    }
};

// 加载用户
const loadUsers = async () => {
    loading.value = true;

    try {
        const response = await userapi.searchUsers(searchQuery.value);

        if (response.code === 200) {
            users.value = response.data.users;
            pagination.total = response.data.total;
        } else {
            ElMessage.error(response.message || '搜索失败');
        }
    } catch (error) {
        console.error('搜索失败:', error);
        ElMessage.error('搜索失败，请稍后再试');
    } finally {
        loading.value = false;
    }
};

// 关注用户
const followUser = async (userId: number) => {
    try {
        const response = await socialApi.followUser(userId);

        if (response.code === 200) {
            // 更新用户关注状态
            const user = users.value.find(u => u.id === userId);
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
            const user = users.value.find(u => u.id === userId);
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
    pagination.limit = newSize;
    // 更新路由参数
    const params: any = { q: searchQuery.value, limit: newSize };
    router.push({ name: 'SearchUsers', query: params });
    loadUsers();
};

// 处理当前页改变
const handleCurrentChange = (newPage: number) => {
    pagination.page = newPage;
    // 更新路由参数
    const params: any = { q: searchQuery.value, page: newPage };
    router.push({ name: 'SearchUsers', query: params });
    loadUsers();
};
</script>

<style scoped>
/* 原有样式保持不变 */
.search-users-page {
    max-width: 1000px;
    margin: 0 auto;
    padding: 20px;
}

.search-header {
    margin-bottom: 20px;
}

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