<template>
  <div class="main-box">
    <Head />
    <el-card class="card">
      <!-- 搜索栏 -->
      <div class="search-header">
        <el-input 
          v-model="searchQuery"
          :placeholder="getPlaceholder"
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
            />
          </template>
        </el-input>
      </div>

      <!-- 搜索结果 -->
      <div class="search-results-container">
        <!-- 书籍搜索结果 -->
        <div v-if="isBookSearch" class="search-results">
          <div class="search-filters">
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
          <BookResults 
            :search-query="searchQuery"
            :search-type="searchTypeValue"
            :filters="filters"
            :loading="loading"
            :books="results.books"
            :pagination="pagination"
            @update:loading="val => loading = val"
            @update:books="val => results.books = val"
            @update:pagination="val => pagination = val"
            @search-by-general="switchToGeneralSearch"
            ref="bookResultsRef"
          />
        </div>

        <!-- 用户搜索结果 -->
        <div v-else-if="isUserSearch" class="search-results">
          <UserResults 
            :search-query="searchQuery"
            :loading="loading"
            :users="results.users"
            :pagination="pagination"
            @update:loading="val => loading = val"
            @update:users="val => results.users = val"
            @update:pagination="val => pagination = val"
            ref="userResultsRef"
          />
        </div>

        <!-- 书单搜索结果 -->
        <div v-else-if="isBookListSearch" class="search-results">
          <BookListResults 
            :search-query="searchQuery"
            :loading="loading"
            :book-lists="results.bookLists"
            :pagination="pagination"
            @update:loading="val => loading = val"
            @update:book-lists="val => results.bookLists = val"
            @update:pagination="val => pagination = val"
            ref="bookListResultsRef"
          />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { Search } from '@element-plus/icons-vue';
import Head from '@/components/Head.vue';
import BookResults from '@/components/search/BookResults.vue';
import UserResults from '@/components/search/UserResults.vue';
import BookListResults from '@/components/search/BookListResults.vue';

const route = useRoute();
const router = useRouter();

// 定义类型
interface Book {
  id: number;
  title: string;
  author: string | string[];
  publisher: string;
  cover_url: string;
  rating_avg: number;
  rating_count: number;
  want_read_count: number;
  reading_count: number;
  read_count: number;
  tags?: string[];
  isbn?: string;
  isbn13?: string;
  [key: string]: any;
}

interface User {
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

interface BookList {
  id: number;
  title: string;
  description: string;
  cover_url: string;
  book_count: number;
  like_count: number;
  view_count: number;
  user: {
    id: number;
    username: string;
    nickname: string;
    avatar_url: string | null;
  };
  [key: string]: any;
}

type SearchTypeValue = 
  | 'book' 
  | 'book-isbn' 
  | 'book-author' 
  | 'book-tag' 
  | 'book-publisher' 
  | 'user' 
  | 'book-list';

// 搜索类型值
const searchTypeValue = ref<SearchTypeValue>('book');
const searchQuery = ref('');

// 搜索类型选项
const searchType = [
  {
    value: 'book',
    label: '书籍',
    children: [
      {
        value: 'book-isbn',
        label: '书籍-ISBN',
      },
      {
        value: 'book-author',
        label: '书籍-作者',
      },
      {
        value: 'book-tag',
        label: '书籍-标签',
      },
      {
        value: 'book-publisher',
        label: '书籍-出版社',
      }
    ]
  },
  {
    value: 'user',
    label: '用户',
  },
  {
    value: 'book-list',
    label: '书单',
  },
];

// 搜索结果
const results = reactive({
  books: [] as Book[],
  users: [] as User[],
  bookLists: [] as BookList[]
});

// 搜索状态
const loading = ref(false);

// 过滤器（仅用于书籍搜索）
const filters = reactive({
  sort: '',
  author: '',
  tag: '',
  publisher: ''
});

// 分页信息
const pagination = reactive({
  page: 1,
  limit: 20,
  total: 0
});

// 组件引用
const bookResultsRef = ref<InstanceType<typeof BookResults> | null>(null);
const userResultsRef = ref<InstanceType<typeof UserResults> | null>(null);
const bookListResultsRef = ref<InstanceType<typeof BookListResults> | null>(null);

// 计算属性判断搜索类型
const isBookSearch = computed(() => ['book', 'book-isbn', 'book-author', 'book-tag', 'book-publisher'].includes(searchTypeValue.value));
const isUserSearch = computed(() => searchTypeValue.value === 'user');
const isBookListSearch = computed(() => searchTypeValue.value === 'book-list');

// 获取占位符
const getPlaceholder = computed(() => {
  if (searchTypeValue.value === 'book-isbn') {
    return '输入ISBN号码精确搜索';
  } else if (searchTypeValue.value === 'book') {
    return '搜索书籍、作者、标签、出版社...';
  } else if (searchTypeValue.value === 'user') {
    return '搜索用户名或昵称...';
  } else if (searchTypeValue.value === 'book-list') {
    return '搜索书单名称或描述...';
  } else if (searchTypeValue.value === 'book-author') {
    return '搜索作者...';
  } else if (searchTypeValue.value === 'book-tag') {
    return '搜索标签...';
  } else if (searchTypeValue.value === 'book-publisher') {
    return '搜索出版社...';
  } else {
    return '搜索书籍、书单、用户...';
  }
});

// 初始化搜索
onMounted(() => {
  // 从路由参数恢复搜索状态
  const queryType = route.query.type as SearchTypeValue || '';
  const queryParam = route.query.q as string || '';
  const isbnParam = route.query.isbn as string || '';
  
  if (queryType) {
    searchTypeValue.value = queryType;
  }
  
  if (isbnParam) {
    searchTypeValue.value = 'book-isbn';
    searchQuery.value = isbnParam;
    performSearch();
  } else if (queryParam) {
    searchQuery.value = queryParam;
    // 如果路由参数中没有指定类型，使用默认值 'book'
    if (!queryType) {
      searchTypeValue.value = 'book'; // 默认搜索书籍
    }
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
    }
    if (newQuery.type) {
      searchTypeValue.value = newQuery.type as SearchTypeValue;
    }
  }
);

// 执行搜索
const performSearch = () => {
  if (!searchQuery.value.trim()) {
    ElMessage.warning('请输入搜索关键词');
    return;
  }

  // 更新路由参数
  const params: any = {};
  if (searchTypeValue.value === 'book-isbn') {
    params.type = 'book-isbn';
    params.isbn = searchQuery.value;
  } else {
    params.type = searchTypeValue.value;
    if (searchQuery.value) params.q = searchQuery.value;
  }

  router.push({ name: 'Search', query: params });

  // 根据搜索类型执行不同的搜索
  if (isBookSearch.value && bookResultsRef.value) {
    bookResultsRef.value.performSearch();
  } else if (isUserSearch.value && userResultsRef.value) {
    userResultsRef.value.performSearch();
  } else if (isBookListSearch.value && bookListResultsRef.value) {
    bookListResultsRef.value.performSearch();
  }
};

// 应用过滤器（仅用于书籍搜索）
const applyFilters = () => {
  if (isBookSearch.value && bookResultsRef.value) {
    bookResultsRef.value.applyFilters();
  }
};

// 切换到综合搜索
const switchToGeneralSearch = () => {
  searchTypeValue.value = 'book';
};

// 搜索类型变更处理
const onSearchTypeChange = () => {
  if (searchTypeValue.value === 'book-isbn') {
    // 清空过滤器
    filters.sort = '';
    filters.author = '';
    filters.tag = '';
    filters.publisher = '';
  }
};
</script>

<style scoped>
.card {
  margin: 20px;
}

.search-header {
  margin-bottom: 20px;
}

.search-results-container {
  margin-top: 20px;
}

.search-filters {
  margin-bottom: 20px;
  padding: 15px;
  background-color: #f8f9fa;
  border-radius: 8px;
}
</style>