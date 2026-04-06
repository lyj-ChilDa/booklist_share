# api/urls.py
from django.urls import path

from api.views import book_comment_views
from .views import auth_views, user_views, book_views, reading_views, booklist_views
from .views import review_views, social_views, recommend_views

app_name = 'api'

urlpatterns = [
    # 认证相关
    path('auth/register', auth_views.register, name='register'),
    path('auth/login', auth_views.login, name='login'),
    path('auth/verify-email/send', auth_views.send_verification_email, name='send_verification_email'),
    path('auth/verify-email', auth_views.verify_email, name='verify_email'),
    path('auth/forgot-password', auth_views.forgot_password, name='forgot_password'),
    path('auth/reset-password', auth_views.reset_password, name='reset_password'),
    path('auth/password', auth_views.change_password, name='change_password'),
    path('auth/token/validate', auth_views.validate_token, name='validate_token'),

    # 用户资料相关
    path('user/profile', user_views.profile_handler, name='profile_handler'),
    path('user/avatar', user_views.upload_avatar, name='upload_avatar'),
    path('user', user_views.delete_account, name='delete_account'),
    path('users/search', user_views.search_users, name='search_users'),

    # 其他用户信息
    path('users/<int:user_id>', user_views.get_user_public_info, name='get_user_public_info'),

    # 书籍相关API
    path('books', book_views.search_books, name='search_books'),
    path('books/<int:book_id>', book_views.get_book_detail, name='get_book_detail'),
    path('books/isbn/<str:isbn>', book_views.get_book_by_isbn, name='get_book_by_isbn'),
    path('books/<int:book_id>/tags', book_views.book_tags_handler, name='book_tags_handler'),
    path('books/<int:book_id>/tags/<int:tag_id>', book_views.delete_book_tag, name='delete_book_tag'),
    path('tags', book_views.search_tags, name='search_tags'),

    # 阅读清单相关API
    path('user/books', reading_views.reading_list_handler, name='reading_list_handler'),
    path('user/books/<int:relation_id>', reading_views.reading_detail_handler, name='reading_detail_handler'),
    path('user/books/<int:relation_id>/rating', reading_views.rate_book, name='rate_book'),
    path('user/books/timeline', reading_views.get_reading_timeline, name='get_reading_timeline'),
    path('user/books/stats', reading_views.get_reading_stats, name='get_reading_stats'),

    # 书单相关API
    path('book-lists/search', booklist_views.search_book_lists, name='search_book_lists'), # 书单搜索
    path('book-lists', booklist_views.book_list_handler, name='book_list_handler'),  # POST 创建 / GET 公开书单
    path('user/collected-book-lists', booklist_views.get_user_collected_book_lists, name='get_user_collected_book_lists'),  # GET 我收藏的书单
    path('user/book-lists', booklist_views.get_user_book_lists, name='get_user_book_lists'),  # GET 我的书单
    path('book-lists/<int:book_list_id>', booklist_views.book_list_detail_handler, name='book_list_detail_handler'),  # GET/PUT/DELETE 书单详情
    path('book-lists/<int:book_list_id>/books', booklist_views.book_list_books_handler, name='book_list_books_handler'),  # GET/POST 书单内书籍
    path('book-lists/<int:book_list_id>/books/<int:item_id>', booklist_views.book_list_item_handler, name='book_list_item_handler'),  # DELETE 移除书籍
    path('book-lists/<int:book_list_id>/books/<int:item_id>/reorder', booklist_views.reorder_book_in_list, name='reorder_book_in_list'),  # PUT 调整顺序
    path('book-lists/<int:book_list_id>/like', booklist_views.book_list_like_handler, name='book_list_like_handler'),  # POST/DELETE 点赞
    path('book-lists/<int:book_list_id>/collect', booklist_views.book_list_collect_handler, name='book_list_collect_handler'),  # POST/DELETE 收藏
    path('book-lists/<int:book_list_id>/check-collection', booklist_views.check_user_collection_status, name='check_user_collection_status'),  # GET 检查收藏状态

    # 书评相关API
    path('reviews', review_views.review_handler, name='review_handler'),  # POST 创建书评 / GET 获取公开书评
    path('user/reviews', review_views.get_my_reviews, name='get_my_reviews'),  # GET 获取我的书评列表
    path('reviews/<int:review_id>', review_views.review_detail_handler, name='review_detail_handler'),  # GET/PUT/DELETE 书评详情
    path('books/<int:book_id>/reviews', review_views.get_book_reviews, name='get_book_reviews'),  # GET 获取书籍书评列表
    path('users/<int:user_id>/reviews', review_views.get_user_reviews, name='get_user_reviews'),  # GET 获取用户书评列表
    path('reviews/<int:review_id>/like', review_views.review_like_handler, name='review_like_handler'),  # POST/DELETE 点赞书评
    path('reviews/<int:review_id>/comments', review_views.review_comment_handler, name='review_comment_handler'),  # POST/GET 评论
    path('comments/<int:comment_id>', review_views.delete_comment, name='delete_comment'),  # DELETE 删除评论

    # 社交相关API
    path('users/<int:user_id>/follow', social_views.follow_user, name='follow_user'),  # POST/DELETE 关注用户
    path('users/<int:user_id>/follow/check', social_views.check_follow_status, name='check_follow_status'),  # GET 检查关注状态
    path('user/following', social_views.get_following_list, name='get_following_list'),  # GET 获取我的关注列表
    path('user/feed', social_views.get_user_feed, name='get_user_feed'),  # GET 获取动态消息流
    path('users/<int:user_id>/activities', social_views.get_user_activities, name='get_user_activities'),  # GET 获取用户公开动态
    path('user/feed/following', social_views.get_following_feed, name='get_following_feed'),  # GET 只看关注用户的动态

    # 书籍评论相关API
    path('books/<int:book_id>/comments', book_comment_views.create_book_comment, name='create_book_comment'),
    path('books/<int:book_id>/comments/list', book_comment_views.get_book_comments, name='get_book_comments'),
    path('comments/<int:comment_id>/book', book_comment_views.delete_book_comment, name='delete_book_comment'),
    path('comments/<int:comment_id>/book/like', book_comment_views.book_comment_like_handler, name='book_comment_like_handler'),

    # 推荐相关API
    path('recommend/books', recommend_views.get_book_recommendations, name='get_book_recommendations'),  # 获取书籍推荐
    path('recommendations/friends', recommend_views.get_similar_users, name='get_similar_users'),  # 获取同频书友推荐
    path('recommend/cold-start', recommend_views.cold_start_user, name='cold_start_user'), # 用户冷启动
    path('recommend/user-interest-check', recommend_views.check_user_interest_vector, name='check_user_interest_vector'), # 检查用户是否有兴趣向量
]