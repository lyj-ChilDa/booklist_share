<template>
    <div class="main-box">
        <Head />
        <el-card class="card">
            <div class="search-header">
                <el-input v-model="searchQuery" :placeholder="searchPlaceholder" size="large" @keyup.enter="performSearch"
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

                <div v-else-if="bookLists.length > 0" class="booklists-grid">
                    <el-card v-for="bookList in bookLists" :key="bookList.id" class="booklist-card"
                        @click="goToBookListDetail(bookList.id)">
                        <div class="booklist-cover">
                            <el-image :src="bookList.cover_url" :alt="bookList.title" fit="cover">
                                <template #error>
                                    <div class="image-error-placeholder">
                                        <el-icon>
                                            <Document />
                                        </el-icon>
                                    </div>
                                </template>
                            </el-image>
                        </div>

                        <div class="booklist-info">
                            <h3 class="booklist-title">{{ bookList.title }}</h3>
                            <p class="booklist-description" v-if="bookList.description">
                                {{ bookList.description }}
                            </p>

                            <div class="booklist-meta">
                                <div class="user-info" @click.stop="goToUserProfile(bookList.user.id)">
                                    <el-avatar :src="bookList.user.avatar_url || defaultAvatar" :size="24" />
                                    <span class="username">{{ bookList.user.nickname || bookList.user.username }}</span>
                                </div>

                                <div class="stats">
                                    <el-tag size="small" type="info">
                                        <el-icon>
                                            <Tickets />
                                        </el-icon>
                                        {{ bookList.book_count }} 本
                                    </el-tag>
                                    <el-tag size="small" type="warning">
                                        <el-icon>
                                            <Star />
                                        </el-icon>
                                        {{ bookList.like_count }} 赞
                                    </el-tag>
                                    <el-tag size="small" type="success">
                                        <el-icon>
                                            <View />
                                        </el-icon>
                                        {{ bookList.view_count }} 浏览
                                    </el-tag>
                                </div>
                            </div>
                        </div>
                    </el-card>
                </div>

                <el-empty v-else-if="!loading && bookLists.length === 0" description="没有找到相关书单" />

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
import { Search, Document, Tickets, Star, View } from '@element-plus/icons-vue';
import { bookListApi } from '@/utils/requests';
import Head from '@/components/Head.vue';

const route = useRoute();
const router = useRouter();

// 搜索参数
const searchQuery = ref('');
const searchPlaceholder = ref('搜索书单...');
const loading = ref(false);
const searchTypeValue = ref('book-list'); // 默认设置为书单搜索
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
const bookLists = ref<any[]>([]);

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
    if (searchTypeValue.value === 'user') {
        router.push({ name: 'SearchUsers', query: { q: searchQuery.value } });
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
    router.push({ name: 'SearchBookLists', query: params });

    // 重置分页和结果
    bookLists.value = [];
    pagination.page = 1;

    await loadBookLists();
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

// 加载书单
const loadBookLists = async () => {
    loading.value = true;

    try {
        const response = await bookListApi.searchBookLists({
            q: searchQuery.value,
            page: pagination.page,
            limit: pagination.limit
        });

        if (response.code === 200) {
            bookLists.value = response.data.book_lists;
            pagination.total = response.data.pagination.total;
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

// 跳转到书单详情
const goToBookListDetail = (bookListId: number) => {
    router.push({ name: 'BookListDetail', params: { id: bookListId } });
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
    router.push({ name: 'SearchBookLists', query: params });
    loadBookLists();
};

// 处理当前页改变
const handleCurrentChange = (newPage: number) => {
    pagination.page = newPage;
    // 更新路由参数
    const params: any = { q: searchQuery.value, page: newPage };
    router.push({ name: 'SearchBookLists', query: params });
    loadBookLists();
};
</script>

<style scoped>
.search-booklists-page {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}

.search-header {
    margin-bottom: 20px;
}

.booklists-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 20px;
}

.booklist-card {
    cursor: pointer;
    transition: transform 0.3s, box-shadow 0.3s;
}

.booklist-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
}

.booklist-cover {
    width: 100%;
    height: 180px;
    overflow: hidden;
}

.booklist-cover .el-image {
    width: 100%;
    height: 100%;
}

.image-error-placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
    height: 100%;
    background-color: #f5f5f5;
    color: #999;
}

.booklist-info {
    padding: 15px;
}

.booklist-title {
    margin: 0 0 10px;
    font-size: 16px;
    font-weight: bold;
    line-height: 1.4;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.booklist-description {
    margin: 10px 0;
    font-size: 14px;
    color: #666;
    line-height: 1.4;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.booklist-meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 15px;
}

.user-info {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
}

.username {
    font-size: 14px;
    color: #666;
}

.stats {
    display: flex;
    gap: 5px;
}

.search-pagination {
    margin-top: 30px;
    text-align: center;
}
</style>