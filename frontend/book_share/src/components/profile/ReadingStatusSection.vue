<!-- 文件: d:\阅读清单管理系统\frontend\book_share\src\components\profile\ReadingStatusSection.vue -->
<template>
  <div class="reading-status-section">
    <div v-for="item in sortedBooks" :key="item.id" class="book-card">
      <div class="book-info">
        <el-image 
          :src="item.book.cover_url || '/default-cover.jpg'" 
          :alt="item.book.title" 
          class="book-cover" 
          fit="cover"
          @click="toBook(item.book.id)"
        >
          <template #error>
            <div class="image-error-placeholder">
              <span>{{ item.book.title.substring(0, 2) }}</span>
            </div>
          </template>
        </el-image>
        
        <div class="book-details">
          <h3 class="book-title">{{ item.book.title }}</h3>
          <p class="book-author">作者：{{ Array.isArray(item.book.author) ? item.book.author.join(', ') : item.book.author }}</p>
          
          <div class="book-status">
            <span class="status-badge" :class="getStatusClass(item.status)">
              {{ getStatusText(item.status) }}
            </span>
            
            <!-- 评分显示 -->
            <div v-if="item.status === 'read'" class="book-rating">
              <el-rate 
                v-if="item.rating && item.rating > 0"
                :model-value="item.rating / 2" 
                disabled 
                :max="5" 
              />
            </div>
          </div>
          
          <div class="book-dates" v-if="item.status !== 'want_to_read'">
            <span v-if="item.start_date">开始日期：{{ formatDate(item.start_date) }}</span>
            <span v-if="item.finish_date">完成日期：{{ formatDate(item.finish_date) }}</span>
          </div>
        </div>
      </div>
      
      <div class="book-actions">
        <el-dropdown v-if="item.status !== 'read'" @command="handleCommand">
          <el-button size="small">
            {{ getStatusText(item.status) }} <el-icon><arrow-down /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item 
                v-if="item.status !== 'want_to_read'" 
                :command="`changeStatus-${item.id}-want_to_read`"
              >
                想读
              </el-dropdown-item>
              <el-dropdown-item 
                v-if="item.status !== 'reading'" 
                :command="`changeStatus-${item.id}-reading`"
              >
                在读
              </el-dropdown-item>
              <el-dropdown-item 
                v-if="item.status !== 'read'" 
                :command="`changeStatus-${item.id}-read`"
              >
                已读
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        
        <el-button 
          v-else-if="!item.rating || item.rating <= 0"
          size="small" 
          type="primary" 
          @click="$emit('rateBook', item)"
        >
          评分
        </el-button>
        
        <el-button 
          size="small" 
          @click="$emit('addTag', item)"
        >
          标签
        </el-button>
        
        <el-button 
          size="small" 
          type="danger" 
          @click="$emit('removeBook', item.id)"
        >
          移除
        </el-button>
      </div>
    </div>
    
    <div v-if="books.length === 0" class="empty-data">
      <p>暂无书籍</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElIcon } from 'element-plus';
import { ArrowDown } from '@element-plus/icons-vue';
import { computed } from 'vue';
import { useRouter } from 'vue-router';

const router = useRouter();

// 定义props和emits
interface BookItem {
  id: number;
  rating?: number;
  status: string;
  book: any;
  start_date?: string;
  finish_date?: string;
}

interface Props {
  books: BookItem[];
  status: string;
}

const props = withDefaults(defineProps<Props>(), {
  books: () => [],
  status: ''
});

const emit = defineEmits(['updateStatus', 'removeBook', 'addTag', 'rateBook']);

// 计算排序后的书籍列表，未评分的排在前面
const sortedBooks = computed(() => {
  return [...props.books].sort((a, b) => {
    // 如果 a 没有评分或评分小于等于0，而 b 有评分，则 a 排在前面
    const aUnrated = !a.rating || a.rating <= 0;
    const bUnrated = !b.rating || b.rating <= 0;
    
    if (aUnrated && !bUnrated) {
      return -1; // a 排在 b 前面
    } else if (!aUnrated && bUnrated) {
      return 1; // b 排在 a 前面
    }
    // 如果都是已评分或都未评分，则保持原有顺序
    return 0;
  });
});

// 获取状态文本
const getStatusText = (status: string) => {
  switch (status) {
    case 'want_to_read': return '想读';
    case 'reading': return '在读';
    case 'read': return '已读';
    default: return status;
  }
};

// 获取状态样式类
const getStatusClass = (status: string) => {
  switch (status) {
    case 'want_to_read': return 'status-want-to-read';
    case 'reading': return 'status-reading';
    case 'read': return 'status-read';
    default: return '';
  }
};

// 格式化日期
const formatDate = (dateString: string) => {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleDateString('zh-CN');
};

// 处理命令（状态变更）
const handleCommand = (command: string) => {
  const parts = command.split('-');
  
  if (parts.length >= 3) {
    const [action, idStr, status] = parts;
    
    if (action === 'changeStatus' && idStr && status) {
      const id = parseInt(idStr);
      if (!isNaN(id)) {
        emit('updateStatus', id, status);
      }
    }
  }
};
const toBook = (bookId: number) => {
  router.push(`/book/${bookId}`)
}
</script>

<style scoped>
.reading-status-section {
  min-height: 400px;
}

.book-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  margin-bottom: 15px;
  background-color: #fff;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.book-info {
  display: flex;
  flex: 1;
}

.book-cover {
  width: 80px;
  height: 100px;
  object-fit: cover;
  border-radius: 4px;
  margin-right: 15px;
  cursor: pointer;
}

.image-error-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f0f0f0;
  color: #999;
}

.book-details {
  flex: 1;
}

.book-title {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: bold;
  color: #303133;
}

.book-author {
  margin: 0 0 10px 0;
  color: #606266;
  font-size: 14px;
}

.book-status {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 5px;
}

.status-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
}

.status-want-to-read {
  background-color: #e6f7ff;
  color: #1890ff;
  border: 1px solid #91d5ff;
}

.status-reading {
  background-color: #fff7e6;
  color: #fa8c16;
  border: 1px solid #ffd591;
}

.status-read {
  background-color: #f6ffed;
  color: #52c41a;
  border: 1px solid #b7eb8f;
}

.book-rating {
  display: flex;
  align-items: center;
}

.book-dates {
  font-size: 12px;
  color: #909399;
}

.book-dates span {
  margin-right: 15px;
}

.book-actions {
  display: flex;
  gap: 8px;
}

.empty-data {
  text-align: center;
  padding: 40px 0;
  color: #909399;
  font-size: 16px;
}
</style>