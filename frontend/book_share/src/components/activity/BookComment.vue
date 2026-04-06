<template>
    <div class="comment_info" @click="viewBook">
        <el-image :src="prop.target?.book.cover_url || 'https://cube.elemecdn.com/e/fd/0fc72a6e8b9bbca930ba42d8a9e3e353.svg'" 
            alt="书单封面" class="book-cover" fit="cover">
            <template #error>
                <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                    <span style="color: #999;text-align: center;">{{ prop.target?.book.title }}</span>
                </div>
            </template>
        </el-image>
        <div class="comment-details">
            <h3 class="book-title">{{ prop.target?.book.title }}</h3>
            <blockquote class="comment-quote">
                <p class="comment">{{ prop.target?.content }}</p>
            </blockquote>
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
})

// 查看书单
const viewBook = () => {
  // 实现跳转到书单详情页的逻辑
  router.push(`/book/${prop.target?.book.id}`);
  console.log('查看书籍:', prop.target?.book);
  ElMessage.info(`正在查看书籍: ${prop.target?.book.title}`);
};
</script>

<style scoped>
.comment_info {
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

.comment-details {
    flex: 1;
    display: flex;
    flex-direction: column;
}

.book-title {
    margin: 0 0 8px 0;
    font-size: 18px;
    font-weight: bold;
    color: #303133;
}

.comment-quote {
    margin: 0;
    padding: 15px 20px;
    background-color: #f8f9fa;
    border-radius: 0 4px 4px 0;
    position: relative;
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
}

.comment-quote:before,
.comment-quote:after {
    content: '"';
    font-family: Georgia, serif;
    font-size: 3em;
    color: #ccc;
    position: absolute;
    line-height: 1;
}

.comment-quote:before {
    top: 0px;
    left: 10px;
}

.comment-quote:after {
    content: '"';
    bottom: -15px;
    right: 10px;
    font-size: 3em;
}

.comment {
    margin: 0;
    color: #606266;
    font-size: 14px;
    line-height: 1.4;
    font-style: italic;
    position: relative;
    z-index: 1;
    /* 移除之前的多行省略号样式，以便文字能垂直居中 */
    overflow: visible;
    display: block;
}
</style>