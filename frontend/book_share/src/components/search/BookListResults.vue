<template>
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
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { Document, Tickets, Star, View } from '@element-plus/icons-vue';
import { bookListApi } from '@/utils/requests';

const router = useRouter();

// 定义用户类型
interface User {
  id: number;
  username: string;
  nickname: string;
  avatar_url: string | null;
  [key: string]: any;
}

// 定义书单类型
export interface BookList {
  id: number;
  title: string;
  description: string;
  cover_url: string;
  book_count: number;
  like_count: number;
  view_count: number;
  user: User;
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
  bookLists: BookList[];
  pagination: Pagination;
}>(), {
  bookLists: () => [],
  pagination: () => ({
    page: 1,
    limit: 20,
    total: 0
  })
});

// Emits
const emit = defineEmits<{
  'update:loading': [boolean];
  'update:bookLists': [BookList[]];
  'update:pagination': [Pagination];
}>();

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

// 加载书单
const loadBookLists = async () => {
  emit('update:loading', true);

  try {
    const response = await bookListApi.searchBookLists({
      q: props.searchQuery,
      page: props.pagination.page,
      limit: props.pagination.limit
    });

    if (response.code === 200) {
      emit('update:bookLists', response.data.book_lists as BookList[]);
      emit('update:pagination', {
        ...props.pagination,
        total: response.data.pagination.total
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
  emit('update:bookLists', []);
  emit('update:pagination', {
    ...props.pagination,
    page: 1
  });

  await loadBookLists();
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
  emit('update:pagination', {
    ...props.pagination,
    limit: newSize
  });
  loadBookLists();
};

// 处理当前页改变
const handleCurrentChange = (newPage: number) => {
  emit('update:pagination', {
    ...props.pagination,
    page: newPage
  });
  loadBookLists();
};

// 暴露方法给父组件
defineExpose({
  performSearch,
  handleSizeChange,
  handleCurrentChange
});
</script>

<style scoped>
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