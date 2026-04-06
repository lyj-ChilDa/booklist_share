<template>
    <div class="main-box">
        <Head />
        <el-card class="card">
            <template #header>
                <el-text type="normal" style="font-size: 24px; font-weight: bold;">
                    {{ bookInfo?.title }}
                </el-text>
            </template>
            <el-scrollbar height="500px">
                <!-- 图书信息区域 -->
                <div class="book-container">
                    <div class="book-cover-section">
                        <el-image 
                            :src="bookInfo?.cover_url" 
                            alt="书单封面" 
                            class="book-cover" 
                            fit="scale-down"
                        >
                            <template #error>
                                <div class="cover-placeholder">
                                    <span style="text-align: center;">{{ bookInfo?.title || '图书封面' }}</span>
                                </div>
                            </template>
                        </el-image>
                        <div class="status-button">
                            <el-button 
                                @click="updateReadingStatus('want_to_read')"
                                :type="bookInfo?.user_reading_status === 'want_to_read' ? 'success' : 'default'"
                            >
                                {{bookInfo?.user_reading_status === 'want_to_read' ? '想读√' : '标为想读'}}
                            </el-button>
                            <el-button 
                                @click="showStartDateDialog"
                                :type="bookInfo?.user_reading_status === 'reading' ? 'success' : 'default'"
                            >
                                {{bookInfo?.user_reading_status === 'reading' ? '在读√' : '标为在读'}}
                            </el-button>
                            <el-button 
                                @click="showFinishDateAndRatingDialog"
                                :type="bookInfo?.user_reading_status === 'read' ? 'success' : 'default'"
                            >
                                {{bookInfo?.user_reading_status === 'read' ? '已读√' : '标为已读'}}
                            </el-button>
                        </div>
                        
                        <!-- 开始阅读日期选择对话框 -->
                        <el-dialog 
                            v-model="startDateDialogVisible" 
                            title="选择开始阅读日期" 
                            width="30%"
                        >
                            <el-date-picker
                                v-model="selectedStartDate"
                                type="date"
                                placeholder="选择日期"
                                format="YYYY-MM-DD"
                                value-format="YYYY-MM-DD"
                            />
                            <template #footer>
                                <span class="dialog-footer">
                                    <el-button @click="startDateDialogVisible = false">取消</el-button>
                                    <el-button type="primary" @click="confirmStartDate">确定</el-button>
                                </span>
                            </template>
                        </el-dialog>
                        
                        <!-- 完成阅读日期和评分对话框 -->
                        <el-dialog 
                            v-model="finishDateAndRatingDialogVisible" 
                            title="完成阅读" 
                            width="30%"
                        >
                            <el-form :model="finishForm" label-position="top">
                                <el-form-item label="完成阅读日期">
                                    <el-date-picker
                                        v-model="finishForm.finishDate"
                                        type="date"
                                        placeholder="选择日期"
                                        format="YYYY-MM-DD"
                                        value-format="YYYY-MM-DD"
                                    />
                                </el-form-item>
                                <el-form-item label="评分">
                                    <el-rate
                                        v-model="finishForm.rating"
                                        :max="10"
                                        allow-half
                                        show-text
                                        :texts="['很差', '较差', '还行', '推荐', '力荐', '超棒', '惊艳', '完美', '神作', '满分']"
                                    />
                                </el-form-item>
                            </el-form>
                            <template #footer>
                                <span class="dialog-footer">
                                    <el-button @click="finishDateAndRatingDialogVisible = false">取消</el-button>
                                    <el-button type="primary" @click="confirmFinishDateAndRating">确定</el-button>
                                </span>
                            </template>
                        </el-dialog>
                        
                        <!-- 评分对话框（当已有阅读记录但未评分时） -->
                        <el-dialog 
                            v-model="ratingDialogVisible" 
                            title="为已读书籍评分" 
                            width="30%"
                        >
                            <el-form :model="ratingForm" label-position="top">
                                <el-form-item label="评分">
                                    <el-rate
                                        v-model="ratingForm.rating"
                                        :max="10"
                                        allow-half
                                        show-text
                                        :texts="['很差', '较差', '还行', '推荐', '力荐', '超棒', '惊艳', '完美', '神作', '满分']"
                                    />
                                </el-form-item>
                            </el-form>
                            <template #footer>
                                <span class="dialog-footer">
                                    <el-button @click="ratingDialogVisible = false">取消</el-button>
                                    <el-button type="primary" @click="confirmRating">确定</el-button>
                                </span>
                            </template>
                        </el-dialog>
                        
                        <!-- 评分和基本信息 -->
                        <div class="rating-section">
                            <div class="rating-display">
                                <el-rate
                                    v-model="rating"
                                    disabled
                                />
                                <span class="rating-text">({{ bookInfo?.rating_avg }}/10)</span>
                            </div>
                            
                            <div class="book-meta">
                                <div class="meta-item" v-if="bookInfo?.author && bookInfo.author.length > 0">
                                    <strong>作者:</strong>
                                    <span v-for="(author, index) in bookInfo?.author" :key="index" class="meta-value">
                                        {{ author }}{{ index < (bookInfo.author?.length || 0) - 1 ? ', ' : '' }}
                                    </span>
                                </div>
                                <div class="meta-item" v-if="bookInfo?.translator && bookInfo.translator.length > 0">
                                    <strong>译者:</strong>
                                    <span v-for="(translator, index) in bookInfo?.translator" :key="index" class="meta-value">
                                        {{ translator }}{{ index < (bookInfo.translator?.length || 0) - 1 ? ', ' : '' }}
                                    </span>
                                </div>
                                <div class="meta-item">
                                    <strong>出版社:</strong>
                                    <span class="meta-value">{{ bookInfo?.publisher }}</span>
                                </div>
                                <div class="meta-item">
                                    <strong>出版日期:</strong>
                                    <span class="meta-value">{{ bookInfo?.publish_date }}</span>
                                </div>
                                <div class="meta-item">
                                    <strong>ISBN:</strong>
                                    <span class="meta-value">{{ bookInfo?.isbn }}</span>
                                </div>
                                <div class="tags">
                                    <el-tag type="primary" v-for="(tag, index) in bookInfo?.tags" :key="index">
                                        {{ tag.name }}
                                    </el-tag>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- 图书详情区域 -->
                    <div class="book-details-section">
                        <div class="section-title">简介</div>
                        <p class="summary" v-if="bookInfo?.summary">{{ bookInfo?.summary }}</p>
                        <el-empty v-else description="暂无简介信息" />
                        <div class="section-title">目录</div>
                        <div v-if="bookInfo?.catalog" v-html="bookInfo?.catalog" class="catalog"></div>
                        <el-empty v-else description="暂无目录信息" />
                    </div>
                </div>
                
                <!-- 评论区域 -->
                <div class="comment-section">
                    <div class="section-title">短评</div>
                    
                    <!-- 发表评论输入框 -->
                    <div class="add-comment-section">
                        <el-input
                            v-model="newComment"
                            :rows="3"
                            type="textarea"
                            placeholder="分享您对这本书的看法..."
                            maxlength="500"
                            show-word-limit
                        />
                        <div class="submit-btn">
                            <el-button 
                                type="primary" 
                                @click="submitComment"
                                :disabled="!newComment.trim()"
                            >
                                发表评论
                            </el-button>
                        </div>
                    </div>
                    <!-- 分页 -->
                    <div class="pagination" v-if="bookComments.pagination.total > 0">
                        <el-pagination
                            layout="prev, pager, next"
                            :total="bookComments.pagination.total"
                            :current-page="bookComments.pagination.page"
                            :page-size="bookComments.pagination.limit"
                            @current-change="handlePageChange"
                        />
                    </div>
                    <!-- 评论列表 -->
                    <div class="comments-list">
                        <div 
                            v-for="comment in bookComments.comments" 
                            :key="comment.id" 
                            class="comment-item"
                        >
                            <div class="comment-header">
                                <el-avatar 
                                    :size="40" 
                                    :src="comment.user.avatar_url?comment.user.avatar_url:defaultAvatar"
                                    class="user-avatar" @click="toUserProfile(comment.user.id)"
                                />
                                <div class="user-info" @click="toUserProfile(comment.user.id)">
                                    <div class="username">{{ comment.user.nickname}}(@{{comment.user.username }})</div>
                                    <div class="comment-date">{{ formatDate(comment.created_at) }}</div>
                                </div>
                                <div class="comment-actions">
                                    <el-button 
                                        v-if="comment.user.id === currentUserId" 
                                        link 
                                        size="small"
                                        type="danger"
                                        @click="deleteComment(comment.id)"
                                        class="delete-btn"
                                    >
                                        <el-icon><Delete /></el-icon>
                                    </el-button>
                                    <el-button 
                                        link 
                                        size="small"
                                        @click="toggleLikeComment(comment)"
                                    >
                                        <img 
                                            :src="comment.is_liked ? '/src/assets/icons/like-full.svg' : '/src/assets/icons/like.svg'" 
                                            alt="like icon" 
                                            style="width: 20px; height: 20px;" 
                                        />
                                        {{ comment.like_count > 0 ? comment.like_count : '' }}
                                    </el-button>
                                </div>
                            </div>
                            <div class="comment-content">
                                {{ comment.content }}
                            </div>
                        </div>
                        
                        <!-- 分页 -->
                        <div class="pagination" v-if="bookComments.pagination.total > 0">
                            <el-pagination
                                layout="prev, pager, next"
                                :total="bookComments.pagination.total"
                                :current-page="bookComments.pagination.page"
                                :page-size="bookComments.pagination.limit"
                                @current-change="handlePageChange"
                            />
                        </div>
                    </div>
                </div>
            </el-scrollbar>
        </el-card>
    </div>
</template>

<script setup lang="ts">
import Head from '@/components/Head.vue';
import { bookApi, bookCommentApi } from '@/utils/requests';
import { onMounted, ref, computed } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { useUserStore } from '@/stores/user';
import { useRouter } from 'vue-router';
import { Check } from '@element-plus/icons-vue';

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

const props = defineProps({
    id: String,
})

const router = useRouter();

// 添加用户store以获取当前用户ID
const userStore = useUserStore();
const currentUserId = computed(() => userStore.userInfo?.id);

// 定义图书信息类型
interface BookInfo {
  title?: string;
  cover_url?: string;
  author?: string[];
  publisher?: string;
  origin_title?: string;
  translator?: string[];
  publish_date?: string;
  isbn?: string;
  rating_avg?: number;
  summary?: string;
  catalog?: string;
  tags?: { id: number; name: string; usage_count: number }[];
  user_reading_status?: 'want_to_read' | 'reading' | 'read' | null;
  user_rating?: number | null;
  user_relation_id?: number | null;
}

// 定义评论类型
interface Comment {
  id: number;
  user_id: number;
  parent_id: number;
  content: string;
  like_count: number;
  created_at: string;
  user: {
    id: number;
    username: string;
    nickname: string;
    avatar_url: string | null;
  };
  replies?: Comment[]; // 设为可选
  is_liked?: boolean;
}

interface Reply {
  id: number;
  user_id: number;
  parent_id: number;
  content: string;
  like_count: number;
  created_at: string;
  user: {
    id: number;
    username: string;
    nickname: string;
    avatar_url: string | null;
  };
  is_liked?: boolean;
}

interface CommentsData {
  comments: Comment[];
  pagination: {
    page: number;
    limit: number;
    total: number;
  };
}

// 弹窗控制
const startDateDialogVisible = ref(false);
const finishDateAndRatingDialogVisible = ref(false);
const ratingDialogVisible = ref(false);

// 数据状态
const bookInfo = ref<BookInfo>()
const bookComments = ref<CommentsData>({
  comments: [],
  pagination: {
    page: 1,
    limit: 20,
    total: 0
  }
})
const rating = ref(0)
const newComment = ref('')

// 日期和评分相关状态
const selectedStartDate = ref<string>('')
const finishForm = ref({
  finishDate: '',
  rating: 0
})
const ratingForm = ref({
  rating: 0
})

// 格式化日期
const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  return date.toLocaleDateString('zh-CN');
}

// 显示开始阅读日期选择对话框
const showStartDateDialog = async () => {
  if (bookInfo.value?.user_reading_status === 'reading') {
    // 如果已经是阅读中状态，直接更新为想读状态
    await updateReadingStatus('want_to_read');
    return;
  }

  // 如果用户已经有阅读记录但不是想读状态，先更新状态
  if (bookInfo.value?.user_relation_id) {
    // 已有阅读记录，直接打开日期选择
    selectedStartDate.value = new Date().toISOString().split('T')[0] || ''; // 默认今天
    startDateDialogVisible.value = true;
  } else {
    // 没有阅读记录，先添加到阅读清单
    try {
      const response = await bookApi.addToReadingList({
        book_id: Number(props.id),
        status: 'reading',
        start_date: new Date().toISOString().split('T')[0]
      });
      
      if (response.code === 201) {
        ElMessage.success('已标记为在读');
        // 更新本地状态
        bookInfo.value!.user_reading_status = 'reading';
        bookInfo.value!.user_relation_id = response.data.id;
        // 重新加载图书信息
        await loadBookDetail();
      } else {
        ElMessage.error(response.message || '操作失败');
      }
    } catch (error) {
      console.error('添加到阅读清单失败:', error);
      ElMessage.error('操作失败，请稍后重试');
    }
  }
};

// 确认开始阅读日期
const confirmStartDate = async () => {
  if (!selectedStartDate.value) {
    ElMessage.warning('请选择开始阅读日期');
    return;
  }

  try {
    let response;
    
    if (bookInfo.value?.user_relation_id) {
      // 更新现有记录
      response = await bookApi.updateReadingStatus(bookInfo.value.user_relation_id, {
        status: 'reading',
        start_date: selectedStartDate.value
      });
    } else {
      // 添加新记录
      response = await bookApi.addToReadingList({
        book_id: Number(props.id),
        status: 'reading',
        start_date: selectedStartDate.value
      });
    }
    
    if (response.code === 200 || response.code === 201) {
      ElMessage.success('已标记为在读');
      startDateDialogVisible.value = false;
      selectedStartDate.value = '';
      // 重新加载图书信息
      await loadBookDetail();
    } else {
      ElMessage.error(response.message || '操作失败');
    }
  } catch (error) {
    console.error('更新阅读状态失败:', error);
    ElMessage.error('操作失败，请稍后重试');
  }
};

// 显示完成阅读日期和评分对话框
const showFinishDateAndRatingDialog = async () => {
  if (bookInfo.value?.user_reading_status === 'read') {
    // 如果已经是已读状态，检查是否已评分
    if (bookInfo.value?.user_rating === null || bookInfo.value?.user_rating === undefined) {
      // 未评分，打开评分对话框
      ratingForm.value.rating = 0;
      ratingDialogVisible.value = true;
    } else {
      // 已评分，询问是否要修改评分
      try {
        await ElMessageBox.confirm(
          '您已经为这本书评过分了，是否要修改评分？',
          '修改评分',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning',
          }
        );
        
        ratingForm.value.rating = bookInfo.value.user_rating;
        ratingDialogVisible.value = true;
      } catch (error) {
        // 用户取消操作
        return;
      }
    }
    return;
  }

  // 设置默认值
  finishForm.value.finishDate = new Date().toISOString().split('T')[0] || '';
  finishForm.value.rating = 0;
  
  finishDateAndRatingDialogVisible.value = true;
};

// 确认完成阅读日期和评分
const confirmFinishDateAndRating = async () => {
  if (!finishForm.value.finishDate) {
    ElMessage.warning('请选择完成阅读日期');
    return;
  }

  if (finishForm.value.rating <= 0) {
    ElMessage.warning('请选择评分');
    return;
  }

  try {
    let response;
    
    if (bookInfo.value?.user_relation_id) {
      // 更新现有记录
      response = await bookApi.updateReadingStatus(bookInfo.value.user_relation_id, {
        status: 'read',
        finish_date: finishForm.value.finishDate
      });
      
      // 如果更新状态成功，再评分
      if (response.code === 200) {
        const rateResponse = await bookApi.rateBook(bookInfo.value.user_relation_id!, finishForm.value.rating);
        if (rateResponse.code === 200) {
          ElMessage.success('已完成阅读并评分');
          finishDateAndRatingDialogVisible.value = false;
          finishForm.value.finishDate = '';
          finishForm.value.rating = 0;
          // 重新加载图书信息
          await loadBookDetail();
        } else {
          ElMessage.error(rateResponse.message || '评分失败');
        }
      } else {
        ElMessage.error(response.message || '更新状态失败');
      }
    } else {
      // 添加新记录并评分
      response = await bookApi.addToReadingList({
        book_id: Number(props.id),
        status: 'read',
        finish_date: finishForm.value.finishDate
      });
      
      if (response.code === 201) {
        // 评分
        const rateResponse = await bookApi.rateBook(response.data.id, finishForm.value.rating);
        if (rateResponse.code === 200) {
          ElMessage.success('已完成阅读并评分');
          finishDateAndRatingDialogVisible.value = false;
          finishForm.value.finishDate = '';
          finishForm.value.rating = 0;
          // 重新加载图书信息
          await loadBookDetail();
        } else {
          ElMessage.error(rateResponse.message || '评分失败');
        }
      } else {
        ElMessage.error(response.message || '添加到阅读清单失败');
      }
    }
  } catch (error) {
    console.error('完成阅读并评分失败:', error);
    ElMessage.error('操作失败，请稍后重试');
  }
};

// 确认评分（单独评分）
const confirmRating = async () => {
  if (ratingForm.value.rating <= 0) {
    ElMessage.warning('请选择评分');
    return;
  }

  try {
    if (bookInfo.value?.user_relation_id) {
      const response = await bookApi.rateBook(bookInfo.value.user_relation_id, ratingForm.value.rating);
      if (response.code === 200) {
        ElMessage.success('评分成功');
        ratingDialogVisible.value = false;
        ratingForm.value.rating = 0;
        // 重新加载图书信息
        await loadBookDetail();
      } else {
        ElMessage.error(response.message || '评分失败');
      }
    } else {
      ElMessage.error('未找到阅读记录');
    }
  } catch (error) {
    console.error('评分失败:', error);
    ElMessage.error('评分失败，请稍后重试');
  }
};

// 更新阅读状态（想读按钮）
const updateReadingStatus = async (status: 'want_to_read' | 'reading' | 'read') => {
  try {
    let response;

    if (bookInfo.value?.user_relation_id) {
      // 更新现有记录
      response = await bookApi.updateReadingStatus(bookInfo.value.user_relation_id, {
        status: status
      });
    } else {
      // 添加新记录
      response = await bookApi.addToReadingList({
        book_id: Number(props.id),
        status: status
      });
    }

    if (response.code === 200 || response.code === 201) {
      const statusText = status === 'want_to_read' ? '想读' : status === 'reading' ? '在读' : '已读';
      ElMessage.success(`已标记为${statusText}`);
      // 重新加载图书信息
      await loadBookDetail();
    } else {
      ElMessage.error(response.message || '操作失败');
    }
  } catch (error) {
    console.error('更新阅读状态失败:', error);
    ElMessage.error('操作失败，请稍后重试');
  }
};

// 加载图书详情
const loadBookDetail = async () => {
  try {
    const response = await bookApi.getBookDetail(Number(props.id));
    if (response.code === 200) {
      bookInfo.value = response.data;
      // 将10分制转换为5星制
      rating.value = Number(bookInfo.value?.rating_avg) / 2;
      if (bookInfo.value?.catalog) {
        bookInfo.value.catalog = bookInfo.value.catalog.replace(/\n/g, '<br>');
      }
    } else {
      console.error('获取图书详情失败:', response.message);
    }
  } catch (error) {
    console.error('获取图书详情失败:', error);
  }
};

// 提交新评论
const submitComment = async () => {
  if (!newComment.value.trim()) {
    ElMessage.warning('请输入评论内容');
    return;
  }

  try {
    const response = await bookCommentApi.createBookComment(
      Number(props.id),
      { content: newComment.value.trim() }
    );
    
    if (response.code === 201) {
      ElMessage.success('评论发布成功');
      newComment.value = '';
      // 重新加载评论列表
      loadComments();
    } else {
      ElMessage.error(response.message || '发布评论失败');
    }
  } catch (error) {
    console.error('提交评论失败:', error);
    ElMessage.error('提交评论失败，请稍后重试');
  }
};

// 点赞/取消点赞评论
const toggleLikeComment = async (comment: Comment) => {
  try {
    let response;
    if (comment.is_liked) {
      response = await bookCommentApi.unlikeBookComment(comment.id);
    } else {
      response = await bookCommentApi.likeBookComment(comment.id);
    }
    
    if (response.code === 200) {
      comment.is_liked = !comment.is_liked;
      comment.like_count = comment.is_liked ? comment.like_count + 1 : comment.like_count - 1;
      ElMessage.success(comment.is_liked ? '已点赞' : '已取消点赞');
    } else {
      ElMessage.error(response.message || '操作失败');
    }
  } catch (error) {
    console.error('点赞操作失败:', error);
    ElMessage.error('操作失败，请稍后重试');
  }
};

// 加载评论
const loadComments = async (page: number = 1) => {
  try {
    const response = await bookCommentApi.getBookComments(Number(props.id), {
      page: page,
      limit: 20
    });
    
    if (response.code === 200) {
      bookComments.value = response.data;
    } else {
      console.error('获取评论失败:', response.message);
      ElMessage.error(response.message || '获取评论失败');
    }
  } catch (error) {
    console.error('获取评论失败:', error);
    ElMessage.error('获取评论失败，请稍后重试');
  }
};

// 删除评论方法
const deleteComment = async (commentId: number) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这条评论吗？',
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    );
    
    const response = await bookCommentApi.deleteBookComment(commentId);
    
    if (response.code === 200) {
      ElMessage.success('评论删除成功');
      // 重新加载评论列表
      loadComments();
    } else {
      ElMessage.error(response.message || '删除评论失败');
    }
  } catch (error) {
    console.error('删除评论失败:', error);
    if (error !== 'cancel') { // 用户取消操作时不显示错误消息
      ElMessage.error('删除评论失败，请稍后重试');
    }
  }
};

// 处理分页变化
const handlePageChange = (page: number) => {
  loadComments(page);
};

const toUserProfile = (userId: number) => {
  router.push({ name: 'UserProfile', params: { id: userId } });
};

onMounted(async ()=>{
    // 获取图书详情
    await loadBookDetail();
    
    // 获取图书评论
    await loadComments();
});
</script>

<style scoped>
/* 保持原有样式不变 */
.book-container {
    display: grid;
    grid-template-columns: 300px 1fr;
    gap: 20px;
    padding: 20px 0;
    height: 100%;
}

.book-cover-section {
    display: flex;
    flex-direction: column;
    gap: 20px;
}

.status-button {
    display: flex;
    justify-content: space-between;
}

.book-cover {
    width: 100%;
    height: 350px;
    border-radius: 8px;
}

.cover-placeholder {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    background-color: #f5f5f5;
    color: #999;
    border: 1px solid #e0e0e0;
}

.rating-section {
    background-color: #f9f9f9;
    padding: 15px;
    border-radius: 8px;
    border: 1px solid #eee;
    flex:1;
}

.rating-display {
    display: flex;
    align-items: center;
    margin-bottom: 15px;
    flex-wrap: wrap;
}

.rating-text {
    margin-left: 10px;
    font-size: 14px;
    color: #666;
}

.tags .el-tag{
    margin:5px;
    margin-left:0px;
}

.book-meta {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.meta-item {
    display: flex;
    flex-direction: column;
    font-size: 14px;
}

.meta-item strong {
    margin-bottom: 3px;
    color: #333;
}

.meta-value {
    color: #666;
    line-height: 1.4;
}

.book-details-section {
    display: flex;
    flex-direction: column;
    gap: 20px;
}

.section-title {
    font-size: 18px;
    font-weight: bold;
    color: #333;
    padding-bottom: 8px;
    border-bottom: 2px solid #409eff;
    margin-bottom: 10px;
}

.summary {
    line-height: 1.7;
    color: #555;
    text-align: justify;
    white-space: pre-line;
}

.catalog {
    line-height: 1.6;
    color: #555;
    background-color: #fafafa;
    padding: 15px;
    border-radius: 6px;
    border-left: 3px solid #409eff;
}

/* 新增评论样式 */
.comment-section {
    margin-top: 30px;
}

.add-comment-section {
    margin-bottom: 30px;
    background: #f9f9f9;
    padding: 15px;
    border-radius: 8px;
}

.submit-btn {
    margin-top: 10px;
    display: flex;
    justify-content: flex-end;
}

.comments-list {
    margin-top: 20px;
}

.comment-item {
    padding: 15px;
    border-bottom: 1px solid #eee;
    background: #fff;
    border-radius: 8px;
    margin-bottom: 10px;
}

.comment-header {
    display: flex;
    align-items: center;
    margin-bottom: 10px;
}

.user-avatar {
    margin-right: 10px;
    cursor: pointer;
}

.user-info {
    flex: 1;
    cursor: pointer;
}

.username {
    font-weight: bold;
    color: #333;
}

.comment-date {
    font-size: 12px;
    color: #999;
}

.comment-actions {
    display: flex;
    align-items: center;
    gap: 10px;
}

.delete-btn {
  color: #f56c6c;
}

.delete-btn:hover {
  color: #ff0000;
}

.comment-content {
    padding-left: 50px;
    color: #555;
    line-height: 1.6;
}

.reply-item {
    display: flex;
    margin-top: 10px;
    padding: 10px;
    background: #f9f9f9;
    border-radius: 6px;
    border-left: 3px solid #e6f7ff;
}

.reply-content {
    flex: 1;
}

.reply-username {
    font-weight: bold;
    color: #409eff;
}

.reply-meta {
    display: flex;
    justify-content: space-between;
    margin-top: 5px;
    font-size: 12px;
    color: #999;
}

.pagination {
    margin-top: 20px;
    display: flex;
    justify-content: center;
}

@media (max-width: 768px) {
    .book-container {
        grid-template-columns: 1fr;
        gap: 15px;
    }
    
    .book-cover {
        height: 250px;
    }
    
    .book-cover-section {
        order: 2;
    }
    
    .book-details-section {
        order: 1;
    }
    
    .comment-header {
        flex-direction: column;
        align-items: flex-start;
    }
    
    .comment-actions {
        align-self: flex-end;
        margin-top: 10px;
    }
    
    .comment-content {
        padding-left: 0;
    }
    
    .reply-item {
        flex-direction: column;
    }
}
</style>