from django.db import models
from django.contrib.auth.hashers import make_password
import uuid
from datetime import datetime, timedelta


class User(models.Model):
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=50, unique=True, help_text='用户名，唯一')
    nickname = models.CharField(max_length=100, null=True, blank=True, help_text='昵称')
    email = models.CharField(max_length=100, unique=True, help_text='邮箱地址，唯一')
    password_hash = models.CharField(max_length=128, help_text='密码哈希值（bcrypt）')
    avatar_url = models.CharField(max_length=500, null=True, blank=True, help_text='头像URL')
    bio = models.TextField(null=True, blank=True, help_text='个人简介')
    hide_activity = models.BooleanField(default=False, help_text='是否隐藏活动状态（1=隐藏，0=显示）')
    is_active = models.BooleanField(default=True, help_text='账户是否激活（1=激活，0=禁用）')
    is_deleted = models.BooleanField(default=False, help_text='账户是否删除（1=删除，0=未删除）')
    is_verified = models.BooleanField(default=False, help_text='邮箱是否验证')
    last_login_at = models.DateTimeField(null=True, blank=True, help_text='最后登录时间')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        from django.contrib.auth.hashers import check_password
        return check_password(raw_password, self.password_hash)

    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['hide_activity']),  # 过滤隐藏活动状态
            models.Index(fields=['is_active']),      # 过滤账户激活状态
            models.Index(fields=['is_deleted']),     # 过滤账户删除状态
        ]


class PasswordReset(models.Model):
    email = models.CharField(max_length=100, primary_key=True, help_text='用户邮箱')
    token = models.CharField(max_length=64, help_text='重置token')
    expires_at = models.DateTimeField(help_text='过期时间')

    class Meta:
        db_table = 'password_resets'


class VerificationToken(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='关联用户')
    token = models.CharField(max_length=64, unique=True, help_text='验证令牌')
    expires_at = models.DateTimeField(help_text='过期时间')

    class Meta:
        db_table = 'verification_tokens'


# 书籍相关的模型
class Book(models.Model):
    id = models.AutoField(primary_key=True)
    isbn = models.CharField(max_length=20, null=True, blank=True, unique=True, help_text='ISBN号')
    isbn13 = models.CharField(max_length=20, null=True, blank=True, unique=True, help_text='ISBN-13号')
    title = models.CharField(max_length=500, help_text='书名')
    subtitle = models.CharField(max_length=500, null=True, blank=True, help_text='副标题')
    original_title = models.CharField(max_length=500, null=True, blank=True, help_text='原书名')
    publisher = models.CharField(max_length=200, null=True, blank=True, help_text='出版社')
    publish_date = models.DateField(null=True, blank=True, help_text='出版日期')
    cover_url = models.CharField(max_length=500, null=True, blank=True, help_text='封面URL')
    summary = models.TextField(null=True, blank=True, help_text='内容简介')
    catalog = models.TextField(null=True, blank=True, help_text='目录')
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=0.00, help_text='平均评分')
    rating_count = models.IntegerField(default=0, help_text='评分人数')
    review_count = models.IntegerField(default=0, help_text='书评数量')
    want_read_count = models.IntegerField(default=0, help_text='想读人数')
    reading_count = models.IntegerField(default=0, help_text='在读人数')
    read_count = models.IntegerField(default=0, help_text='已读人数')
    metadata_fetched_at = models.DateTimeField(null=True, blank=True, help_text='元数据获取时间')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'books'
        indexes = [
            models.Index(fields=['isbn']),       # 通过ISBN查询
            models.Index(fields=['title']),      # 通过书名查询
            models.Index(fields=['publisher']),  # 通过出版社查询
            models.Index(fields=['-publish_date']), # 按出版时间倒序排序
        ]


class Contributor(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200, help_text='贡献者姓名')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间', null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间', null=True, blank=True)

    class Meta:
        db_table = 'contributors'
        indexes = [
            models.Index(fields=['name']),  # 通过姓名查询
        ]


class BookContributor(models.Model):
    id = models.BigAutoField(primary_key=True)
    book = models.ForeignKey(Book, on_delete=models.CASCADE, help_text='书籍ID')
    contributor = models.ForeignKey(Contributor, on_delete=models.CASCADE, help_text='贡献者ID')
    role_type = models.CharField(max_length=20, choices=[('author', 'Author'), ('translator', 'Translator')], 
                                 default='author', help_text='角色类型')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间', null=True, blank=True)

    class Meta:
        db_table = 'book_contributors'


class Tag(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True, help_text='标签名称')
    usage_count = models.IntegerField(default=0, help_text='使用次数')
    is_system = models.BooleanField(default=False, help_text='是否为系统标签')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间', null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间', null=True, blank=True)

    class Meta:
        db_table = 'tags'
        indexes = [
            models.Index(fields=['name']),  # 通过标签名称查询
            models.Index(fields=['is_system']),  # 通过是否为系统标签查询
        ]


# 在 models.py 中更新 UserBookRelation 类
class UserBookRelation(models.Model):
    STATUS_CHOICES = [
        ('want_to_read', '想读'),
        ('reading', '在读'),
        ('read', '已读'),
    ]
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='用户ID')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, help_text='书籍ID')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, help_text='阅读状态')
    rating = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True, help_text='用户评分')
    start_date = models.DateField(null=True, blank=True, help_text='开始阅读日期')
    finish_date = models.DateField(null=True, blank=True, help_text='结束阅读日期')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'user_book_relations'
        unique_together = ('user', 'book')  # 同一用户对同一本书只能有一个关系
        indexes = [
            models.Index(fields=['status']),              # 过滤阅读状态
            models.Index(fields=['finish_date']),         # 过滤完成日期
            models.Index(fields=['user_id', 'status']),   # 按用户和状态过滤
            models.Index(fields=['-finish_date']),        # 按完成日期倒序排序
            models.Index(fields=['user_id', '-created_at']), # 按用户和创建时间排序
        ]


class Review(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='用户ID')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, help_text='书籍ID')
    title = models.CharField(max_length=200, null=True, blank=True, help_text='书评标题')
    content = models.TextField(help_text='书评内容')
    is_spoiler = models.BooleanField(default=False, help_text='是否包含剧透')
    is_public = models.BooleanField(default=True, help_text='是否公开')
    like_count = models.IntegerField(default=0, help_text='点赞数')
    comment_count = models.IntegerField(default=0, help_text='评论数')
    word_count = models.IntegerField(default=0, help_text='字数统计')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'reviews'
        indexes = [
            models.Index(fields=['-created_at']),  # 按创建时间倒序排序
            models.Index(fields=['is_public']),   # 过滤公开状态
            models.Index(fields=['user_id', '-created_at']),  # 按用户和时间排序
        ]


class BookTag(models.Model):
    SOURCE_CHOICES = [
        ('api', 'API'),
        ('user_generated', '用户生成'),
        ('system', '系统'),
    ]
    id = models.BigAutoField(primary_key=True)
    book = models.ForeignKey(Book, on_delete=models.CASCADE, help_text='书籍ID')
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, help_text='标签ID')
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='user_generated', help_text='标签来源')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')

    class Meta:
        db_table = 'book_tags'



class UserBookTag(models.Model):
    """用户对书籍的标签关系"""
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='用户ID')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, help_text='书籍ID')
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, help_text='标签ID')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    
    class Meta:
        db_table = 'user_book_tags'
        unique_together = ('user', 'book', 'tag')  # 一个用户对一本书的一个标签只能添加一次
        indexes = [
            models.Index(fields=['user_id', 'book_id']),  # 查询特定用户对特定书的标签
        ]


class BookList(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='创建者用户ID')
    title = models.CharField(max_length=200, help_text='书单标题，长度1-200字符')
    description = models.TextField(null=True, blank=True, help_text='书单描述')
    cover_url = models.CharField(max_length=500, null=True, blank=True, help_text='书单封面URL')
    is_public = models.BooleanField(default=True, help_text='是否公开（1=公开，0=私密）')
    like_count = models.IntegerField(default=0, help_text='点赞数')
    view_count = models.IntegerField(default=0, help_text='浏览数')
    book_count = models.IntegerField(default=0, help_text='书籍数量')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'book_lists'


class BookListTag(models.Model):
    """书单标签关系"""
    id = models.BigAutoField(primary_key=True)
    book_list = models.ForeignKey(BookList, on_delete=models.CASCADE, help_text='书单ID')
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, help_text='标签ID')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')

    class Meta:
        db_table = 'book_list_tags'
        unique_together = ('book_list', 'tag')  # 一个书单对一个标签只能添加一次
        indexes = [
            models.Index(fields=['book_list_id']),  # 按书单查询标签
            models.Index(fields=['tag_id']),  # 按标签查询书单
        ]


class BookListItem(models.Model):
    id = models.BigAutoField(primary_key=True)
    book_list = models.ForeignKey(BookList, on_delete=models.CASCADE, help_text='书单ID')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, help_text='书籍ID')
    position = models.IntegerField(default=0, help_text='在书单中的位置（排序用）')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')

    class Meta:
        db_table = 'book_list_items'
        unique_together = ('book_list', 'book')  # 同一本书不能重复添加到同一书单


class BookListCollection(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='收藏用户ID')
    book_list = models.ForeignKey(BookList, on_delete=models.CASCADE, help_text='被收藏的书单ID')
    created_at = models.DateTimeField(auto_now_add=True, help_text='收藏时间')

    class Meta:
        db_table = 'book_list_collections'
        unique_together = ('user', 'book_list')  # 一个用户对一个书单只能收藏一次


class Like(models.Model):
    TARGET_CHOICES = [
        ('review', 'Review'),
        ('book_list', 'BookList'),
        ('comment', 'Comment'),
    ]
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='点赞用户ID')
    target_type = models.CharField(max_length=20, choices=TARGET_CHOICES, help_text='点赞目标类型')
    target_id = models.BigIntegerField(help_text='点赞目标ID')
    created_at = models.DateTimeField(auto_now_add=True, help_text='点赞时间')

    class Meta:
        db_table = 'likes'
        unique_together = ('user', 'target_type', 'target_id')  # 一个用户对同一目标只能点赞一次


# 在 models.py 中修改 Comment 模型
class Comment(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='评论用户ID')
    # 保持原有的 review 字段，但设置为可为空
    review = models.ForeignKey(Review, on_delete=models.CASCADE, null=True, blank=True, help_text='书评ID')
    # 添加新的 book 字段
    book = models.ForeignKey(Book, on_delete=models.CASCADE, null=True, blank=True, help_text='书籍ID')
    content = models.TextField(help_text='评论内容')
    like_count = models.IntegerField(default=0, help_text='点赞数')
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'comments'


# 社交相关的模型
class UserFollow(models.Model):
    """用户关注关系"""
    id = models.BigAutoField(primary_key=True)
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following', help_text='关注者')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers', help_text='被关注者')
    created_at = models.DateTimeField(auto_now_add=True, help_text='关注时间')

    class Meta:
        db_table = 'user_follows'
        unique_together = ('follower', 'following')  # 一个用户对另一个用户只能关注一次

    def save(self, *args, **kwargs):
        if self.follower_id == self.following_id:
            raise ValueError("用户不能关注自己")
        super().save(*args, **kwargs)


class UserInterestVector(models.Model):
    """用户兴趣向量"""
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text='用户ID')
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, help_text='标签ID')
    weight = models.FloatField(default=0.0, help_text='兴趣权重（0-1之间）')
    source_type = models.CharField(
        max_length=20,
        choices=[
            ('explicit_rating', '显式评分'),
            ('review_content', '书评内容'),
            ('book_tags', '书籍标签'),
            ('manual_selection', '手动选择'),
            ('computed', '计算得出')
        ],
        default='computed',
        help_text='权重来源类型'
    )
    created_at = models.DateTimeField(auto_now_add=True, help_text='创建时间')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'user_interest_vectors'
        unique_together = ('user', 'tag')  # 一个用户对一个标签只有一个兴趣权重


class UserCluster(models.Model):
    """用户聚类信息"""
    id = models.BigAutoField(primary_key=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, help_text='用户ID')
    cluster_id = models.IntegerField(help_text='聚类ID')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'user_clusters'
        indexes = [
            models.Index(fields=['cluster_id']),  # 按聚类ID索引
        ]

class ClusterCenter(models.Model):
    """
    聚类中心模型 - 用于记录聚类中心向量，便于冷启动用户快速归类
    """
    id = models.BigAutoField(primary_key=True)
    cluster_id = models.IntegerField(help_text='聚类ID')
    center_vector = models.TextField(help_text='聚类中心向量（逗号分隔的字符串格式）')
    tag_names = models.TextField(help_text='标签名称列表（逗号分隔的字符串格式）')
    updated_at = models.DateTimeField(auto_now=True, help_text='更新时间')

    class Meta:
        db_table = 'cluster_centers'
        indexes = [
            models.Index(fields=['cluster_id']),  # 按聚类ID索引
        ]