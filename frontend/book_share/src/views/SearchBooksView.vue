<template>
    <div class="main-box">
        <Head />
        <el-card class="card">
            <div class="search-header">
                <el-input 
                    v-model="searchQuery" 
                    :placeholder="searchPlaceholder" 
                    size="large" 
                    @keyup.enter="performSearch"
                    clearable
                >
                    <template #append>
                        <el-button @click="performSearch">
                            <el-icon><Search /></el-icon>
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

            <div class="search-filters" v-if="searchTypeValue === 'book'">
                <el-row :gutter="10">
                    <el-col :span="6">
                        <el-select 
                            v-model="filters.sort" 
                            placeholder="排序方式" 
                            @change="applyFilters" 
                            clearable
                        >
                            <el-option label="默认排序" value="" />
                            <el-option label="按评分排序" value="rating" />
                            <el-option label="按出版时间" value="publish_date" />
                            <el-option label="按热度排序" value="popular" />
                        </el-select>
                    </el-col>
                    <el-col :span="6">
                        <el-input 
                            v-model="filters.author" 
                            placeholder="作者" 
                            @change="applyFilters" 
                            clearable 
                        />
                    </el-col>
                    <el-col :span="6">
                        <el-input 
                            v-model="filters.tag" 
                            placeholder="标签" 
                            @change="applyFilters" 
                            clearable 
                        />
                    </el-col>
                    <el-col :span="6">
                        <el-input 
                            v-model="filters.publisher" 
                            placeholder="出版社" 
                            @change="applyFilters" 
                            clearable 
                        />
                    </el-col>
                </el-row>
            </div>

            <el-scrollbar height="450px">
                <div class="search-results">
                    <el-skeleton v-if="loading" :rows="4" animated />

                    <div v-else-if="books.length > 0" class="books-grid">
                        <el-card 
                            v-for="book in books" 
                            :key="book.id" 
                            class="book-card" 
                            @click="goToBookDetail(book.id)"
                        >
                            <div class="book-cover">
                                <el-image 
                                    :src="book.cover_url" 
                                    :alt="book.title" 
                                    fit="scale-down" 
                                    lazy
                                >
                                    <template #error>
                                        <div class="image-error-placeholder">
                                            <el-icon><Picture /></el-icon>
                                        </div>
                                    </template>
                                </el-image>
                            </div>

                            <div class="book-info">
                                <h3 class="book-title">{{ book.title }}</h3>
                                <p class="book-author" v-if="book.author">
                                    {{ Array.isArray(book.author) ? book.author.join(', ') : book.author }}
                                </p>
                                <p class="book-publisher" v-if="book.publisher">
                                    {{ book.publisher }}
                                </p>

                                <div class="book-rating">
                                    <el-rate 
                                        :model-value="book.rating_avg/2" 
                                        disabled 
                                        show-score 
                                        score-template="{value}" 
                                        :max="5" 
                                    />
                                    <span class="rating-count">({{ book.rating_count }}人评价)</span>
                                </div>

                                <div class="book-stats">
                                    <div class="stat-item">
                                        <el-tag type="info" size="small">想读 {{ book.want_read_count }}</el-tag>
                                    </div>
                                    <div class="stat-item">
                                        <el-tag type="warning" size="small">在读 {{ book.reading_count }}</el-tag>
                                    </div>
                                    <div class="stat-item">
                                        <el-tag type="success" size="small">已读 {{ book.read_count }}</el-tag>
                                    </div>
                                </div>

                                <div class="book-tags" v-if="book.tags && book.tags.length > 0">
                                    <el-tag 
                                        v-for="tag in book.tags.slice(0, 3)" 
                                        :key="tag" 
                                        type="primary" 
                                        size="small" 
                                        class="tag"
                                    >
                                        {{ tag }}
                                    </el-tag>
                                </div>
                                
                                <!-- 显示ISBN信息 -->
                                <div class="book-isbn" v-if="book.isbn || book.isbn13">
                                    <el-text type="info" size="small">
                                        ISBN: {{ book.isbn || book.isbn13 }}
                                    </el-text>
                                </div>
                            </div>
                        </el-card>
                    </div>

                    <!-- ISBN搜索结果单独展示 -->
                    <div v-else-if="!loading && books.length === 0 && searchTypeValue === 'book-isbn'" class="isbn-search-result">
                        <el-result 
                            icon="warning" 
                            :title="'未找到ISBN为 \'' + searchQuery + '\' 的书籍'"
                            sub-title="您可以尝试输入其他ISBN号，或切换到综合搜索模式查找书籍"
                        >
                            <template #extra>
                                <el-button type="primary" @click="switchToGeneralSearch">切换到综合搜索</el-button>
                            </template>
                        </el-result>
                    </div>

                    <el-empty v-else-if="!loading && books.length === 0 && searchTypeValue === 'book'" description="没有找到相关书籍" />
                </div>

                <div class="search-pagination" v-if="pagination.total > pagination.limit && searchTypeValue === 'book'">
                    <el-pagination 
                        v-model:current-page="pagination.page" 
                        v-model:page-size="pagination.limit"
                        :page-sizes="[12, 24, 36, 48]" 
                        layout="total, sizes, prev, pager, next, jumper"
                        :total="pagination.total" 
                        @size-change="handleSizeChange" 
                        @current-change="handleCurrentChange" 
                    />
                </div>
            </el-scrollbar>
        </el-card>
    </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { Search, Picture } from '@element-plus/icons-vue';
import { bookApi } from '@/utils/requests';
import Head from '@/components/Head.vue';

const route = useRoute();
const router = useRouter();

// 搜索类型：'all' 综合搜索，'isbn' ISBN搜索
const searchTypeValue = ref('');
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
const searchQuery = ref('');
const searchPlaceholder = ref('搜索书籍、作者、标签、出版社...');
const page = ref(1);
const limit = ref(12);
const loading = ref(false);

// 搜索结果
const books = ref<any[]>([]);

// 过滤器（仅用于综合搜索）
const filters = reactive({
    sort: '',
    author: '',
    tag: '',
    publisher: ''
});

// 分页信息
const pagination = reactive({
    page: 1,
    limit: 12,
    total: 0
});

// 初始化搜索
onMounted(() => {
    // 从路由参数恢复搜索状态
    const queryType = route.query.type as string || 'all';
    const queryParam = route.query.q as string || '';
    const isbnParam = route.query.isbn as string || '';
    
    if (isbnParam) {
        searchTypeValue.value = 'book-isbn';
        searchQuery.value = isbnParam;
        searchPlaceholder.value = '输入ISBN号码精确搜索';
        performSearch();
    } else if (queryParam) {
        searchTypeValue.value = 'book';
        searchQuery.value = queryParam;
        filters.author = route.query.author as string || '';
        filters.tag = route.query.tag as string || '';
        filters.publisher = route.query.publisher as string || '';
        filters.sort = route.query.sort as string || '';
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
        if (newQuery.isbn && newQuery.isbn !== searchQuery.value) {
            searchTypeValue.value = 'book-isbn';
            searchQuery.value = newQuery.isbn as string;
            searchPlaceholder.value = '输入ISBN号码精确搜索';
        }
    }
);

// 搜索类型变更处理
const onSearchTypeChange = () => {
    if (searchTypeValue.value === 'book-isbn') {
        searchPlaceholder.value = '输入ISBN号码精确搜索';
        // 清空过滤器
        filters.sort = '';
        filters.author = '';
        filters.tag = '';
        filters.publisher = '';
    } else if (searchTypeValue.value === 'book') {
        searchPlaceholder.value = '搜索书籍、作者、标签、出版社...';
    } else if (searchTypeValue.value === 'user') {
        searchPlaceholder.value = '搜索用户...';
    } else if (searchTypeValue.value === 'book-list') {
        searchPlaceholder.value = '搜索书单...';
    }
};

// 切换到综合搜索
const switchToGeneralSearch = () => {
    searchTypeValue.value = 'book';
    searchPlaceholder.value = '搜索书籍、作者、标签、出版社...';
    onSearchTypeChange();
};

// 执行搜索
const performSearch = async () => {
    if (searchTypeValue.value === 'user') {
        router.push({ name: 'SearchUsers', query: { q: searchQuery.value } });
        return;
    }
    if (searchTypeValue.value === 'book-list') {
        router.push({ name: 'SearchBookLists', query: { q: searchQuery.value } });
        return;
    }
    if (!searchQuery.value.trim()) {
        ElMessage.warning('请输入搜索关键词');
        return;
    }

    // 重置分页和结果
    page.value = 1;
    books.value = [];
    pagination.page = 1;

    // 更新路由参数
    const params: any = {};
    if (searchTypeValue.value === 'book-isbn') {
        params.type = 'isbn';
        params.isbn = searchQuery.value;
    } else {
        params.type = 'book';
        if (searchQuery.value) params.q = searchQuery.value;
        if (filters.author) params.author = filters.author;
        if (filters.tag) params.tag = filters.tag;
        if (filters.publisher) params.publisher = filters.publisher;
        if (filters.sort) params.sort = filters.sort;
    }

    router.push({ name: 'SearchBooks', query: params });

    if (searchTypeValue.value === 'book-isbn') {
        await searchByIsbn();
    } else {
        await searchByGeneral();
    }
};

// ISBN搜索
const searchByIsbn = async () => {
    loading.value = true;
    
    try {
        const response = await bookApi.getBookByIsbn(searchQuery.value);
        
        if (response.code === 200) {
            // 将单个书籍对象转换为数组格式，以便统一处理
            books.value = [response.data];
            pagination.total = 1;
        } else {
            // ISBN搜索失败，显示为空结果
            books.value = [];
            pagination.total = 0;
            console.log(response.message || '未找到对应ISBN的书籍');
        }
    } catch (error) {
        console.error('ISBN搜索失败:', error);
        ElMessage.error('ISBN搜索失败，请稍后再试');
        books.value = [];
        pagination.total = 0;
    } finally {
        loading.value = false;
    }
};

// 综合搜索
const searchByGeneral = async () => {
    loading.value = true;

    try {
        const params: any = {
            q: searchQuery.value,
            author: filters.author,
            tag: filters.tag,
            publisher: filters.publisher,
            sort: filters.sort,
            page: page.value,
            limit: limit.value
        };

        // 清除空值参数
        Object.keys(params).forEach(key => {
            if (!params[key]) delete params[key];
        });

        const response = await bookApi.searchBooks(params);

        if (response.code === 200) {
            books.value = response.data;
            // 更新分页信息
            if (response.pagination) {
                pagination.total = response.pagination.total;
                pagination.page = response.pagination.page;
                pagination.limit = response.pagination.limit;
            }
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

// 应用过滤器（仅用于综合搜索）
const applyFilters = async () => {
    if (searchTypeValue.value !== 'book' || !searchQuery.value.trim()) {
        return;
    }
    
    // 更新路由参数
    const params: any = {
        type: 'all',
        q: searchQuery.value,
        author: filters.author,
        tag: filters.tag,
        publisher: filters.publisher,
        sort: filters.sort
    };
    
    router.push({ name: 'SearchBooks', query: params });
    
    await searchByGeneral();
};

// 处理页面大小改变
const handleSizeChange = (newSize: number) => {
    limit.value = newSize;
    pagination.page = 1;
    page.value = 1;
    searchByGeneral();
};

// 处理当前页改变
const handleCurrentChange = (newPage: number) => {
    pagination.page = newPage;
    page.value = newPage;
    searchByGeneral();
};

// 跳转到书籍详情
const goToBookDetail = (bookId: number) => {
    router.push({ name: 'Book', params: { id: bookId } });
};
</script>

<style scoped>
.search-books-page {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}

.search-header {
    margin-bottom: 20px;
}

.search-filters {
    margin-bottom: 20px;
    padding: 15px;
    background-color: #f8f9fa;
    border-radius: 8px;
}

.books-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 20px;
}

.book-card {
    cursor: pointer;
    transition: transform 0.3s, box-shadow 0.3s;
}

.book-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
}

.book-cover {
    width: 100%;
    height: 200px;
    overflow: hidden;
}

.book-cover .el-image {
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

.book-info {
    padding: 15px;
}

.book-title {
    margin: 0 0 10px;
    font-size: 16px;
    font-weight: bold;
    line-height: 1.4;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.book-author,
.book-publisher {
    margin: 5px 0;
    font-size: 14px;
    color: #666;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.book-rating {
    display: flex;
    align-items: center;
    margin: 10px 0;
}

.book-rating .rating-count {
    margin-left: 10px;
    font-size: 12px;
    color: #999;
}

.book-stats {
    display: flex;
    gap: 5px;
    margin: 10px 0;
}

.stat-item {
    margin-right: 5px;
}

.book-tags {
    margin-top: 10px;
}

.book-tags .tag {
    margin-right: 5px;
    margin-bottom: 5px;
}

.book-isbn {
    margin-top: 8px;
}

.load-more {
    text-align: center;
    margin: 20px 0;
}

.search-pagination {
    margin-top: 30px;
    text-align: center;
}

.isbn-search-result {
    padding: 40px 0;
}
</style>