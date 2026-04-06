<template>
  <div class="main-box">
    <Head />
    
    <!-- 标签选择对话框 -->
    <el-dialog
      v-model="showTagSelectionDialog"
      title="选择您的兴趣标签"
      width="60%"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="false"
    >
      <p class="dialog-description">为了给您提供更好的推荐，请选择您感兴趣的标签（至少选择3个）</p>
      
      <div class="tag-selection-container">
        <el-checkbox-group v-model="selectedTagsForColdStart">
          <!-- 文学类别 -->
          <div class="tag-category">
            <h4>文学类别</h4>
            <el-checkbox 
              v-for="tag in literatureTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
          
          <!-- 科技类别 -->
          <div class="tag-category">
            <h4>科技类别</h4>
            <el-checkbox 
              v-for="tag in techTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
          
          <!-- 生活类别 -->
          <div class="tag-category">
            <h4>生活类别</h4>
            <el-checkbox 
              v-for="tag in lifeTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
          
          <!-- 艺术类别 -->
          <div class="tag-category">
            <h4>艺术类别</h4>
            <el-checkbox 
              v-for="tag in artTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
          
          <!-- 教育类别 -->
          <div class="tag-category">
            <h4>教育类别</h4>
            <el-checkbox 
              v-for="tag in educationTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
          
          <!-- 地域类别 -->
          <div class="tag-category">
            <h4>地域类别</h4>
            <el-checkbox 
              v-for="tag in regionTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
          
          <!-- 类型类别 -->
          <div class="tag-category">
            <h4>类型类别</h4>
            <el-checkbox 
              v-for="tag in genreTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
          
          <!-- 通用标签 -->
          <div class="tag-category">
            <h4>通用标签</h4>
            <el-checkbox 
              v-for="tag in generalTags" 
              :key="tag" 
              :label="tag"
              class="tag-item"
            >
              {{ tag }}
            </el-checkbox>
          </div>
        </el-checkbox-group>
      </div>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="skipColdStart" :disabled="coldStartProcessing">跳过</el-button>
          <el-button 
            type="primary" 
            @click="submitColdStart" 
            :disabled="selectedTagsForColdStart.length < 3 || coldStartProcessing"
          >
            {{ coldStartProcessing ? '处理中...' : `确认选择 (${selectedTagsForColdStart.length}/3)` }}
          </el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 首页主体内容 -->
    <el-card class="card">
      <!-- 搜索栏 -->
      <div class="search-section">
        <el-input 
          v-model="searchQuery"
          placeholder="搜索书籍、书单、用户..."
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
      <el-tabs v-model="activeName">
        <el-tab-pane label="首页" name="first">
          <el-scrollbar class="scrollbar" height="500px">
            <section class="recommended-books">
              <h2>书籍推荐</h2>
              <el-carousel :interval="5000" height="170px" indicator-position="outside" type="card" @change="handleCarouselChange" v-loading="recommendedLoading">
                <el-carousel-item @click="handleItemClick(index, book.id)" v-for="(book, index) in recommendedBooks" :key="book.id" style="background-color: #eee;">
                  <div class="carousel-item">
                    <el-image :src="book.cover_url" :alt="book.title" class="book-cover">
                      <template #error>
                        <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #ddd;">
                          <span style="color: #999; text-align: center;">{{ book.title }}</span>
                        </div>
                      </template>
                    </el-image>
                    <div class="book-info">
                      <h3>{{ book.title }}</h3>
                      <p>{{ book.author && Array.isArray(book.author) ? book.author.join(', ') : book.author }}</p>
                      <el-rate :model-value="book.rating_avg/2" disabled show-score score-template="{value}" />
                      <p class="recommend-reason">{{ book.recommendation_reason }}</p>
                    </div>
                  </div>
                </el-carousel-item>
              </el-carousel>
            </section>
            <!-- 同频书友推荐 -->
            <section class="similar-users">
              <h2>同频书友</h2>
              <div v-if="userStore.userInfo" class="users-grid" v-loading="similarLoading">
                <el-popover
                  v-for="user in similarUsers" 
                  :key="user.user_id"
                  placement="top"
                  width=""
                  trigger="hover"
                  >
                  <template #default>
                    <div v-for="reason in user.recommendation_reasons" :key="reason">
                      {{ reason.description }}
                    </div>
                  </template>
                  <template #reference>
                    <div  
                      class="user-card"
                      @click="goToUserProfile(user.user_id)"
                    >
                      <el-avatar :src="user.avatar_url?user.avatar_url:defaultAvatar" :size="60" />
                      <div class="user-details">
                        <h4>{{ user.nickname || user.username }}</h4>
                        <p class="similarity">相似度 {{ user.similarity_score*100 }}%</p>
                        <div class="common-interests" v-if="user.common_tags.length > 0">
                          <el-tag 
                            v-for="tag in user.common_tags.slice(0, 3)" 
                            :key="tag" 
                            size="small" 
                            type="warning"
                            class="tag"
                          >
                            {{ tag }}
                          </el-tag>
                        </div>
                      </div>
                    </div>
                  </template>
                </el-popover>
              </div>
              <div v-else class="no-recommendations">
                <p>请登录以获取同频书友推荐</p>
              </div>
            </section>
          </el-scrollbar>
        </el-tab-pane>
        <el-tab-pane label="发现" name="second">
          <el-scrollbar v-loading="findLoading" ref="scrollbarRef" class="scrollbar" height="500px" @end-reached="loadMore" @scroll="scroll">
            <ActivityTimeLine :activities="activities" />
            <div v-if="loadingMore" class="loading-more" v-loading="loadMore">
            </div>
          </el-scrollbar>
        </el-tab-pane>
        <!-- 在el-tab-pane标签内，替换原来的关注动态内容 -->
        <el-tab-pane label="关注动态" name="third" v-if="userStore.userInfo">
          <div class="following-layout">
            <!-- 关注用户列表 - 现在在左侧 -->
            <el-scrollbar class="following-users-container">
              <div class="following-users">
                <!-- 全部动态选项 -->
                <div 
                  :class="['user-item', { active: selectedUserId === null }]"
                  @click="selectAllDynamics"
                >
                  <el-avatar :size="50" icon="UserFilled" />
                  <span class="username">全部动态</span>
                </div>
                <div 
                  v-for="user in followingUsers" 
                  :key="user.user.id"
                  :class="['user-item', { active: selectedUserId === user.user.id }]"
                  @click="selectUser(user.user.id, user.user.nickname || user.user.username)"
                >
                  <el-avatar :src="user.user.avatar_url || defaultAvatar" :size="50" />
                  <span class="username">{{ user.user.nickname || user.user.username }}</span>
                </div>
                
              </div>
            </el-scrollbar>

            <!-- 关注用户动态内容 - 现在在右侧 -->
            <el-scrollbar 
              ref="followingScrollbarRef" 
              class="scrollbar" 
              height="500px"
              @scroll="handleFollowingScroll"
            >
              <div v-if="selectedUserId !== null && selectedUserName">
                <h3 class="user-activity-title">{{ selectedUserName }}的动态</h3>
              </div>
              <ActivityTimeLine 
                :activities="followingActivities" 
                :show-user-info="selectedUserId === null"
              />
              
              <!-- 加载更多提示 -->
              <div v-if="followingLoadingMore" class="loading-more">
                <el-spinner size="24px" />
                <span>加载中...</span>
              </div>
              
              <!-- 没有更多数据提示 -->
              <div v-if="followingNoMoreData && !followingLoadingMore && followingActivities.length > 0" class="no-more">
                已经到底啦~
              </div>
              
              <!-- 空状态 -->
              <div v-if="followingActivities.length === 0 && !followingLoadingMore" class="empty-state">
                <el-empty description="暂无动态" />
              </div>
            </el-scrollbar>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Search } from '@element-plus/icons-vue';
import { useUserStore } from '@/stores/user';
import Head from '@/components/Head.vue';
import ActivityTimeLine from '@/components/ActivityTimeLine.vue';
import { socialApi, bookListApi, bookApi, recommendApi } from '@/utils/requests';

const userStore = useUserStore();

interface Activity {
  id: number;
  action_type: string;
  timestamp: string;
  target: any;
  target_id: number;
  user?: User; // 可选的用户信息
}

interface User {
  id: number;
  username: string;
  nickname: string;
  avatar_url: string | null;
}

interface FollowingUser {
  user: User;
  [key: string]: any;
}

// 路由
const router = useRouter();

// 搜索相关
const searchTypeValue = ref('')
const searchQuery = ref('');
const searchType = [
  {
    value:'book',
    label:'书籍',
    children:[
      {
        value:'book-isbn',
        label:'书籍-ISBN',
      },
      {
        value:'book-author',
        label:'书籍-作者',
      },
      {
        value:'book-tag',
        label:'书籍-标签',
      },
      {
        value:'book-publisher',
        label:'书籍-出版社',
      }
    ]
  },
  {
    value:'user',
    label:'用户',
  },
  {
    value:'book-list',
    label:'书单',
  },
]

const activeName = ref('first');

// 推荐书籍
const recommendedBooks = ref();
const recommendedLoading = ref(true);

// 同频书友
const similarUsers = ref();
const similarLoading = ref(true);

const findLoading = ref(true);

// 发现动态相关
const activities = ref();
const activityPage = ref(1);
const activityLimit = ref(3);
const activityTotal = ref(0);

// 关注动态相关
const followingUsers = ref<FollowingUser[]>([]);
const followingActivities = ref<Activity[]>([]);
const selectedUserId = ref<number | null>(null);
const selectedUserName = ref<string | null>(null); // 添加用户名显示
const followingLoadingMore = ref(false);
const followingNoMoreData = ref(false);
const followingCurrentPage = ref(1);
const followingPageSize = ref(10);
const followingTotal = ref(0);

// 热门书单
const popularBookLists = ref();

// 记录当前激活的索引
const currentActiveIndex = ref(0);

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

const loadingMore = ref(false);

// 滚动条引用
const scrollbarRef = ref();
const followingScrollbarRef = ref();

// 冷启动相关
const showTagSelectionDialog = ref(false);
const selectedTagsForColdStart = ref<string[]>([]);
const coldStartProcessing = ref(false);

// 定义系统标签分类
const literatureTags = [
  '小说', '散文', '诗歌', '戏剧', '传记', '回忆录', '历史',
  '哲学', '心理学', '社会学', '政治学', '经济学', '法律'
];

const techTags = [
  '计算机', '编程', '互联网', '人工智能', '机器学习', '数据科学',
  '数学', '物理', '化学', '生物', '医学'
];

const lifeTags = [
  '旅行', '美食', '健康', '育儿', '家居', '时尚', '运动'
];

const artTags = [
  '艺术', '绘画', '音乐', '电影', '摄影', '设计', '建筑'
];

const educationTags = [
  '教育', '教材', '考试', '学习方法', '语言学习', '职业技能'
];

const regionTags = [
  '中国文学', '外国文学', '美国文学', '英国文学', '日本文学', 
  '法国文学', '德国文学', '俄国文学', '拉美文学'
];

const genreTags = [
  '科幻小说', '奇幻小说', '推理小说', '悬疑小说', '爱情小说',
  '武侠小说', '历史小说', '军事小说', '职场小说'
];

const generalTags = [
  '经典', '畅销书', '获奖作品', '入门', '进阶', '专业', '通俗',
  '学术', '科普', '工具书', '参考书', '儿童', '青少年', '成人'
];

// 检查用户是否有兴趣向量
const checkUserInterestVector = async () => {
  try {
    const response = await recommendApi.checkUserInterestVector();
    if (response.code === 200) {
      const hasInterestVector = response.data.has_interest_vector;
      if (!hasInterestVector) {
        // 如果用户没有兴趣向量，显示标签选择对话框
        showTagSelectionDialog.value = true;
      } else {
        // 如果有，则继续加载推荐内容
        await loadRecommendedBooks();
        await loadSimilarUsers();
      }
    }else if (response.code === 401) {
      // 用户未登录，直接加载推荐内容（热门书籍）
      await loadRecommendedBooks();
    }
  } catch (error) {
    console.error('检查用户兴趣向量失败:', error);
    // 出错时也尝试加载推荐内容
    await loadRecommendedBooks();
    await loadSimilarUsers();
  }
};

// 冷启动处理
const submitColdStart = async () => {
  if (selectedTagsForColdStart.value.length < 3) {
    ElMessage.warning('请选择至少3个标签');
    return;
  }
  
  coldStartProcessing.value = true;
  
  try {
    const response = await recommendApi.coldStartUser({
      tags: selectedTagsForColdStart.value
    });
    
    if (response.code === 200) {
      ElMessage.success('兴趣标签设置成功！');
      showTagSelectionDialog.value = false;
      
      // 重新加载推荐内容
      await loadRecommendedBooks();
      await loadSimilarUsers();
    } else {
      ElMessage.error(response.message || '设置失败');
    }
  } catch (error) {
    console.error('冷启动失败:', error);
    ElMessage.error('设置失败，请稍后再试');
  } finally {
    coldStartProcessing.value = false;
  }
};

// 跳过冷启动
const skipColdStart = async () => {
  try {
    // 简单确认提示
    await ElMessageBox.confirm(
      '确定要跳过标签选择吗？这可能会影响推荐准确性。',
      '提示',
      {
        confirmButtonText: '仍然跳过',
        cancelButtonText: '取消',
        type: 'warning',
      }
    );
    
    showTagSelectionDialog.value = false;
    
    // 仍尝试加载推荐内容
    await loadRecommendedBooks();
    await loadSimilarUsers();
  } catch {
    // 用户取消操作
  }
};

// 处理轮播图变化事件
const handleCarouselChange = (currentIndex: number) => {
  currentActiveIndex.value = currentIndex;
};

// 处理点击事件，只有当前激活的项目才跳转
const handleItemClick = (itemIndex: string | number, bookId: number) => {
  if (itemIndex === currentActiveIndex.value) {
    toBookPage(bookId);
  }
};

// 搜索功能
const performSearch = () => {
  if (!searchQuery.value.trim()) return;
  
  switch(searchTypeValue.value) {
    case 'book':
      router.push({ name: 'SearchBooks', query: { q: searchQuery.value, type: 'all' } });
      break;
    case 'book-isbn':
      router.push({ name: 'SearchBooks', query: { isbn: searchQuery.value, type: 'isbn' } });
      break;
    case 'book-author':
      router.push({ name: 'SearchBooks', query: { q: searchQuery.value, author: searchQuery.value, type: 'all' } });
      break;
    case 'book-tag':
      router.push({ name: 'SearchBooks', query: { q: searchQuery.value, tag: searchQuery.value, type: 'all' } });
      break;
    case 'book-publisher':
      router.push({ name: 'SearchBooks', query: { q: searchQuery.value, publisher: searchQuery.value, type: 'all' } });
      break;
    case 'book-list':
      router.push({ name: 'SearchBookLists', query: { q: searchQuery.value } });
      break;
    case 'user':
      router.push({ name: 'SearchUsers', query: { q: searchQuery.value } });
      break;
    default:
      ElMessage.warning('请选择搜索类型');
  }
};

// 加载个性化推荐书籍
const loadRecommendedBooks = async () => {
  try {
    const response = await recommendApi.getBookRecommendations({ limit: 5 });
    if (response.code === 200) {
      recommendedBooks.value = response.data;
      recommendedLoading.value = false;
    }else if (response.code === 401) {
      // 用户未登录，回退到热门书籍
      const fallbackResponse = await bookApi.searchBooks({ sort: 'popular', limit: 5 });
      if (fallbackResponse.code === 200) {
        recommendedBooks.value = fallbackResponse.data;
        recommendedLoading.value = false;
      }
    }
  } catch (error) {
    console.error('加载推荐书籍失败:', error);
    // 如果推荐接口失败，回退到热门书籍
    const fallbackResponse = await bookApi.searchBooks({ sort: 'popular', limit: 5 });
    if (fallbackResponse.code === 200) {
      recommendedBooks.value = fallbackResponse.data;
      recommendedLoading.value = false;
    }
  }
};

// 加载同频书友
const loadSimilarUsers = async () => {
  try {
    const response = await recommendApi.getFriendRecommendations({ limit: 8 });
    if (response.code === 200) {
      similarUsers.value = response.data;
      similarLoading.value = false;
    }
  } catch (error) {
    console.error('加载同频书友失败:', error);
    similarLoading.value = false;
  }
};

// 加载发现动态
const loadActivities = async (page = 1) => {
  try {
    const params = {
      page: page,
      limit: activityLimit.value,
    };
    
    let response = await socialApi.getUserFeed(params)
    
    if (response.code === 200) {
      activities.value = response.data.data;
      activityPage.value = 1
      console.log(activities.value)
      activityTotal.value = response.data.pagination?.total || 0; 
      findLoading.value = false;
    }
  } catch (error) {
    console.error('加载动态失败:', error);
  }
};

const scroll = (params: any) => {
  // Element Plus scrollbar 的 @scroll 事件参数格式可能不是 {scrollTop, scrollHeight, clientHeight}
  // 我们需要获取实际的滚动容器
  nextTick(() => {
    const scrollbarInstance = scrollbarRef.value;
    if (!scrollbarInstance) return;
    
    // 获取滚动容器元素
    const wrapRef = scrollbarInstance.$refs.wrapRef || scrollbarInstance.$refs.wrap;
    if (!wrapRef) return;
    
    const scrollHeight = wrapRef.scrollHeight;
    const scrollTop = wrapRef.scrollTop;
    const clientHeight = wrapRef.clientHeight;
    
    console.log(`scrollHeight: ${scrollHeight}, scrollTop: ${scrollTop}, clientHeight: ${clientHeight}`);
    
    // 检查值是否有效
    if ([scrollHeight, scrollTop, clientHeight].some(val => !val || isNaN(val))) {
      console.warn('Invalid scroll values:', { scrollHeight, scrollTop, clientHeight });
      return;
    }
    
    // 计算是否接近底部（距离底部50px内就算到底部）
    const threshold = 50;
    const distanceToBottom = scrollHeight - scrollTop - clientHeight;
    console.log(`Distance to bottom: ${distanceToBottom}`);
    
    if (distanceToBottom <= threshold && !loadingMore.value) {
      loadMore();
    }
  });
};

// 加载更多发现动态
const loadMore = async() => {
  // 如果正在加载或者已经加载完所有数据，则返回
  if (loadingMore.value) return;
  
  try {
    loadingMore.value = true;
    
    const params = {
      page: activityPage.value + 1,
      limit: activityLimit.value,
    };
    
    let response = await socialApi.getUserFeed(params)
    
    if (response.code === 200) {
      // 检查是否有新数据
      if (response.data.data && response.data.data.length > 0) {
        // 使用展开运算符追加数据
        activities.value = [...activities.value, ...response.data.data];
        activityPage.value += 1;
        
        // 如果返回的数据少于请求的数量，说明已经加载完了
        if (response.data.data.length < activityLimit.value) {
          console.log('已加载完所有数据');
        }
      } else {
        console.log('没有更多数据了');
      }
    }
  } catch (error) {
    console.error('加载动态失败:', error);
    ElMessage.error('加载更多数据失败');
  } finally {
    loadingMore.value = false;
  }
}

// 加载关注用户列表
const loadFollowingUsers = async () => {
  try {
    const response = await socialApi.getFollowingList();
    if (response.code === 200) {
      followingUsers.value = response.data.data;
    } else {
      console.error('获取关注用户列表失败:', response.message);
    }
  } catch (error) {
    console.error('获取关注用户列表失败:', error);
  }
};

// 加载关注动态
const loadFollowingActivities = async (reset = false) => {
  if (reset) {
    followingCurrentPage.value = 1;
    followingNoMoreData.value = false;
  }

  if (followingNoMoreData.value) return;

  followingLoadingMore.value = true;

  try {
    // 根据是否选择特定用户决定调用哪个API
    let response;
    if (selectedUserId.value !== null) {
      // 获取特定用户的动态
      response = await socialApi.getUserActivities(selectedUserId.value, {
        page: followingCurrentPage.value,
        limit: followingPageSize.value
      });
    } else {
      // 获取所有关注用户的动态
      const params = {
        page: followingCurrentPage.value,
        limit: followingPageSize.value,
      };
      response = await socialApi.getFollowingFeed(params);
    }

    if (response.code === 200) {
      if (reset) {
        followingActivities.value = response.data.data;
      } else {
        followingActivities.value = [...followingActivities.value, ...response.data.data];
      }
      
      followingTotal.value = response.data.pagination?.total || 0;
      followingNoMoreData.value = followingActivities.value.length >= followingTotal.value;
    } else {
      ElMessage.error(response.message || '获取动态失败');
    }
  } catch (error) {
    console.error('获取关注动态失败:', error);
    ElMessage.error('获取关注动态失败');
  } finally {
    followingLoadingMore.value = false;
  }
};

// 选择特定用户
const selectUser = (userId: number, userName: string) => {
  selectedUserId.value = userId;
  selectedUserName.value = userName;
  followingCurrentPage.value = 1;
  loadFollowingActivities(true);
};

// 选择查看全部动态
const selectAllDynamics = () => {
  selectedUserId.value = null;
  selectedUserName.value = null;
  followingCurrentPage.value = 1;
  loadFollowingActivities(true);
};

// 滚动处理（实现无限滚动）
const handleFollowingScroll = (params: any) => {
  if (followingLoadingMore.value || followingNoMoreData.value) return;

  // 获取滚动容器的实际DOM元素
  const scrollbarInstance = followingScrollbarRef.value;
  if (!scrollbarInstance) return;

  // 尝试获取滚动容器
  const wrapRef = scrollbarInstance.$refs.wrapRef || scrollbarInstance.$refs.wrap;
  if (!wrapRef) return;

  const { scrollTop, scrollHeight, clientHeight } = wrapRef;

  // 检查是否滚动到底部（预留50px触发加载）
  const threshold = 50;
  if (scrollTop + clientHeight >= scrollHeight - threshold) {
    loadMoreFollowingActivities();
  }
};

// 加载更多关注动态
const loadMoreFollowingActivities = async () => {
  if (followingLoadingMore.value || followingNoMoreData.value) return;

  followingCurrentPage.value++;
  await loadFollowingActivities();
};

// 加载热门书单
const loadPopularBookLists = async () => {
  try {
    const response = await bookListApi.getPublicBookLists({ 
      sort: 'popular', 
      limit: 6 
    });
    if (response.code === 200) {
      popularBookLists.value = response.data.book_lists;
    }
  } catch (error) {
    console.error('加载热门书单失败:', error);
  }
};

// 获取动态动作文本
const getActivityActionText = (actionType: string) => {
  const actions: Record<string, string> = {
    'write_review': '发布了书评',
    'create_book_list': '创建了书单',
    'finish_book': '读完了一本书'
  };
  return actions[actionType] || '';
};

// 时间格式化
const formatTime = (timeString: string) => {
  const date = new Date(timeString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  
  if (diffMins < 1) return '刚刚';
  if (diffMins < 60) return `${diffMins}分钟前`;
  
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}小时前`;
  
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 30) return `${diffDays}天前`;
  
  return date.toLocaleDateString();
};

// 跳转到书单详情
const goToBookListDetail = (id: number) => {
  router.push({ name: 'BookListDetail', params: { id } });
};

// 跳转到书籍详情
const toBookPage = (id: number) => {
  router.push({ name: 'Book', params: { id } });
};

// 跳转到用户资料页面
const goToUserProfile = (id: number) => {
  router.push({ name: 'UserProfile', params: { id } });
};

// 监听tab切换
watch(activeName, async (newVal) => {
  if (newVal === 'third') {
    // 切换到关注动态标签时，加载关注用户和动态
    if (followingUsers.value.length === 0) {
      await loadFollowingUsers();
    }
    if (followingActivities.value.length === 0) {
      await loadFollowingActivities();
    }
  }
});

// 页面初始化
onMounted(async () => {
  await checkUserInterestVector();
  await loadActivities();
  await loadPopularBookLists();
});
</script>

<style scoped>
.dialog-description {
  margin-bottom: 20px;
  color: #666;
  line-height: 1.6;
}

.no-recommendations {
  height: 200px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.tag-selection-container {
  max-height: 400px;
  overflow-y: auto;
  padding: 10px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  background-color: #fafafa;
}

.tag-category {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px dashed #ebeef5;
}

.tag-category h4 {
  margin: 0 0 10px 0;
  font-size: 16px;
  color: #303133;
}

.tag-item {
  display: inline-block;
  margin: 5px 10px 5px 0;
  width: 120px;
}

.loading-more {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
}

.scrollbar {
  padding-right: 10px;
  flex:1;
}

.content-area {
  display: grid;
  gap: 30px;
}

.recommended-books {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.carousel-item {
  display: flex;
  align-items: center;
  padding: 20px;
}

.book-cover {
  width: 80px;
  height: 120px;
  object-fit: cover;
  border-radius: 4px;
  margin-right: 20px;
}

.book-info h3 {
  margin: 0 0 5px;
  font-size: 18px;
}

.recommend-reason {
  font-size: 12px;
  color: #999;
  margin-top: 5px;
  font-style: italic;
}

.similar-users {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.users-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 20px;
  min-height: 200px;
}

.user-card {
  display: flex;
  align-items: center;
  padding: 15px;
  border: 1px solid #eee;
  border-radius: 8px;
  cursor: pointer;
  transition: transform 0.3s, box-shadow 0.3s;
}

.user-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
}

.user-details {
  margin-left: 15px;
  flex: 1;
}

.user-details h4 {
  margin: 0 0 5px;
  font-size: 16px;
}

.similarity {
  font-size: 12px;
  color: #666;
  margin: 5px 0;
}

.common-interests {
  margin-top: 8px;
}

.tag {
  margin-right: 5px;
  margin-bottom: 5px;
}

.activity-feed {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.feed-tabs {
  margin-bottom: 20px;
}

.activity-card {
  border-bottom: 1px solid #eee;
  padding: 15px 0;
}

.activity-card:last-child {
  border-bottom: none;
}

.activity-header {
  display: flex;
  align-items: center;
  margin-bottom: 10px;
}

.user-info {
  flex: 1;
  margin-left: 10px;
}

.action {
  color: #666;
}

.time {
  color: #999;
  font-size: 12px;
}

.activity-content h4 {
  margin: 0 0 5px;
  font-size: 16px;
}

.stats {
  margin-top: 5px;
}

.no-data {
  text-align: center;
  color: #999;
  padding: 20px;
}

.pagination {
  text-align: center;
  margin-top: 20px;
}

.popular-booklists {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.booklist-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.booklist-card {
  border: 1px solid #eee;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.3s, box-shadow 0.3s;
}

.booklist-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
}

.booklist-cover {
  width: 100%;
  height: 160px;
  object-fit: cover;
}

.booklist-info {
  padding: 15px;
}

.description {
  color: #666;
  font-size: 14px;
  line-height: 1.4;
  margin: 10px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.meta {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #999;
}

/* 关注用户样式 */
/* 修改关注用户容器样式 */
.following-users-container {
  background: #fff;
  border-radius: 8px;
  padding: 15px 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  margin-right: 15px; /* 改为右边距 */
  margin-bottom: 0; /* 移除底部边距 */
  min-width: 120px; /* 设置最小宽度 */
  white-space: normal; /* 允许换行 */
  height: 500px; /* 设置固定高度与右侧动态区域匹配 */
}

.following-users {
  display: flex;
  flex-direction: column; /* 改为垂直排列 */
  gap: 15px; /* 垂直间距 */
  padding: 5px 0;
  align-items: flex-start; /* 居中对齐 */
  margin-left: 10px;
}

.user-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 10px 5px; /* 调整内边距 */
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  min-width: 80px; /* 调整最小宽度 */
  /* width: 100%; 占满父容器宽度 */
}

.user-item:hover {
  background-color: #f5f5f5;
}

.user-item.active {
  background-color: #e6f7ff;
  border: 1px solid #1890ff;
}

.username {
  margin-top: 2px;
  font-size: 12px;
  text-align: center;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.following-layout {
  display: flex;
  height: 500px; /* 与原来滚动条的高度一致 */
  gap: 15px;
}

.no-more {
  text-align: center;
  padding: 20px;
  color: #999;
  font-size: 14px;
}

.empty-state {
  padding: 40px 0;
}

.user-activity-title {
  padding: 0 20px 10px;
  margin: 0;
  border-bottom: 1px solid #eee;
}
</style>