<!-- 文件: d:\阅读清单管理系统\frontend\book_share\src\components\profile\MyReadingList.vue -->
<template>
  <el-main class="reading-list-main">
    <div class="reading-list-header">
      <h2 class="section-title">
        我的阅读清单
        <!-- 添加按钮 -->
        <div class="add-book-btn">
          <el-button type="primary" @click="addBookDialogVisible = true">添加书籍</el-button>
        </div>
      </h2>
      <div class="reading-stats">
        <div class="stat-item">
          <span class="stat-number">{{ stats.want_to_read || 0 }}</span>
          <span class="stat-label">想读</span>
        </div>
        <div class="stat-item">
          <span class="stat-number">{{ stats.reading || 0 }}</span>
          <span class="stat-label">在读</span>
        </div>
        <div class="stat-item">
          <span class="stat-number">{{ stats.read || 0 }}</span>
          <span class="stat-label">已读</span>
        </div>
        <div class="stat-item">
          <span class="stat-number">{{ stats.average_rating || 0 }}</span>
          <span class="stat-label">平均分</span>
        </div>
      </div>
    </div>
    <!-- 选项卡 -->
    <el-tabs v-model="activeTab" class="reading-tabs">
      <el-scrollbar height="350px">
        <el-tab-pane label="想读" name="want_to_read">
          <ReadingStatusSection 
            :books="readingData.want_to_read" 
            status="want_to_read"
            @update-status="updateReadingStatus"
            @remove-book="removeBookFromReadingList"
            @add-tag="openTagDialog"
          />
        </el-tab-pane>
        
        <el-tab-pane label="在读" name="reading">
          <ReadingStatusSection 
            :books="readingData.reading" 
            status="reading"
            @update-status="updateReadingStatus"
            @remove-book="removeBookFromReadingList"
            @add-tag="openTagDialog"
          />
        </el-tab-pane>
        
        <el-tab-pane label="已读" name="read">
          <ReadingStatusSection 
            :books="readingData.read" 
            status="read"
            @update-status="updateReadingStatus"
            @remove-book="removeBookFromReadingList"
            @add-tag="openTagDialog"
            @rate-book="openRatingDialog"
          />
        </el-tab-pane>
      </el-scrollbar>
    </el-tabs>
    <!-- 评分对话框 -->
    <el-dialog v-model="ratingDialogVisible" title="为书籍评分" width="500px">
      <div class="rating-content">
        <div v-if="selectedBook" class="book-info">
          <img :src="selectedBook.book.cover_url" :alt="selectedBook.book.title" class="book-cover" />
          <div class="book-detail">
            <h4>{{ selectedBook.book.title }}</h4>
            <p>作者：{{ selectedBook.book.author }}</p>
          </div>
        </div>
        <el-rate
          v-model="ratingValue"
          :max="10"
          allow-half
          show-text
          :texts="['很差', '较差', '还行', '推荐', '力荐', '超棒', '非常棒', '优秀', '很好', '完美']"
        />
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="ratingDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitRating">确认评分</el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 标签管理对话框 -->
    <el-dialog v-model="tagDialogVisible" title="管理标签" width="500px">
      <div class="tag-content">
        <div v-if="selectedBook" class="book-info">
          <img :src="selectedBook.book.cover_url" :alt="selectedBook.book.title" class="book-cover" />
          <div class="book-detail">
            <h4>{{ selectedBook.book.title }}</h4>
            <p>作者：{{ selectedBook.book.author }}</p>
          </div>
        </div>
        
        <el-select 
          v-model="selectedTag" 
          filterable 
          remote
          reserve-keyword
          placeholder="搜索并添加标签"
          :remote-method="searchTags"
          :loading="tagLoading"
          style="width: 100%; margin-bottom: 15px;"
        >
          <el-option
            v-for="tag in tagOptions"
            :key="tag.id"
            :label="tag.name"
            :value="tag.name"
          />
        </el-select>
        
        <el-button type="primary" @click="addTagToBook">添加标签</el-button>
        
        <div class="current-tags">
          <el-tag
            v-for="tag in currentBookTags"
            :key="tag.id"
            closable
            @close="removeTagFromBook(tag.id)"
            style="margin-right: 8px; margin-top: 8px;"
          >
            {{ tag.name }}
          </el-tag>
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="tagDialogVisible = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
    
    <!-- 添加书籍对话框 -->
    <el-dialog v-model="addBookDialogVisible" title="添加书籍到阅读清单" width="500px">
      <el-form :model="addBookForm" :rules="addBookRules" ref="addBookFormRef" label-width="80px">
        <el-form-item label="搜索书籍" prop="query">
          <el-autocomplete
            v-model="addBookForm.query"
            :fetch-suggestions="querySearchAsync"
            placeholder="输入书名、作者或ISBN搜索"
            @select="handleSelectBook"
            style="width: 100%;"
          >
            <template #default="{ item }">
              <div class="book-suggestion">
                <img :src="item.cover_url" class="book-cover" alt="" />
                <div class="book-info">
                  <span class="book-title">{{ item.title }}</span>
                  <span class="book-author">{{ item.author }}</span>
                </div>
              </div>
            </template>
          </el-autocomplete>
        </el-form-item>
        
        <el-form-item label="阅读状态" prop="status">
          <el-radio-group v-model="addBookForm.status">
            <el-radio label="want_to_read">想读</el-radio>
            <el-radio label="reading">在读</el-radio>
            <el-radio label="read">已读</el-radio>
          </el-radio-group>
        </el-form-item>
        
        <el-form-item v-if="addBookForm.status === 'reading'" label="开始日期">
          <el-date-picker
            v-model="addBookForm.start_date"
            type="date"
            placeholder="选择开始日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        
        <el-form-item v-if="addBookForm.status === 'read'" label="完成日期">
          <el-date-picker
            v-model="addBookForm.finish_date"
            type="date"
            placeholder="选择完成日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="addBookDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitAddBookForm">添加</el-button>
        </span>
      </template>
    </el-dialog>
  </el-main>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { bookApi } from '@/utils/requests';
import ReadingStatusSection from './ReadingStatusSection.vue';

// Props - 接收来自父组件的数据
const props = defineProps({
  readingData: {
    type: Object,
    default: () => ({
      want_to_read: [],
      reading: [],
      read: [],
      pagination: {
        page: 1,
        limit: 20,
        total: 0,
        total_pages: 1
      }
    })
  },
  statsData: {
    type: Object,
    default: () => ({
      total: 0,
      want_to_read: 0,
      reading: 0,
      read: 0,
      average_rating: 0
    })
  }
});

// 计算属性 - 从props中提取数据
const readingData = computed(() => props.readingData || {
  want_to_read: [],
  reading: [],
  read: []
});

const stats = computed(() => props.statsData || {
  total: 0,
  want_to_read: 0,
  reading: 0,
  read: 0,
  average_rating: 0
});

// 选项卡控制
const activeTab = ref('want_to_read');

// 评分对话框相关
const ratingDialogVisible = ref(false);
const selectedBook = ref(null as any);
const ratingValue = ref(0);

// 标签管理对话框相关
const tagDialogVisible = ref(false);
const selectedTag = ref('');
const tagOptions = ref([] as any[]);
const tagLoading = ref(false);
const currentBookTags = ref([] as any[]);

// 添加书籍对话框相关
const addBookDialogVisible = ref(false);
const addBookForm = reactive({
  query: '',
  bookId: null as number | null,
  status: 'want_to_read',
  start_date: null as string | null,
  finish_date: null as string | null
});
const booksSuggestions = ref([] as any[]);

// 表单验证规则
const addBookRules = {
  query: [
    { required: true, message: '请输入书籍信息', trigger: 'blur' }
  ],
  status: [
    { required: true, message: '请选择阅读状态', trigger: 'change' }
  ]
};

// 打开评分对话框
const openRatingDialog = (book: any) => {
  selectedBook.value = book;
  ratingValue.value = book.rating || 0;
  ratingDialogVisible.value = true;
};

// 提交评分
const submitRating = async () => {
  if (!selectedBook.value) return;

  try {
    const response = await bookApi.rateBook(selectedBook.value.id, ratingValue.value);
    if (response.code === 200) {
      ElMessage.success('评分成功');
      ratingDialogVisible.value = false;
      // 触发父组件刷新数据
      emit('refresh-data');
    } else {
      ElMessage.error(response.message || '评分失败');
    }
  } catch (error) {
    console.error('评分失败:', error);
    ElMessage.error('评分失败');
  }
};

// 打开标签对话框
const openTagDialog = async (book: any) => {
  selectedBook.value = book;
  tagDialogVisible.value = true;
  
  // 获取当前书籍的标签
  try {
    const response = await bookApi.getBookTags(book.book_id);
    if (response.code === 200) {
      currentBookTags.value = response.data;
      currentBookTags.value = currentBookTags.value.filter(tag => tag.is_user_tagged)
    } else {
      ElMessage.error(response.message || '获取标签失败');
    }
  } catch (error) {
    console.error('获取书籍标签失败:', error);
    ElMessage.error('获取标签失败');
  }
};

// 搜索标签
const searchTags = async (query: string) => {
  if (!query) {
    tagOptions.value = [];
    return;
  }

  tagLoading.value = true;
  
  try {
    const response = await bookApi.searchTags({
      q: query,
      page: 1,
      limit: 10
    });
    
    if (response.code === 200) {
      tagOptions.value = response.data;
    } else {
      ElMessage.error(response.message || '搜索标签失败');
    }
  } catch (error) {
    console.error('搜索标签失败:', error);
    ElMessage.error('搜索标签失败');
  } finally {
    tagLoading.value = false;
  }
};

// 为书籍添加标签
const addTagToBook = async () => {
  if (!selectedBook.value || !selectedTag.value) {
    ElMessage.warning('请选择标签');
    return;
  }

  try {
    const response = await bookApi.addBookTag(selectedBook.value.book_id, selectedTag.value);
    if (response.code === 201) {
      ElMessage.success('标签添加成功');
      
      // 重新获取标签列表
      const tagsResponse = await bookApi.getBookTags(selectedBook.value.book_id);
      if (tagsResponse.code === 200) {
        currentBookTags.value = tagsResponse.data;
        currentBookTags.value = currentBookTags.value.filter(tag => tag.is_user_tagged)
      }
      
      // 重置选择
      selectedTag.value = '';
    } else {
      ElMessage.error(response.message || '添加标签失败');
    }
  } catch (error) {
    console.error('添加标签失败:', error);
    ElMessage.error('添加标签失败');
  }
};

// 从书籍移除标签
const removeTagFromBook = async (tagId: number) => {
  try {
    await ElMessageBox.confirm(
      '确定要移除这个标签吗？',
      '移除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    );

    const response = await bookApi.deleteBookTag(selectedBook.value.book_id, tagId);
    if (response.code === 200) {
      ElMessage.success('标签移除成功');
      
      // 从当前列表中移除
      currentBookTags.value = currentBookTags.value.filter((tag: any) => tag.id !== tagId);
    } else {
      ElMessage.error(response.message || '移除标签失败');
    }
  } catch (error) {
    console.log('取消移除');
  }
};

// 更新阅读状态
const updateReadingStatus = async (relationId: number, newStatus: "want_to_read" | "reading" | "read" | undefined) => {
  try {
    const response = await bookApi.updateReadingStatus(relationId, { status: newStatus });
    if (response.code === 200) {
      ElMessage.success('状态更新成功');
      // 触发父组件刷新数据
      emit('refresh-data');
    } else {
      ElMessage.error(response.message || '更新失败');
    }
  } catch (error) {
    console.error('更新阅读状态失败:', error);
    ElMessage.error('更新失败');
  }
};

// 从阅读清单移除书籍
const removeBookFromReadingList = async (relationId: number) => {
  try {
    await ElMessageBox.confirm(
      '确定要从阅读清单中移除此书籍吗？此操作不可恢复',
      '移除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    );

    const response = await bookApi.removeFromReadingList(relationId);
    if (response.code === 200) {
      ElMessage.success('书籍已从阅读清单中移除');
      // 触发父组件刷新数据
      emit('refresh-data');
    } else {
      ElMessage.error(response.message || '移除失败');
    }
  } catch (error) {
    console.log('取消移除');
  }
};

// 搜索书籍建议
const querySearchAsync = async (queryString: string, callback: any) => {
  if (!queryString) {
    callback([]);
    return;
  }

  try {
    const response = await bookApi.searchBooks({
      q: queryString,
      page: 1,
      limit: 10
    });

    if (response.code === 200) {
      booksSuggestions.value = response.data;
      callback(response.data);
    } else {
      callback([]);
      ElMessage.error(response.message || '搜索失败');
    }
  } catch (error) {
    console.error('搜索书籍失败:', error);
    callback([]);
  }
};

// 选择书籍
const handleSelectBook = (item: any) => {
  addBookForm.bookId = item.id;
  addBookForm.query = item.title;
};

// 提交添加书籍表单
const submitAddBookForm = async () => {
  if (!addBookForm.bookId) {
    ElMessage.error('请选择一本书籍');
    return;
  }

  try {
    const data: any = {
      book_id: addBookForm.bookId,
      status: addBookForm.status
    };

    if (addBookForm.start_date && addBookForm.status !== 'want_to_read') {
      data.start_date = addBookForm.start_date;
    }

    if (addBookForm.finish_date && addBookForm.status === 'read') {
      data.finish_date = addBookForm.finish_date;
    }

    const response = await bookApi.addToReadingList(data);
    if (response.code === 201) {
      ElMessage.success('书籍已添加到阅读清单');
      addBookDialogVisible.value = false;
      // 重置表单
      Object.assign(addBookForm, {
        query: '',
        bookId: null,
        status: 'want_to_read',
        start_date: null,
        finish_date: null
      });
      // 触发父组件刷新数据
      emit('refresh-data');
    } else {
      ElMessage.error(response.message || '添加失败');
    }
  } catch (error) {
    console.error('添加书籍失败:', error);
    ElMessage.error('添加失败');
  }
};

// 定义事件
const emit = defineEmits(['refresh-data']);
</script>

<style scoped>
.reading-list-main {
  align-content: flex-start;
  padding: 18px;
}

.reading-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.section-title {
  margin: 0;
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  display: flex;
}

.reading-stats {
  display: flex;
  gap: 20px;
}

.stat-item {
  text-align: center;
  padding: 10px 15px;
  background-color: #f5f7fa;
  border-radius: 6px;
}

.stat-number {
  display: block;
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
}

.stat-label {
  font-size: 12px;
  color: #909399;
}

.reading-tabs {
  width: 100%;
}

.rating-content {
  text-align: center;
}

.book-info {
  display: flex;
  align-items: center;
  margin-bottom: 20px;
}

.book-cover {
  width: 80px;
  height: 100px;
  object-fit: cover;
  margin-right: 15px;
  border-radius: 4px;
}

.book-detail h4 {
  margin: 0 0 5px 0;
  font-size: 16px;
  color: #303133;
}

.book-detail p {
  margin: 0;
  font-size: 14px;
  color: #606266;
}

.tag-content {
  min-height: 200px;
}

.current-tags {
  margin-top: 15px;
  min-height: 50px;
  padding: 10px;
  border: 1px dashed #d9d9d9;
  border-radius: 4px;
}

.add-book-btn {
  margin-left: 20px;
  align-self: center;
}

.book-suggestion {
  display: flex;
  align-items: center;
}

.book-cover {
  width: 40px;
  height: 50px;
  object-fit: cover;
  margin-right: 10px;
}

.book-info {
  display: flex;
  flex-direction: column;
}

.book-title {
  font-size: 14px;
  font-weight: bold;
}

.book-author {
  font-size: 12px;
  color: #909399;
}
</style>