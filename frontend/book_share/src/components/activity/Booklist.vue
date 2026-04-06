<template>
    <div class="book-list-info" @click="viewBookList">
        <el-image :src="prop.list?.cover_url || 'https://cube.elemecdn.com/e/fd/0fc72a6e8b9bbca930ba42d8a9e3e353.svg'" 
            alt="书单封面" class="book-list-cover" fit="cover">
            <template #error>
                <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                    <span style="color: #999;text-align: center;">{{ prop.list?.title }}</span>
                </div>
            </template>
        </el-image>
        <div class="book-list-details">
            <h3 class="book-list-title">{{ prop.list?.title }}</h3>
            <p class="book-list-description">{{ prop.list?.description }}</p>
            <div class="book-list-meta">
                <span class="book-count">{{ prop.list?.book_count }} 本书</span>
            </div>
        </div>
    </div>
</template>

<script setup lang="ts">
import { ElMessage} from 'element-plus';
import { useRouter } from 'vue-router';

const router = useRouter();

const prop = defineProps({
    list: {
        type: Object,
        reqired: true
    },
    id: {
        type: Number,
        reqired: true
    }
})

// 查看书单
const viewBookList = (list: any) => {
  // 实现跳转到书单详情页的逻辑
  router.push(`/booklist/${prop.id}`);
  console.log('查看书单:', list);
  ElMessage.info(`正在查看书单: ${prop.list?.title}`);
};
</script>

<style scoped>
.book-list-info {
  display: flex;
  flex: 1;
  cursor: pointer;
}
.book-list-cover {
  width: 80px;
  height: 100px;
  object-fit: cover;
  border-radius: 4px;
  margin-right: 15px;
}

.book-list-details {
  flex: 1;
}

.book-list-title {
  margin: 0 0 8px 0;
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.book-list-description {
  margin: 0 0 10px 0;
  color: #606266;
  font-size: 14px;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.book-list-meta {
  display: flex;
  gap: 15px;
  font-size: 12px;
  color: #909399;
}

.book-count{
  background-color: #f4f4f5;
  padding: 2px 8px;
  border-radius: 4px;
}
</style>