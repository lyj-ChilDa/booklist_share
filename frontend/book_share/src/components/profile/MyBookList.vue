<template>
  <el-main class="book-list-main">
    <div class="book-list-header">
      <h2 class="section-title">我的书单</h2>
      <el-button type="primary" @click="createNewBookList">创建新书单</el-button>
    </div>

    <!-- 书单选项卡 -->
    <el-tabs v-model="activeTab" class="book-list-tabs">
      <el-tab-pane label="我创建的" name="created">
        <div class="book-list-container">
          <!-- 书单列表 -->
          <div v-for="list in createdBookLists" :key="list.id" class="book-list-card">
            <div class="book-list-info">
              <el-image :src="list.cover_url || 'https://cube.elemecdn.com/e/fd/0fc72a6e8b9bbca930ba42d8a9e3e353.svg'" 
                   alt="书单封面" class="book-list-cover" fit="cover">
                <template #error>
                    <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                        <span style="color: #999;">{{ list.title }}</span>
                    </div>
                </template>
              </el-image>
              <div class="book-list-details">
                <h3 class="book-list-title">{{ list.title }}</h3>
                <p class="book-list-description">{{ list.description }}</p>
                <div class="book-list-meta">
                  <span class="book-count">{{ list.book_count }} 本书</span>
                  <span class="visibility">{{ list.is_public ? '公开' : '私密' }}</span>
                  <span class="create-date">{{ formatDate(list.created_at) }}</span>
                </div>
              </div>
            </div>
            <div class="book-list-actions">
              <el-button size="small" @click="viewBookList(list)">查看</el-button>
              <el-button size="small" @click="editBookListBasic(list)">编辑信息</el-button>
              <el-button size="small" @click="editBookListBooks(list)">编辑书籍</el-button>
              <el-button size="small" type="danger" @click="deleteBookList(list)">删除</el-button>
            </div>
          </div>
          
          <!-- 当没有数据时显示提示 -->
          <div v-if="createdBookLists.length === 0" class="empty-data">
            <p>暂无创建的书单，点击上方按钮创建一个吧！</p>
          </div>
          
          <!-- 分页 -->
          <el-pagination
            v-model:current-page="currentPage"
            :page-size="pageSize"
            :total="createdPagination.total"
            layout="prev, pager, next"
            class="pagination"
            @current-change="handleCreatedPageChange"
          />
        </div>
      </el-tab-pane>
      
      <el-tab-pane label="我收藏的" name="collected">
        <div class="book-list-container">
          <!-- 收藏的书单列表 -->
          <div v-for="list in collectedBookLists" :key="list.id" class="book-list-card">
            <div class="book-list-info">
              <el-image :src="list.cover_url || 'https://cube.elemecdn.com/e/fd/0fc72a6e8b9bbca930ba42d8a9e3e353.svg'" 
                   alt="书单封面" class="book-list-cover" fit="cover">
                <template #error>
                    <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                        <span style="color: #999;">{{ list.title }}</span>
                    </div>
                </template>
              </el-image>
              <div class="book-list-details">
                <h3 class="book-list-title">{{ list.title }}</h3>
                <p class="book-list-description">{{ list.description }}</p>
                <div class="book-list-meta">
                  <span class="book-count">{{ list.book_count }} 本书</span>
                  <span class="creator">by {{ list.user.nickname || list.creator.username }}</span>
                  <span class="create-date">{{ formatDate(list.created_at) }}</span>
                </div>
              </div>
            </div>
            <div class="book-list-actions">
              <el-button size="small" @click="viewBookList(list)">查看</el-button>
              <el-button size="small" @click="unCollectBookList(list)">取消收藏</el-button>
            </div>
          </div>
          
          <!-- 当没有数据时显示提示 -->
          <div v-if="collectedBookLists.length === 0" class="empty-data">
            <p>暂无收藏的书单</p>
          </div>
          
          <!-- 分页 -->
          <el-pagination
            v-model:current-page="collectedCurrentPage"
            :page-size="pageSize"
            :total="collectedPagination.total"
            layout="prev, pager, next"
            class="pagination"
            @current-change="handleCollectedPageChange"
          />
        </div>
      </el-tab-pane>
    </el-tabs>
    
    <!-- 创建/编辑书单对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px">
      <el-form :model="bookListForm" :rules="formRules" ref="bookListFormRef" label-width="80px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="bookListForm.title" placeholder="请输入书单标题"></el-input>
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input 
            v-model="bookListForm.description" 
            type="textarea" 
            :rows="4"
            maxlength="200"
            show-word-limit
            placeholder="请输入书单描述"
          ></el-input>
        </el-form-item>
        <el-form-item label="可见性" prop="is_public">
          <el-switch
            v-model="bookListForm.is_public"
            active-text="公开"
            inactive-text="私密"
          />
        </el-form-item>
        <el-form-item label="封面">
          <el-upload
            class="avatar-uploader"
            :auto-upload="false"
            :on-change="handleCoverUpload"
            :show-file-list="false"
            accept=".jpg,.jpeg,.png,.gif"
          >
            <img 
              v-if="bookListForm.cover_url" 
              :src="bookListForm.cover_url" 
              class="avatar" 
              alt="封面预览"
            />
            <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="closeDialog">取消</el-button>
          <el-button type="primary" @click="submitBookListForm">确认</el-button>
        </span>
      </template>
    </el-dialog>
    
    <!-- 编辑书单内书籍对话框 -->
    <el-dialog v-model="editBooksDialogVisible" :title="`编辑《${currentBookList.title}》中的书籍`" width="800px" @close="closeEditBooksDialog">
      <div class="edit-books-content">
        <el-row :gutter="20">
          <el-col :span="16">
            <div class="book-search-section">
              <!-- 修改后的搜索输入框，添加了 prepend 选择器 -->
              <el-input 
                v-model="searchQuery" 
                placeholder="搜索书籍..." 
                @input="searchBooks"
                style="margin-bottom: 15px;"
              >
                <template #prepend>
                  <el-select 
                    v-model="searchType" 
                    placeholder="搜索类型" 
                    style="width: 110px;"
                    @change="onSearchTypeChange"
                  >
                    <el-option label="书名" value="title"></el-option>
                    <el-option label="ISBN" value="isbn"></el-option>
                  </el-select>
                </template>
                <template #append>
                  <el-button @click="searchBooks"><el-icon><Search /></el-icon></el-button>
                </template>
              </el-input>
              
              <div class="search-results">
                <div 
                  v-for="book in searchResults" 
                  :key="book.id" 
                  class="search-result-item"
                  @click="addBookToBookList(book)"
                >
                  <el-image :src="book.cover_url || '/default-cover.jpg'" :alt="book.title" class="book-cover" >
                    <template #error>
                      <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                          <span style="color: #999;text-align: center;">{{ book.title }}</span>
                      </div>
                    </template>
                  </el-image>
                  <div class="book-info">
                    <h4>{{ book.title }}</h4>
                    <p class="book-author">作者: {{ book.author || '未知' }}</p>
                    <p class="book-rating">评分: {{ book.rating_avg || 'N/A' }}</p>
                  </div>
                </div>
                
                <div v-if="searchResults.length === 0 && searchQuery" class="no-results">
                  <p>未找到相关书籍</p>
                </div>
              </div>
            </div>
          </el-col>
          
          <el-col :span="8">
            <div class="book-list-section">
              <h4>书单中的书籍 ({{ currentBookList.books?.length || 0 }}本)</h4>
              <div class="book-list">
                <div 
                  v-for="(element, index) in currentBookList.books" 
                  :key="element.item_id"
                  class="book-item"
                >
                  <div class="book-item-info">
                    <el-image :src="element.book.cover_url || '/default-cover.jpg'" :alt="element.book.title" class="book-thumb" >
                      <template #error>
                        <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background-color: #f0f0f0;">
                            <span style="color: #999;text-align: center;">{{ element.book.title }}</span>
                        </div>
                      </template>
                    </el-image>
                    <div class="book-details">
                      <h5>{{ element.book.title }}</h5>
                      <p>{{ element.book.author }}</p>
                    </div>
                  </div>
                  <div class="book-actions">
                    <!-- 上下移动按钮 -->
                    <el-button 
                      size="small" 
                      :disabled="index === 0" 
                      @click="moveBookUp(index)"
                      title="上移"
                      style="margin-left: 12px;"
                      :icon="ArrowUp"
                    >
                    </el-button>
                    <el-button 
                      size="small" 
                      :disabled="index === currentBookList.books.length - 1" 
                      @click="moveBookDown(index)"
                      title="下移"
                      :icon="ArrowDown"
                    >
                    </el-button>
                    
                    <el-button 
                      type="danger" 
                      size="small" 
                      @click="removeBookFromList(element.item_id, element.book.title)"
                    >
                      移除
                    </el-button>
                  </div>
                </div>
              </div>
              
              <div v-if="!(currentBookList.books?.length > 0)" class="empty-book-list">
                <p>书单中暂无书籍</p>
              </div>
            </div>
          </el-col>
        </el-row>
        
        <div class="dialog-footer" style="margin-top: 20px;">
          <el-button @click="closeEditBooksDialog">关闭</el-button>
          <el-button type="primary" @click="saveBookListBooks" :loading="savingBooks">保存更改</el-button>
        </div>
      </div>
    </el-dialog>
  </el-main>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Plus, Search, ArrowUp, ArrowDown } from '@element-plus/icons-vue';
import { bookListApi, bookApi } from '@/utils/requests';
import draggable from 'vuedraggable';

// 接收父组件传入的数据
const props = defineProps({
  createdData: {
    type: Object,
    default: () => ({
      book_lists: [],
      pagination: {
        page: 1,
        limit: 20,
        total: 0,
        total_pages: 1
      }
    })
  },
  collectedData: {
    type: Object,
    default: () => ({
      book_lists: [],
      pagination: {
        page: 1,
        limit: 20,
        total: 0,
        total_pages: 1
      }
    })
  }
});

// 搜索类型 - 新增
const searchType = ref('title'); // 'title' 或 'isbn'

// 封面文件处理函数
const handleCoverUpload = (uploadFile: any) => {
  // 从UploadFile对象中获取原始文件
  const rawFile = uploadFile.raw || uploadFile;
  coverFile.value = rawFile;
  
  // 创建预览URL
  const reader = new FileReader();
  reader.onload = (e) => {
    bookListForm.cover_url = e.target?.result as string;
  };
  reader.readAsDataURL(rawFile);
  
  return false; // 阻止默认上传行为
};

// 使用计算属性提取数据
const createdBookLists = computed(() => props.createdData.book_lists || []);
const collectedBookLists = computed(() => props.collectedData.book_lists || []);

const createdPagination = computed(() => props.createdData.pagination || {
  page: 1,
  limit: 20,
  total: 0,
  total_pages: 1
});

const collectedPagination = computed(() => props.collectedData.pagination || {
  page: 1,
  limit: 20,
  total: 0,
  total_pages: 1
});

// 选项卡控制
const activeTab = ref('created');

// 分页控制
const currentPage = ref(createdPagination.value.page);
const collectedCurrentPage = ref(collectedPagination.value.page);
const pageSize = ref(createdPagination.value.limit);

// 对话框控制
const dialogVisible = ref(false);
const dialogTitle = ref('');
const isCreating = ref(true);

// 表单数据
const bookListForm = reactive({
  id: null as number | null,
  title: '',
  description: '',
  is_public: true,
  cover_url: ''
});

const coverFile = ref<File | null>(null);

// 表单验证规则
const formRules = {
  title: [
    { required: true, message: '请输入书单标题', trigger: 'blur' },
    { min: 2, max: 50, message: '标题长度在2-50个字符之间', trigger: 'blur' }
  ],
  description: [
    { max: 200, message: '描述不能超过200个字符', trigger: 'blur' }
  ]
};

// 新增：编辑书籍对话框相关
const editBooksDialogVisible = ref(false);
const currentBookList = ref<any>({});
const searchQuery = ref('');
const searchResults = ref<any[]>([]);
const savingBooks = ref(false);

// 格式化日期
const formatDate = (dateString: string) => {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleDateString('zh-CN');
};

// 搜索类型改变时清空搜索结果
const onSearchTypeChange = () => {
  searchResults.value = [];
};

// 搜索书籍 - 修改后的方法，支持根据搜索类型调用不同的API
const searchBooks = async () => {
  if (!searchQuery.value.trim()) {
    searchResults.value = [];
    return;
  }

  try {
    let response;
    
    if (searchType.value === 'isbn') {
      // 使用ISBN搜索
      response = await bookApi.getBookByIsbn(searchQuery.value.trim());
      if (response.code === 200) {
        // 过滤掉已经在当前书单中的书籍
        const existingBookIds = new Set(currentBookList.value.books?.map((item: any) => item.book.id) || []);
        searchResults.value = existingBookIds.has(response.data.id) ? [] : [response.data];
      } else {
        searchResults.value = [];
        ElMessage.error(response.message || '搜索失败');
      }
    } else {
      // 使用标题搜索（默认）
      response = await bookListApi.searchBooks({ 
        q: searchQuery.value.trim(),
        page: 1,
        limit: 20
      });
      if (response.code === 200) {
        // 过滤掉已经在当前书单中的书籍
        const existingBookIds = new Set(currentBookList.value.books?.map((item: any) => item.book.id) || []);
        searchResults.value = response.data.filter((book: any) => !existingBookIds.has(book.id));
      } else {
        searchResults.value = [];
        ElMessage.error(response.message || '搜索失败');
      }
    }
  } catch (error) {
    console.error('搜索书籍失败:', error);
    searchResults.value = [];
    ElMessage.error('搜索失败');
  }
};

// 创建新书单
const createNewBookList = () => {
  isCreating.value = true;
  dialogTitle.value = '创建新书单';
  // 重置表单
  bookListForm.id = null;
  bookListForm.title = '';
  bookListForm.description = '';
  bookListForm.is_public = true;
  bookListForm.cover_url = '';
  dialogVisible.value = true;
};

// 查看书单
const viewBookList = (list: any) => {
  // 实现跳转到书单详情页的逻辑
  window.location.href = `/booklist/${list.id}`;
  console.log('查看书单:', list);
  ElMessage.info(`正在查看书单: ${list.title}`);
};

// 编辑书单基本信息
const editBookListBasic = async (list: any) => {
  try {
    // 设置编辑模式
    isCreating.value = false;
    dialogTitle.value = '编辑书单';
    
    // 填充表单数据
    bookListForm.id = list.id;
    bookListForm.title = list.title;
    bookListForm.description = list.description;
    bookListForm.is_public = list.is_public;
    bookListForm.cover_url = list.cover_url;
    
    // 重置封面文件
    coverFile.value = null;
    
    // 显示编辑对话框
    dialogVisible.value = true;
  } catch (error) {
    console.error('准备编辑书单失败:', error);
    ElMessage.error('准备编辑书单失败');
  }
};

// 编辑书单内书籍
const editBookListBooks = async (list: any) => {
  // 如果点击的是编辑书籍按钮，先获取书单详细信息和其中的书籍
  try {
    const listDetailResponse = await bookListApi.getBookListDetail(list.id);
    if (listDetailResponse.code === 200) {
      const detailedList = listDetailResponse.data;
      
      // 获取书单中的书籍
      const booksResponse = await bookListApi.getBookListBooks(list.id);
      if (booksResponse.code === 200) {
        detailedList.books = booksResponse.data.books;
        currentBookList.value = detailedList;
      } else {
        currentBookList.value = {...list, books: []};
        ElMessage.warning('未能获取书单中的书籍信息');
      }
    } else {
      currentBookList.value = {...list, books: []};
      ElMessage.error(listDetailResponse.message || '获取书单详情失败');
    }
    
    // 显示编辑书籍对话框
    editBooksDialogVisible.value = true;
  } catch (error) {
    console.error('获取书单详情失败:', error);
    ElMessage.error('获取书单详情失败');
  }
};

// 添加书籍到书单
const addBookToBookList = async (book: any) => {
  try {
    const response = await bookListApi.addBookToList(currentBookList.value.id, { book_id: book.id });
    if (response.code === 200) {
      // 更新本地数据
      const newItem = {
        item_id: response.data.item_id,
        position: response.data.position,
        book: {
          id: book.id,
          title: book.title,
          author: book.author,
          cover_url: book.cover_url
        }
      };
      
      if (!currentBookList.value.books) {
        currentBookList.value.books = [];
      }
      
      currentBookList.value.books.push(newItem);
      
      // 从搜索结果中移除这本书
      searchResults.value = searchResults.value.filter(b => b.id !== book.id);
      
      ElMessage.success('书籍已添加到书单');
    } else {
      ElMessage.error(response.message || '添加失败');
    }
  } catch (error) {
    console.error('添加书籍失败:', error);
    ElMessage.error('添加失败');
  }
};

// 从书单中移除书籍
const removeBookFromList = async (itemId: number, bookTitle: string) => {
  try {
    await ElMessageBox.confirm(
      `确定要从书单中移除《${bookTitle}》吗？`,
      '移除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    );
    
    const response = await bookListApi.removeBookFromList(currentBookList.value.id, itemId);
    if (response.code === 200) {
      // 更新本地数据
      currentBookList.value.books = currentBookList.value.books.filter((item: any) => item.item_id !== itemId);
      ElMessage.success('书籍已从书单中移除');
    } else {
      ElMessage.error(response.message || '移除失败');
    }
  } catch (error) {
    console.log('取消移除');
  }
};

// 移动书籍位置 - 上移
const moveBookUp = async (index: number | string) => {
  if (Number(index) <= 0) return; // 第一个元素无法上移
  
  const item = currentBookList.value.books[Number(index)];
  const newPosition = Number(index) - 1;
  
  try {
    const response = await bookListApi.reorderBookInList(currentBookList.value.id, item.item_id, {
      position: newPosition
    });
    
    if (response.code === 200) {
      // 本地更新数组顺序
      const temp = currentBookList.value.books[Number(index)];
      currentBookList.value.books[Number(index)] = currentBookList.value.books[newPosition];
      currentBookList.value.books[newPosition] = temp;
      
      // 重新排序整个数组，确保位置索引正确
      currentBookList.value.books.forEach((bookItem: any, idx: number) => {
        bookItem.position = idx;
      });
      
      ElMessage.success('书籍位置已调整');
    } else {
      ElMessage.error(response.message || '调整位置失败');
    }
  } catch (error) {
    console.error('移动书籍失败:', error);
    ElMessage.error('移动书籍失败');
  }
};

// 移动书籍位置 - 下移
const moveBookDown = async (index: number | string) => {
  if (Number(index) >= currentBookList.value.books.length - 1) return; // 最后一个元素无法下移
  
  const item = currentBookList.value.books[Number(index)];
  const newPosition = Number(index) + 1;
  
  try {
    const response = await bookListApi.reorderBookInList(currentBookList.value.id, item.item_id, {
      position: newPosition
    });
    
    if (response.code === 200) {
      // 本地更新数组顺序
      const temp = currentBookList.value.books[Number(index)];
      currentBookList.value.books[Number(index)] = currentBookList.value.books[newPosition];
      currentBookList.value.books[newPosition] = temp;
      
      // 重新排序整个数组，确保位置索引正确
      currentBookList.value.books.forEach((bookItem: any, idx: number) => {
        bookItem.position = idx;
      });
      
      ElMessage.success('书籍位置已调整');
    } else {
      ElMessage.error(response.message || '调整位置失败');
    }
  } catch (error) {
    console.error('移动书籍失败:', error);
    ElMessage.error('移动书籍失败');
  }
};

// 保存书单中的书籍
const saveBookListBooks = async () => {
  savingBooks.value = true;
  try {
    // 在这里我们实际上已经在拖拽和添加/移除过程中更新了数据
    // 所以只需关闭对话框即可
    ElMessage.success('书单更新成功');
    editBooksDialogVisible.value = false;
    
    // 刷新父组件数据
    await refreshBookListData();
  } catch (error) {
    console.error('保存书籍失败:', error);
    ElMessage.error('保存失败');
  } finally {
    savingBooks.value = false;
  }
};

// 刷新书单数据
const refreshBookListData = async () => {
  try {
    const response = await bookListApi.getUserBookLists();
    if (response.code === 200) {
      emit('update-created-lists', response.data);
    } else {
      ElMessage.error(response.message || '刷新数据失败');
    }
  } catch (error) {
    console.error('刷新书单数据失败:', error);
    ElMessage.error('刷新数据失败');
  }
};

// 关闭编辑书籍对话框
const closeEditBooksDialog = () => {
  editBooksDialogVisible.value = false;
  currentBookList.value = {};
  searchQuery.value = '';
  searchResults.value = [];
};

// 删除书单
const deleteBookList = async (list: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除书单 "${list.title}" 吗？此操作不可恢复`,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    );
    
    // 调用API删除书单
    const response = await bookListApi.deleteBookList(list.id);
    if (response.code === 200) {
      // 从前端数据中移除
      const updatedCreatedLists = createdBookLists.value.filter((item: any) => item.id !== list.id);
      
      // 更新父组件的数据
      emit('update-created-lists', {
        book_lists: updatedCreatedLists,
        pagination: {
          ...createdPagination.value,
          total: createdPagination.value.total - 1
        }
      });
      
      // 更新分页总数
      if (createdPagination.value.total > 0) {
        const totalPages = Math.ceil((createdPagination.value.total - 1) / pageSize.value);
        const newTotalPages = Math.max(totalPages, 1);
        
        // 如果当前页大于总页数，调整到上一页
        if (currentPage.value > newTotalPages) {
          currentPage.value = newTotalPages;
        }
      }
      
      ElMessage.success('书单已删除');
    } else {
      ElMessage.error(response.message || '删除失败');
    }
  } catch (error) {
    console.log('取消删除');
  }
};

// 取消收藏
const unCollectBookList = async (list: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要取消收藏书单 "${list.title}" 吗？`,
      '取消收藏',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info'
      }
    );
    
    // 调用API取消收藏
    const response = await bookListApi.uncollectBookList(list.id);
    if (response.code === 200) {
      // 从前端数据中移除
      const updatedCollectedLists = collectedBookLists.value.filter((item: any) => item.id !== list.id);
      
      // 更新父组件的数据
      emit('update-collected-lists', {
        book_lists: updatedCollectedLists,
        pagination: {
          ...collectedPagination.value,
          total: collectedPagination.value.total - 1
        }
      });
      
      // 更新分页总数
      if (collectedPagination.value.total > 0) {
        const totalPages = Math.ceil((collectedPagination.value.total - 1) / pageSize.value);
        const newTotalPages = Math.max(totalPages, 1);
        
        // 如果当前页大于总页数，调整到上一页
        if (collectedCurrentPage.value > newTotalPages) {
          collectedCurrentPage.value = newTotalPages;
        }
      }
      
      ElMessage.success('已取消收藏');
    } else {
      ElMessage.error(response.message || '取消收藏失败');
    }
  } catch (error) {
    console.log('取消取消收藏');
  }
};

// 关闭对话框
const closeDialog = () => {
  dialogVisible.value = false;
};

// 提交书单表单
const submitBookListForm = async () => {
  let response: any;
  
  if (isCreating.value) {
    // 创建新书单
    const formData = new FormData();
    formData.append('title', bookListForm.title);
    formData.append('description', bookListForm.description);
    formData.append('is_public', String(bookListForm.is_public));
    
    // 如果有封面图片，也添加到formData中
    if (coverFile.value) {
        formData.append('cover', coverFile.value);
    }
    
    response = await bookListApi.createBookList(formData);
    
    if (response.code === 201) {
      // 添加到前端数据中（添加到最前面）
      const updatedCreatedLists = [response.data, ...createdBookLists.value];
      
      // 更新父组件的数据
      emit('update-created-lists', {
        book_lists: updatedCreatedLists,
        pagination: {
          ...createdPagination.value,
          total: createdPagination.value.total + 1
        }
      });
      // 清空封面文件
      coverFile.value = null;
      ElMessage.success('书单创建成功');
    } else {
      ElMessage.error(response.message || '创建失败');
      return;
    }
  } else {
    // 编辑现有书单
    const formData = new FormData();
    formData.append('title', bookListForm.title);
    formData.append('description', bookListForm.description);
    formData.append('is_public', String(bookListForm.is_public));
    
    // 如果有封面图片，也添加到formData中
    if (coverFile.value) {
        formData.append('cover', coverFile.value);
    }
    response = await bookListApi.updateBookList(bookListForm.id!, formData);
    
    if (response.code === 200) {
      // 更新前端数据中的对应项
      const updatedCreatedLists = createdBookLists.value.map((item: any) => {
        if (item.id === bookListForm.id) {
          return {
            ...item,
            title: bookListForm.title,
            description: bookListForm.description,
            is_public: bookListForm.is_public,
            // 如果有返回新的封面URL，也要更新
            cover_url: response.data?.cover_url || item.cover_url
          };
        }
        return item;
      });
      
      // 更新父组件的数据
      emit('update-created-lists', {
        book_lists: updatedCreatedLists,
        pagination: createdPagination.value
      });
      // 清空封面文件
      coverFile.value = null;
      
      ElMessage.success('书单更新成功');
    } else {
      ElMessage.error(response.message || '更新失败');
      return;
    }
  }
  
  dialogVisible.value = false;
};

// 处理创建的书单分页变化
const handleCreatedPageChange = (page: number) => {
  currentPage.value = page;
  // 这里应该触发父组件获取新页面数据
  emit('page-change', { type: 'created', page });
};

// 处理收藏的书单分页变化
const handleCollectedPageChange = (page: number) => {
  collectedCurrentPage.value = page;
  // 这里应该触发父组件获取新页面数据
  emit('page-change', { type: 'collected', page });
};

// 定义事件
const emit = defineEmits(['update-created-lists', 'update-collected-lists', 'page-change']);
</script>

<style scoped>
.book-list-main {
  align-content: flex-start;
  padding: 18px;
}

.book-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  margin-top: 22px;
}

.section-title {
  margin: 0;
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}

.book-list-tabs {
  width: 100%;
}

.book-list-container {
  min-height: 350px;
}

.book-list-card {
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

.book-list-info {
  display: flex;
  flex: 1;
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

.book-count, .visibility, .creator, .create-date {
  background-color: #f4f4f5;
  padding: 2px 8px;
  border-radius: 4px;
}

.book-list-actions {
  display: flex;
  gap: 8px;
}

.pagination {
  margin-top: 20px;
  text-align: center;
}

.empty-data {
  text-align: center;
  padding: 40px 0;
  color: #909399;
  font-size: 16px;
}

.avatar-uploader {
  width: 100px;
  height: 100px;
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
}

.avatar-uploader:hover {
  border-color: #409eff;
}

.avatar-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 100px;
  height: 100px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.avatar {
  width: 100px;
  height: 100px;
  display: block;
}

/* 新增样式 */
.edit-books-content {
  min-height: 400px;
}

.search-result-item {
  display: flex;
  padding: 10px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 10px;
  cursor: pointer;
  transition: background-color 0.3s;
}

.search-result-item:hover {
  background-color: #f5f7fa;
}

.book-cover {
  width: 50px;
  height: 60px;
  object-fit: cover;
  border-radius: 4px;
  margin-right: 10px;
}

.book-info {
  flex: 1;
}

.book-info h4 {
  margin: 0 0 5px 0;
  font-size: 14px;
  color: #303133;
}

.book-author, .book-rating {
  margin: 3px 0;
  font-size: 12px;
  color: #606266;
}

.book-list-section h4 {
  margin: 0 0 15px 0;
  font-size: 16px;
  color: #303133;
}

.book-list {
  max-height: 400px;
  overflow-y: auto;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 10px;
}

.book-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 8px;
  background-color: #fafafa;
}

.book-item-info {
  display: flex;
  align-items: center;
  flex: 1;
}

.book-thumb {
  width: 30px;
  height: 40px;
  object-fit: cover;
  border-radius: 2px;
  margin-right: 10px;
}

.book-details {
  flex: 1;
}

.book-details h5 {
  margin: 0 0 3px 0;
  font-size: 14px;
  color: #303133;
}

.book-details p {
  margin: 0;
  font-size: 12px;
  color: #606266;
}

.book-actions {
  display: flex;
  gap: 5px;
  flex-direction: column;
}

.no-results, .empty-book-list {
  text-align: center;
  padding: 20px;
  color: #909399;
  font-size: 14px;
}

.drag-ghost {
  opacity: 0.5;
  background: #c8ebfb;
}

.search-results {
  max-height: 400px;
  overflow-y: auto;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 10px;
}
</style>