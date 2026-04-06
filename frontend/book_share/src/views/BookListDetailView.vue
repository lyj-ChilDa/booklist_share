<template>
    <div class="main-box" :style="{backgroundImage:`url(${booklistInfo?.cover_url})`,backgroundRepeat:'no-repeat',backgroundSize:'cover',backgroundPosition:'center'}">
        <Head />
        <!-- 权限错误页面 -->
        <el-card class="card" v-if="accessDenied">
            <div class="access-denied">
                <h2>无法访问此书单</h2>
                <p>这是一个私密书单，您没有权限查看其内容。</p>
                
                <div class="creator-info" v-if="deniedCreatorInfo">
                    <el-avatar :size="100" :src="deniedCreatorInfo.avatar_url" />
                    <div class="creator-details">
                        <h3>{{ deniedCreatorInfo.nickname || deniedCreatorInfo.username }}</h3>
                        <p>@{{ deniedCreatorInfo.username }}</p>
                    </div>
                </div>
                
                <div class="actions">
                    <el-button @click="goToUserProfile" type="primary" v-if="deniedCreatorInfo">
                        查看创建者资料
                    </el-button>
                    <el-button @click="goBack">返回上一页</el-button>
                </div>
            </div>
        </el-card>
        
        <!-- 正常页面 -->
        <el-card class="card" v-else-if="booklistInfo">
            <el-container class="main-container">
                <el-aside class="aside" width="250px">
                    <div class="creator">
                        <el-avatar :size="150" :src="userInfo?.avatar_url?userInfo.avatar_url:defaultAvatar" />
                        <el-text type="normal" style = "font-size: 16px; font-weight: bold;">
                            {{ userInfo?.nickname }}(@{{ userInfo?.username }})
                        </el-text>
                        <div style="display: flex;">
                            <el-button style="margin-left: 10px;" @click="followUser">
                                {{ userInfo?.is_followed ? '已关注√' : '关注+' }}
                            </el-button>
                            <el-button @click="goToUserProfile">进入主页</el-button>
                        </div>
                    </div>
                </el-aside>
                <el-main class="list-main">
                    <el-scrollbar max-height="500px">
                        <div class="card-header">
                            <span style="margin-right:10px;">{{ booklistInfo?.title }}</span>
                            <el-button @click="collect_booklist" :icon="isCollected ? 'StarFilled' : 'Star'">
                            </el-button>
                            <el-button @click="like_booklist">
                                <img 
                                    :src="isLiked ? '/src/assets/icons/like-full.svg' : '/src/assets/icons/like.svg'" 
                                    alt="like icon" 
                                    style="width: 15px; height: 15px;"
                                />
                            </el-button>
                            <br>
                            <el-text type="secondary">{{ booklistInfo?.description }}</el-text>
                        </div>
                        <el-row :gutter="10" style="margin-right:5px;">
                            <el-col :span="8" v-for="book in booklistItems" :key="book.item_id" style="margin: 5px 0;">
                                <el-card @click="toBookDetail(book.book.id)" style="align-items: center;height: 100%;cursor: pointer;">
                                    <el-image style="width: 100%; min-width: 150px; height: 200px" :src="book.book.cover_url" fit="cover">
                                        <template #error>
                                            <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                                                <span style="color: #999;">{{ book.book.title }}</span>
                                            </div>
                                        </template>
                                    </el-image>
                                    <div style="font-weight: bold; font-size: 16px; margin-bottom: 5px;text-align: center;">{{ book.book.title }}</div>
                                    <div style="color: #666;text-align: center;">{{ book.book.author }}</div>
                                </el-card>
                            </el-col>
                        </el-row>
                    </el-scrollbar>
                </el-main>
            </el-container>
            <template #footer>
                <div style="display: flex; align-items: center; gap: 4px;">
                    <img 
                        :src="isLiked ? '/src/assets/icons/like-full.svg' : '/src/assets/icons/like.svg'" 
                        alt="like icon" 
                        style="width: 20px; height: 20px;" 
                    />
                    <span>{{ booklistInfo?.like_count }}</span>
                </div>
            </template>
        </el-card>
        
        <!-- 加载中状态 -->
        <el-card class="card" v-else>
            <el-skeleton :rows="6" animated />
        </el-card>
    </div>
</template>

<script setup lang="ts">
import Head from '@/components/Head.vue';
import { bookListApi, socialApi } from '@/utils/requests';
import { ElMessage } from 'element-plus';
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

// 定义创建者信息的类型
interface CreatorInfo {
  id: number;
  username: string;
  nickname: string | null;
  avatar_url: string;
  is_followed?: boolean;
}

// 定义书单信息的类型
interface BookListInfo {
  id: number;
  user_id: number;
  title: string;
  description: string;
  cover_url: string;
  is_public: boolean;
  book_count: number;
  like_count: number;
  view_count: number;
  creator: CreatorInfo;
  is_liked: boolean;
  is_collected: boolean;
  created_at: string;
  updated_at: string;
}

// 定义书单项目的类型
interface BookItem {
  item_id: number;
  position: number;
  book: {
    id: number;
    title: string;
    author: string;
    cover_url: string;
    rating_avg: number;
    rating_count: number;
  };
  added_at: string;
}

const router = useRouter();

const props = defineProps({
  id: String,
});

const booklistInfo = ref<BookListInfo | null>(null);
const booklistItems = ref<BookItem[]>([]);
const accessDenied = ref(false);
const deniedCreatorInfo = ref<CreatorInfo | null>(null);

const isCollected = computed(() => {
    return booklistInfo.value ? booklistInfo.value.is_collected : false;
});

const isLiked = computed(() => {
    return booklistInfo.value ? booklistInfo.value.is_liked : false;
});

const userInfo = computed(() => {
  return booklistInfo.value ? booklistInfo.value.creator : null;
});

onMounted(() => {
    fetchBookListData();
});

async function fetchBookListData() {
    try {
        const detailResponse = await bookListApi.getBookListDetail(Number(props.id));
        
        if (detailResponse.code === 200) {
            // 成功获取书单详情
            booklistInfo.value = detailResponse.data;
            console.log('书单详情:', booklistInfo.value);
        } else if (detailResponse.code === 403) {
            // 权限不足，设置无权限状态
            accessDenied.value = true;
            // 从响应数据中获取创建者信息
            if (detailResponse.data && detailResponse.data.creator) {
                deniedCreatorInfo.value = detailResponse.data.creator;
            }
            console.log('无权限访问私密书单');
        } else {
            console.error('获取书单详情失败:', detailResponse.message);
            // 对于其他错误，也可以考虑显示错误页面
            ElMessage.error(detailResponse.message || '获取书单详情失败');
        }
        
        // 如果有权访问，再获取书单中的书籍
        if (!accessDenied.value && booklistInfo.value) {
            const booksResponse = await bookListApi.getBookListBooks(Number(props.id));
            if (booksResponse.code === 200) {
                booklistItems.value = booksResponse.data.books;
                console.log('书单包含的书籍:', booklistItems.value);
            } else {
                console.error('获取书单包含的书籍失败:', booksResponse.message);
                ElMessage.error(booksResponse.message || '获取书单书籍失败');
            }
        }
    } catch (error) {
        console.error('获取书单详情失败:', error);
        ElMessage.error('网络错误，请稍后重试');
    }
}

function collect_booklist() {
    if (isCollected.value) {
        bookListApi.uncollectBookList(Number(props.id)).then(response => {
            if (response.code === 200) {
                ElMessage({
                    message: '取消收藏',
                    type: 'success'
                });
                if (booklistInfo.value) {
                    booklistInfo.value.is_collected = false;
                }
            }
        });
    } else {
        bookListApi.collectBookList(Number(props.id)).then(response => {
            if (response.code === 200) {
                ElMessage({
                    message: '收藏成功！',
                    type: 'success'
                });
                if (booklistInfo.value) {
                    booklistInfo.value.is_collected = true;
                }
            }
        });
    }
}

function like_booklist() {
    if (isLiked.value) {
        bookListApi.unlikeBookList(Number(props.id)).then(response => {
            if (response.code === 200) {
                ElMessage({
                    message: '取消点赞',
                    type: 'success'
                });
                if (booklistInfo.value) {
                    booklistInfo.value.is_liked = false;
                    booklistInfo.value.like_count -= 1;
                }
            }
        });
    } else {
        bookListApi.likeBookList(Number(props.id)).then(response => {
            if (response.code === 200) {
                ElMessage({
                    message: '点赞成功！',
                    type: 'success'
                });
                if (booklistInfo.value) {
                    booklistInfo.value.is_liked = true;
                    booklistInfo.value.like_count += 1;
                }
            }
        });
    }
}

function followUser() {
    if (!userInfo.value) return;
    if (userInfo.value.is_followed) {
        socialApi.unfollowUser(userInfo.value.id).then(response => {
            if (response.code === 200) {
                ElMessage({
                    message: '取消关注',
                    type: 'success'
                });
                if (booklistInfo.value) {
                    booklistInfo.value.creator.is_followed = false;
                }
            }
        });
    } else {
        socialApi.followUser(userInfo.value.id).then(response => {
            if (response.code === 200) {
                ElMessage({
                    message: '关注成功！',
                    type: 'success'
                });
                if (booklistInfo.value) {
                    booklistInfo.value.creator.is_followed = true;
                }
            } else if (response.code === 400) {
                ElMessage({
                    message: response.message,
                    type: 'error'
                });
            }
        });
    }
}

function goToUserProfile() {
    // 检查是否有正常访问的书单信息
    if (userInfo.value) {
        router.push(`/user/${userInfo.value.id}`);
    } 
    // 检查是否有被拒绝访问时获得的创建者信息
    else if (deniedCreatorInfo.value) {
        router.push(`/user/${deniedCreatorInfo.value.id}`);
    }
}

function toBookDetail(id: number) {
    if (!booklistInfo.value) return;
    router.push(`/book/${id}`);
}

function goBack() {
    router.go(-1);
}
</script>

<style scoped>

.access-denied {
    text-align: center;
    padding: 40px 20px;
}

.access-denied h2 {
    color: #333;
    margin-bottom: 10px;
}

.access-denied p {
    color: #666;
    margin-bottom: 30px;
    font-size: 16px;
}

.creator-info {
    display: flex;
    flex-direction: column;
    align-items: center;
    margin: 30px 0;
}

.creator-info .el-avatar {
    margin-bottom: 15px;
}

.creator-details h3 {
    margin: 5px 0;
    color: #333;
}

.creator-details p {
    margin: 0;
    color: #666;
}

.actions {
    margin-top: 30px;
}

.actions .el-button {
    margin: 0 10px;
}

.card-header {
    font-size: 24px;
    font-weight: bold;
    text-align: left;
}

.aside {
    /* align-content: center; */
}

.list-main {
    /* justify-items: center; */
    justify-content: space-between;
}

.creator {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 20px;
    padding: 20px;
}

.creator .el-avatar {
    border: 2px solid #ccc;
}
</style>