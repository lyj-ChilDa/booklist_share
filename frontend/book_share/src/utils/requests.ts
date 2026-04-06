// src/utils/request.ts
import { API_CONFIG } from './apiConfig';
import { ElMessage } from 'element-plus';
import { useUserStore } from '@/stores/user';
import router from '@/router'; // 导入路由器实例

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  headers?: Record<string, string>;
  body?: any;
  noAuth?: boolean; // 是否不需要认证
}

class ApiRequest {
  private readonly baseUrl: string;

  constructor() {
    this.baseUrl = API_CONFIG.BASE_URL;
  }

  // 通用请求方法
  async request(url: string, options: RequestOptions = {}) {
    const { method = 'GET', headers = {}, body, noAuth = false } = options;
    
    // 构建请求头
    const requestHeaders: Record<string, string> = {
      ...headers
    };

    // 如果不是认证请求，且用户已登录，则添加认证头
    if (!noAuth) {
      const userStore = useUserStore();
      if (userStore.token) {
        requestHeaders['Authorization'] = `Bearer ${userStore.token}`;
      }
    }
    let config: RequestInit = {
      method,
      headers: requestHeaders,
    };

    // 如果有请求体数据，添加到请求配置中
    if (body && (method === 'POST' || method === 'PUT' || method === 'DELETE')) {
      if (body instanceof FormData) {
        // 对于FormData，不设置Content-Type，让浏览器自动设置
        config.body = body;
      } else if (typeof body === 'object') {
        // 对于普通对象，设置Content-Type为application/json
        if (!requestHeaders['Content-Type'] && !requestHeaders['content-type']) {
          requestHeaders['Content-Type'] = 'application/json';
        }
        config.body = JSON.stringify(body);
      } else {
        config.body = body;
      }
    }

    try {
      const response = await fetch(url, config);
      
      // 检查HTTP状态码，如果是401则跳转到登录页面
      if (response.status === 401) {
        // 清除用户信息
        const userStore = useUserStore();
        userStore.clearUser();
      }
      //   // 提示用户并跳转到登录页面
      //   ElMessage.error('登录已过期，请重新登录');
        
      //   // 跳转到登录页面
      //   router.push({ name: 'Login' });
        
      //   throw new Error('Unauthorized');
      // }
      
      // 不仅检查HTTP状态码，还要解析响应内容
      const result = await response.json();
      
      // 检查业务状态码
      if (result.code && (result.code < 200 || result.code >= 300)) {
        // 这是业务层面的错误，不是网络错误
        // 返回结果，让调用方处理
        return result;
      }
      
      // HTTP状态码异常但业务码正常的情况
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      return result;
    } catch (error: any) {
      console.error('API request failed:', error);
      
      // 根据错误类型给出不同提示
      if (error.name === 'TypeError') {
        ElMessage.error('网络连接失败，请检查网络');
      } else {
        // 如果是401错误已经在上面处理了，这里不会重复处理
        if (error.message !== 'Unauthorized') {
          ElMessage.error(error.message || '请求失败');
        }
      }
      
      throw error;
    }
  }

  // GET 请求
  get(endpoint: string, params?: Record<string, any>) {
    let url = `${this.baseUrl}${endpoint}`;
    
    if (params) {
      const searchParams = new URLSearchParams(params);
      url += `?${searchParams.toString()}`;
    }
    
    return this.request(url, { method: 'GET'});
  }

  // POST 请求
  post(endpoint: string, data: any, noAuth: boolean = false) {
    let url = `${this.baseUrl}${endpoint}`;
    return this.request(url, { 
      method: 'POST', 
      body: data,
      noAuth
    });
  }

  // PUT 请求
  put(endpoint: string, data: any) {
    let url = `${this.baseUrl}${endpoint}`;
    return this.request(url, { 
      method: 'PUT', 
      body: data 
    });
  }

  // DELETE 请求
  delete(endpoint: string) {
    let url = `${this.baseUrl}${endpoint}`;
    return this.request(url, { method: 'DELETE' });
  }
}

// 创建 API 实例
const apiClient = new ApiRequest();

export default apiClient;

// API 接口定义
export const authApi = {
  // 登录
  login: (credentials: { username: string; password: string }) => 
    apiClient.post('/auth/login', credentials, true), // 登录不需要认证
  
  // 注册
  register: (userData: { username: string; email: string; password: string }) => 
    apiClient.post('/auth/register', userData, true),
  
  // 忘记密码
  forgotPassword: (email: string) => 
    apiClient.post('/auth/forgot-password', { email }, true),
  
  // 重置密码
  resetPassword: (data: { token: string; new_password: string }) => 
    apiClient.post('/auth/reset-password', data, true),
  
  // 发送验证邮件
  sendVerificationEmail: () => 
    apiClient.post('/auth/verify-email/send', {}),
  
  // 修改密码
  changePassword: (data: { current_password: string; new_password: string }) => 
    apiClient.put('/auth/password', data),

  //验证token
  validateToken: () => 
    apiClient.get('/auth/token/validate'),
};
export const userapi = {
  // 获取用户资料
  getProfile: () => apiClient.get('/user/profile'),

  // 更新用户资料
  updateProfile: (data: { nickname?: string; bio?: string; hide_activity?: boolean }) => 
    apiClient.put('/user/profile', data),

  // 上传头像
  uploadAvatar: (formData: FormData) => 
    apiClient.post('/user/avatar', formData, false),

  // 删除账户
  deleteAccount: () => 
    apiClient.delete('/user'),

  // 获取用户公开信息
  getUserPublicInfo: (userId: number) => 
    apiClient.get(`/users/${userId}`),

  // 搜索用户
  searchUsers: (query: string) => 
    apiClient.get('/users/search', { q: query })
};
export const bookListApi = {
  // 获取公开书单
  getPublicBookLists: (params?: { 
    page?: number; 
    limit?: number; 
    q?: string;           // 搜索关键词
    user_id?: number;     // 筛选特定用户
    sort?: 'latest' | 'popular' | 'likes';  // 排序方式
  }) => 
    apiClient.get('/book-lists', params),

  // 获取用户的书单
  getUserBookLists: (params?: { page?: number; limit?: number; is_public?: boolean }) => 
    apiClient.get('/user/book-lists', params),

  // 获取用户收藏的书单
  getUserCollectedBookLists: (params?: { page?: number; limit?: number }) => 
    apiClient.get('/user/collected-book-lists', params),

  // 创建书单
  createBookList: (data: FormData) => 
    apiClient.post('/book-lists', data),

  // 获取书单详情
  getBookListDetail: (bookListId: number) => 
    apiClient.get(`/book-lists/${bookListId}`),

  // 更新书单
  updateBookList: (bookListId: number, data: FormData) => 
    apiClient.post(`/book-lists/${bookListId}`, data),

  // 删除书单
  deleteBookList: (bookListId: number) => 
    apiClient.delete(`/book-lists/${bookListId}`),

  // 获取书单中的书籍
  getBookListBooks: (bookListId: number) => 
    apiClient.get(`/book-lists/${bookListId}/books`),

  // 向书单添加书籍
  addBookToList: (bookListId: number, data: { book_id: number; position?: number }) => 
    apiClient.post(`/book-lists/${bookListId}/books`, data),

  // 从书单中移除书籍
  removeBookFromList: (bookListId: number, itemId: number) => 
    apiClient.delete(`/book-lists/${bookListId}/books/${itemId}`),

  // 调整书单中书籍顺序
  reorderBookInList: (bookListId: number, itemId: number, data: { position: number }) => 
    apiClient.put(`/book-lists/${bookListId}/books/${itemId}/reorder`, data),

  // 点赞书单
  likeBookList: (bookListId: number) => 
    apiClient.post(`/book-lists/${bookListId}/like`, {}),

  // 取消点赞书单
  unlikeBookList: (bookListId: number) => 
    apiClient.delete(`/book-lists/${bookListId}/like`),

  // 收藏书单
  collectBookList: (bookListId: number) => 
    apiClient.post(`/book-lists/${bookListId}/collect`, {}),

  // 取消收藏书单
  uncollectBookList: (bookListId: number) => 
    apiClient.delete(`/book-lists/${bookListId}/collect`),

  // 检查是否收藏书单
  checkcollection: (bookListId : number) =>
    apiClient.get(`/book-lists/${bookListId}/check-collection`),

  //搜索书籍
  searchBooks: (params: { q: string; page?: number; limit?: number }) => 
    apiClient.get('/books', params),
  // 搜索书单
  searchBookLists: (params: { 
    q: string; 
    page?: number; 
    limit?: number 
  }) => apiClient.get('/book-lists/search', params)
};


export const socialApi = {
  // 关注用户
  followUser: (userId: number) => 
    apiClient.post(`/users/${userId}/follow`, {}),
  // 取消关注用户
  unfollowUser: (userId: number) => 
    apiClient.delete(`/users/${userId}/follow`),
  // 检查关注状态
  checkFollowStatus: (userId: number) => 
    apiClient.get(`/users/${userId}/follow/check`),
  // 获取我的关注列表
  getFollowingList: (params?: { page?: number; limit?: number }) => 
    apiClient.get('/user/following', params),
  // 获取动态消息流
  getUserFeed: (params?: {
    page?: number;
    limit?: number
  }) => 
    apiClient.get('/user/feed', params),
  // 获取用户公开动态
  getUserActivities: (userId: number, params?: { 
    type?: 'review' | 'comment' | 'book_list' | 'finish_book';
    page?: number; 
    limit?: number 
  }) => 
    apiClient.get(`/users/${userId}/activities`, params),
  // 只看关注用户的动态
  getFollowingFeed: (params?: { 
    type?: 'review' | 'comment' | 'book_list' | 'finish_book';
    page?: number; 
    limit?: number 
  }) => 
    apiClient.get('/user/feed/following', params),
};
export const bookApi = {
  // 搜索书籍
  searchBooks: (params: { 
    q?: string; 
    tag?: string; 
    author?: string; 
    publisher?: string; 
    sort?: 'rating' | 'created_at' | 'popular';
    page?: number; 
    limit?: number 
  }) => apiClient.get('/books', params),

  // 获取书籍详情
  getBookDetail: (bookId: number) => apiClient.get(`/books/${bookId}`),

  // 通过ISBN获取书籍信息
  getBookByIsbn: (isbn: string) => apiClient.get(`/books/isbn/${isbn}`),

  // 获取书籍标签
  getBookTags: (bookId: number) => apiClient.get(`/books/${bookId}/tags`),

  // 为书籍添加标签
  addBookTag: (bookId: number, tagName: string) => 
    apiClient.post(`/books/${bookId}/tags`, { tag_name: tagName }),

  // 删除书籍标签
  deleteBookTag: (bookId: number, tagId: number) => 
    apiClient.delete(`/books/${bookId}/tags/${tagId}`),

  // 搜索标签
  searchTags: (params: { q?: string; page?: number; limit?: number }) => 
    apiClient.get('/tags', params),
  // 获取阅读清单
  getReadingList: (params?: { 
    status?: 'want_to_read' | 'reading' | 'read'; 
    page?: number; 
    limit?: number;
    sort?: 'updated_at' | 'created_at';
  }) => apiClient.get('/user/books', params),

  // 添加书籍到阅读清单
  addToReadingList: (data: { 
    book_id: number; 
    status?: 'want_to_read' | 'reading' | 'read';
    start_date?: string;
    finish_date?: string;
  }) => apiClient.post('/user/books', data),

  // 获取阅读详情
  getReadingDetail: (relationId: number) => apiClient.get(`/user/books/${relationId}`),

  // 更新阅读状态
  updateReadingStatus: (relationId: number, data: { 
    status?: 'want_to_read' | 'reading' | 'read';
    start_date?: string;
    finish_date?: string;
  }) => apiClient.put(`/user/books/${relationId}`, data), 

  // 从阅读清单移除
  removeFromReadingList: (relationId: number) => apiClient.delete(`/user/books/${relationId}`),

  // 为已读书籍评分
  rateBook: (relationId: number, rating: number) => 
    apiClient.put(`/user/books/${relationId}/rating`, { rating }),

  // 获取阅读时间线
  getReadingTimeline: (params?: { 
    year?: number; 
    month?: number; 
    page?: number; 
    limit?: number 
  }) => apiClient.get('/user/books/timeline', params),

  // 获取阅读统计
  getReadingStats: (params?: { year?: number }) => 
    apiClient.get('/user/books/stats', params),
};
export const reviewApi = {
  // 发布书评
  createReview: (data: { 
    book_id: number; 
    content: string; 
    title?: string; 
    is_spoiler?: boolean; 
    is_public?: boolean 
  }) => apiClient.post('/reviews', data),

  // 获取我的书评列表
  getMyReviews: (params?: { 
    is_public?: boolean; 
    book_id?: number; 
    page?: number; 
    limit?: number 
  }) => apiClient.get('/user/reviews', params),

  // 获取书评详情
  getReviewDetail: (reviewId: number) => apiClient.get(`/reviews/${reviewId}`),

  // 修改书评
  updateReview: (reviewId: number, data: { 
    title?: string; 
    content?: string; 
    is_spoiler?: boolean; 
    is_public?: boolean 
  }) => apiClient.put(`/reviews/${reviewId}`, data),

  // 删除书评
  deleteReview: (reviewId: number) => apiClient.delete(`/reviews/${reviewId}`),

  // 获取书籍的书评列表
  getBookReviews: (bookId: number, params?: { 
    sort?: 'latest' | 'popular' | 'rating'; 
    has_spoiler?: boolean; 
    page?: number; 
    limit?: number 
  }) => apiClient.get(`/books/${bookId}/reviews`, params),

  // 获取用户书评列表
  getUserReviews: (userId: number, params?: { 
    page?: number; 
    limit?: number 
  }) => apiClient.get(`/users/${userId}/reviews`, params),

  // 点赞书评
  likeReview: (reviewId: number) => apiClient.post(`/reviews/${reviewId}/like`, {}),

  // 取消点赞书评
  unlikeReview: (reviewId: number) => apiClient.delete(`/reviews/${reviewId}/like`),

  // 对书评发表评论
  createComment: (reviewId: number, data: { 
    content: string; 
    parent_id?: number 
  }) => apiClient.post(`/reviews/${reviewId}/comments`, data),

  // 获取书评的评论列表
  getComments: (reviewId: number, params?: { 
    page?: number; 
    limit?: number 
  }) => apiClient.get(`/reviews/${reviewId}/comments`, params),

  // 删除评论
  deleteComment: (commentId: number) => apiClient.delete(`/comments/${commentId}`)
};
export const bookCommentApi = {
  // 对书籍发表评论
  createBookComment: (bookId: number, data: { 
    content: string; 
    parent_id?: number 
  }) => apiClient.post(`/books/${bookId}/comments`, data),

  // 获取书籍的评论列表
  getBookComments: (bookId: number, params?: { 
    page?: number; 
    limit?: number 
  }) => apiClient.get(`/books/${bookId}/comments/list`, params),

  // 删除书籍评论
  deleteBookComment: (commentId: number) => 
    apiClient.delete(`/comments/${commentId}/book`),

  // 点赞书籍评论
  likeBookComment: (commentId: number) => 
    apiClient.post(`/comments/${commentId}/book/like`, {}),

  // 取消点赞书籍评论
  unlikeBookComment: (commentId: number) => 
    apiClient.delete(`/comments/${commentId}/book/like`),
};

// 推荐相关的API接口
export const recommendApi = {
  // 获取书籍推荐
  getBookRecommendations: (params?: { limit?: number }) => 
    apiClient.get('/recommend/books', params),


  // 获取同频书友推荐
  getFriendRecommendations: (params?: { limit?: number }) => 
    apiClient.get('/recommendations/friends', params),

  // 检查用户是否有兴趣向量
  checkUserInterestVector: () => 
    apiClient.get('/recommend/user-interest-check'),

  // 冷启动用户 - 初始化用户兴趣向量
  coldStartUser: (data: { tags: string[] }) => 
    apiClient.post('/recommend/cold-start', data)
};