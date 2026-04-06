<template>
    <div class="book-info" @click="viewBookList">
        <el-image :src="prop.target?.book.cover_url" 
            alt="书籍封面" class="book-cover" fit="cover">
            <template #error>
                <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                    <span style="color: #999; text-align: center;">{{ prop.target?.book.title }}</span>
                </div>
            </template>
        </el-image>
        <div class="book-details">
            <h3 class="book-title">{{ prop.target?.book.title }}</h3>
            <div class="rating" v-if="prop.rating >= 0">
                打分：
                <el-rate v-model="prop.rating" disabled show-score text-color="#ff9900"/>
            </div>
            <div class="rating" v-else>
                暂未打分
            </div>
            <div class="tags" v-if="prop.target?.tags && prop.target.tags.length > 0">
                添加标签：
                <el-tag type="primary" v-for="tag in prop.target?.tags" :key="tag.id">{{ tag.name }}</el-tag>
            </div>
        </div>
    </div>
</template>

<script setup lang="ts">
import { ElMessage} from 'element-plus';
import { useRouter } from 'vue-router';

const router = useRouter();

const prop = defineProps({
    target: {
        type: Object,
        reqired: true
    },
    rating: {
        type: Number,
        required: true,
    }
})

// 查看书籍
const viewBookList = () => {
  // 实现跳转到书籍详情页的逻辑
  router.push(`/book/${prop.target?.book.id}`);
  console.log('查看书籍:', prop.target?.book);
  ElMessage.info(`正在查看书籍: ${prop.target?.book.title}`);
};
</script>

<style scoped>
.book-info {
  display: flex;
  flex: 1;
  cursor: pointer;
}
.book-cover {
  width: 80px;
  height: 100px;
  object-fit: cover;
  border-radius: 4px;
  margin-right: 15px;
}

.book-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 100px;
}

.book-title {
  margin: 0 0 8px 0;
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.rating {
  margin-bottom: 8px;
}

.tags {
  margin-top: 8px;
}

.tags .el-tag {
  margin-right: 6px;
  margin-bottom: 4px;
}
</style>