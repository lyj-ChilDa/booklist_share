<template>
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
    <div v-else-if="!loading && books.length === 0 && searchType === 'isbn'" class="isbn-search-result">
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

    <el-empty v-else-if="!loading && books.length === 0 && searchType === 'all'" description="没有找到相关书籍" />
    
    <div class="search-pagination" v-if="pagination.total > pagination.limit && searchType === 'all'">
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
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { Search, Picture } from '@element-plus/icons-vue';
import { bookApi } from '@/utils/requests';

const router = useRouter();

// 定义书籍类型
export interface Book {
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

// 定义分页类型
interface Pagination {
  page: number;
  limit: number;
  total: number;
}

// Props
const props = withDefaults(defineProps<{
  searchQuery: string;
  searchType: string;
  filters: {
    sort: string;
    author: string;
    tag: string;
    publisher: string;
  };
  loading: boolean;
  books: Book[];
  pagination: Pagination;
}>(), {
  books: () => [],
  pagination: () => ({
    page: 1,
    limit: 20,
    total: 0
  })
});

// Emits
const emit = defineEmits<{
  'update:loading': [boolean];
  'update:books': [Book[]];
  'update:pagination': [Pagination];
  'search-by-general': [];
}>();

// 综合搜索
const searchByGeneral = async () => {
  emit('update:loading', true);

  try {
    const params: any = {
      q: props.searchQuery,
      author: props.filters.author,
      tag: props.filters.tag,
      publisher: props.filters.publisher,
      sort: props.filters.sort,
      page: props.pagination.page,
      limit: props.pagination.limit
    };

    // 清除空值参数
    Object.keys(params).forEach(key => {
      if (!params[key]) delete params[key];
    });

    const response = await bookApi.searchBooks(params);

    if (response.code === 200) {
      emit('update:books', response.data as Book[]);
      // 更新分页信息
      if (response.pagination) {
        emit('update:pagination', {
          ...props.pagination,
          total: response.pagination.total,
          page: response.pagination.page,
          limit: response.pagination.limit
        });
      }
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

// ISBN搜索
const searchByIsbn = async () => {
  emit('update:loading', true);
  
  try {
    const response = await bookApi.getBookByIsbn(props.searchQuery);
    
    if (response.code === 200) {
      // 将单个书籍对象转换为数组格式，以便统一处理
      emit('update:books', [response.data as Book]);
      emit('update:pagination', {
        ...props.pagination,
        total: 1
      });
    } else {
      // ISBN搜索失败，显示为空结果
      emit('update:books', []);
      emit('update:pagination', {
        ...props.pagination,
        total: 0
      });
      console.log(response.message || '未找到对应ISBN的书籍');
    }
  } catch (error) {
    console.error('ISBN搜索失败:', error);
    ElMessage.error('ISBN搜索失败，请稍后再试');
    emit('update:books', []);
    emit('update:pagination', {
      ...props.pagination,
      total: 0
    });
  } finally {
    emit('update:loading', false);
  }
};

// 执行搜索
const performSearch = async () => {
  if (props.searchType === 'isbn') {
    await searchByIsbn();
  } else {
    await searchByGeneral();
  }
};

// 切换到综合搜索
const switchToGeneralSearch = () => {
  emit('search-by-general');
};

// 应用过滤器（仅用于综合搜索）
const applyFilters = async () => {
  if (props.searchType !== 'all' || !props.searchQuery.trim()) {
    return;
  }
  
  await searchByGeneral();
};

// 处理页面大小改变
const handleSizeChange = (newSize: number) => {
  emit('update:pagination', {
    ...props.pagination,
    limit: newSize,
    page: 1
  });
  searchByGeneral();
};

// 处理当前页改变
const handleCurrentChange = (newPage: number) => {
  emit('update:pagination', {
    ...props.pagination,
    page: newPage
  });
  searchByGeneral();
};

// 跳转到书籍详情
const goToBookDetail = (bookId: number) => {
  router.push({ name: 'Book', params: { id: bookId } });
};

// 暴露方法给父组件
defineExpose({
  performSearch,
  applyFilters,
  handleSizeChange,
  handleCurrentChange
});
</script>

<style scoped>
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

.search-pagination {
  margin-top: 30px;
  text-align: center;
}

.isbn-search-result {
  padding: 40px 0;
}
</style>