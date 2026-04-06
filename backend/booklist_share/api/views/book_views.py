from datetime import datetime
import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.utils import timezone
from ..models import Book, Tag, BookTag, Contributor, BookContributor, UserBookRelation, UserBookTag
from .common import authenticate_user, get_book_info_from_douban


def parse_publish_date(date_str):
    """
    解析出版日期字符串，支持多种格式
    """
    if not date_str:
        return None
    
    # 尝试解析不同格式的日期
    date_formats = [
        '%Y-%m-%d',
        '%Y/%m/%d',
        '%Y年%m月%d日',
        '%Y-%m',
        '%Y/%m',
        '%Y'
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    
    # 如果所有格式都失败，返回None
    return None

@require_http_methods(["GET"])
def search_books(request):
    """搜索书籍"""
    query = request.GET.get('q', '').strip()
    tag = request.GET.get('tag', '').strip()
    author = request.GET.get('author', '').strip()
    publisher = request.GET.get('publisher', '').strip()
    sort = request.GET.get('sort', 'popular')  # 默认按热度排序
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)  # 最大限制为100

    # 构建查询条件
    filters = Q()

    # 搜索关键词（书名、副标题、原书名）
    if query:
        filters &= (Q(title__icontains=query) | 
                   Q(subtitle__icontains=query) | 
                   Q(original_title__icontains=query))

    # 标签筛选
    if tag:
        filters &= Q(booktag__tag__name__icontains=tag)

    # 作者筛选
    if author:
        filters &= Q(bookcontributor__contributor__name__icontains=author) & Q(bookcontributor__role_type='author')

    # 出版社筛选
    if publisher:
        filters &= Q(publisher__icontains=publisher)

    # 查询书籍并应用筛选条件
    books = Book.objects.filter(filters).distinct()

    # 排序
    if sort == 'rating':
        books = books.order_by('-rating_avg', '-rating_count')
    elif sort == 'publish_date':  # 按出版时间排序
        books = books.order_by('-publish_date')
    elif sort == 'popular':  # 按热度排序（想读+在读+已读总数）
        books = books.extra(select={
            'total_count': 'want_read_count + reading_count + read_count'
        }).order_by('-total_count', '-rating_avg')
    else:
        # 默认排序
        books = books.order_by('-rating_avg', '-rating_count')

    # 分页
    paginator = Paginator(books, limit)
    books_page = paginator.get_page(page)

    # 准备响应数据
    books_data = []
    for book in books_page:
        # 获取作者信息
        contributors = BookContributor.objects.filter(
            book=book
        ).select_related('contributor')
        authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
        translators = [bc.contributor.name for bc in contributors if bc.role_type == 'translator']

        # 计算总人数
        total_count = book.want_read_count + book.reading_count + book.read_count

        book_data = {
            'id': book.id,
            'title': book.title,
            'subtitle': book.subtitle,
            'author': ', '.join(authors),
            'publisher': book.publisher,
            'cover_url': book.cover_url,
            'rating_avg': float(book.rating_avg),
            'rating_count': book.rating_count,
            'want_read_count': book.want_read_count,
            'reading_count': book.reading_count,
            'read_count': book.read_count,
            'total_count': total_count,  # 添加total_count字段
            'tags': [bt.tag.name for bt in BookTag.objects.filter(book=book)]
        }
        books_data.append(book_data)

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': books_data,  # 直接返回书籍数组
        'pagination': {
            'page': books_page.number,
            'limit': limit,
            'total': paginator.count,
            'total_pages': paginator.num_pages
        }
    })


@require_http_methods(["GET"])
def get_book_detail(request, book_id):
    """获取书籍详细信息"""
    user = authenticate_user(request)  # 获取当前认证用户
    
    try:
        book = Book.objects.prefetch_related('bookcontributor_set__contributor').get(id=book_id)
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    # 获取作者和译者信息
    contributors = BookContributor.objects.filter(
        book=book
    ).select_related('contributor')
    authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
    translators = [bc.contributor.name for bc in contributors if bc.role_type == 'translator']

    # 获取标签 - 修复：包含 usage_count
    book_tags = BookTag.objects.filter(book=book).select_related('tag')
    tag_list = [{
        'id': bt.tag.id, 
        'name': bt.tag.name, 
        'usage_count': bt.tag.usage_count  # 添加 usage_count
    } for bt in book_tags]

    # 计算总人数
    total_count = book.want_read_count + book.reading_count + book.read_count

    # 获取用户的阅读状态
    user_reading_status = None
    user_rating = None
    user_relation_id = None  # 添加用户关系ID
    if user:
        try:
            user_relation = UserBookRelation.objects.get(user=user, book=book)
            user_reading_status = user_relation.status
            user_rating = float(user_relation.rating) if user_relation.rating is not None else None
            user_relation_id = user_relation.id  # 获取关系ID
        except UserBookRelation.DoesNotExist:
            pass  # 用户没有阅读记录

    book_data = {
        'id': book.id,
        'isbn': book.isbn,
        'isbn13': book.isbn13,
        'title': book.title,
        'subtitle': book.subtitle,
        'original_title': book.original_title,
        'author': authors,  # 返回数组而不是字符串
        'translator': translators,  # 返回数组而不是字符串
        'publisher': book.publisher,
        'publish_date': book.publish_date.isoformat() if book.publish_date else None,
        'cover_url': book.cover_url,
        'summary': book.summary,
        'catalog': book.catalog,
        'rating_avg': float(book.rating_avg),
        'rating_count': book.rating_count,
        'review_count': book.review_count,
        'want_read_count': book.want_read_count,
        'reading_count': book.reading_count,
        'read_count': book.read_count,
        'total_count': total_count,  # 添加 total_count
        'tags': tag_list,
        'created_at': book.created_at.isoformat(),
        'updated_at': book.updated_at.isoformat(),
        # 添加用户阅读信息
        'user_reading_status': user_reading_status,  # 用户的阅读状态
        'user_rating': user_rating,  # 用户的评分
        'user_relation_id': user_relation_id  # 用户与该书的关系ID
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': book_data
    })


@require_http_methods(["GET"])
def get_book_by_isbn(request, isbn):
    """通过ISBN获取书籍信息"""
    # 先检查本地数据库
    try:
        book = Book.objects.prefetch_related('booktag_set__tag').get(
            Q(isbn=isbn) | Q(isbn13=isbn)
        )
        
        # 获取贡献者信息
        contributors = BookContributor.objects.filter(book=book).select_related('contributor')
        authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
        translators = [bc.contributor.name for bc in contributors if bc.role_type == 'translator']

        # 获取标签信息
        tags = [bt.tag.name for bt in book.booktag_set.all()]

        # 计算总人数
        total_count = book.want_read_count + book.reading_count + book.read_count

        book_data = {
            'id': book.id,
            'isbn': book.isbn,
            'isbn13': book.isbn13,
            'title': book.title,
            'subtitle': book.subtitle,
            'author': authors,
            'publisher': book.publisher,
            'publish_date': book.publish_date.isoformat() if book.publish_date else None,
            'cover_url': book.cover_url,
            'summary': book.summary,
            'rating_avg': float(book.rating_avg),
            'rating_count': book.rating_count,
            'is_from_api': False
        }

        return JsonResponse({
            'code': 200,
            'message': '获取成功',
            'data': book_data
        })
    except Book.DoesNotExist:
        # 本地数据库中没有，尝试从外部API获取
        book_data = get_book_info_from_douban(isbn)
        if book_data:
            # 保存到数据库
            book = Book.objects.create(
                isbn=book_data.get('isbn10'),  # 使用isbn10作为isbn字段
                isbn13=book_data.get('isbn13'),
                title=book_data.get('title', ''),
                subtitle=book_data.get('subtitle', ''),
                original_title=book_data.get('origin_title', ''),
                publisher=book_data.get('publisher', ''),
                publish_date=parse_publish_date(book_data.get('pubdate', '')),
                cover_url=book_data.get('image', ''),  # 使用image作为封面
                summary=book_data.get('summary', ''),
                catalog=book_data.get('catalog', ''),
                rating_avg=float(book_data.get('rating', {}).get('average', 0) or 0),
                rating_count=int(book_data.get('rating', {}).get('numRaters', 0) or 0),
                metadata_fetched_at=timezone.now()
            )

            # 创建贡献者信息
            for author_name in book_data.get('author', []):
                contributor, created = Contributor.objects.get_or_create(name=author_name)
                BookContributor.objects.get_or_create(
                    book=book,
                    contributor=contributor,
                    role_type='author'
                )

            for translator_name in book_data.get('translator', []):
                contributor, created = Contributor.objects.get_or_create(name=translator_name)
                BookContributor.objects.get_or_create(
                    book=book,
                    contributor=contributor,
                    role_type='translator'
                )

            # 处理标签
            if 'tags' in book_data and book_data['tags']:
                for tag_info in book_data['tags']:
                    # 标签可能是字典或列表格式
                    if isinstance(tag_info, dict):
                        tag_name = tag_info.get('name', '')
                    elif isinstance(tag_info, list) and len(tag_info) > 0:
                        tag_name = tag_info[0]
                    else:
                        tag_name = str(tag_info)
                    
                    if tag_name:
                        tag, created = Tag.objects.get_or_create(name=tag_name)
                        BookTag.objects.get_or_create(book=book, tag=tag, source='api')

            # 重新获取完整的书籍数据
            contributors = BookContributor.objects.filter(book=book).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
            
            book_response = {
                'id': book.id,
                'isbn': book.isbn,
                'isbn13': book.isbn13,
                'title': book.title,
                'subtitle': book.subtitle,
                'author': authors,
                'publisher': book.publisher,
                'publish_date': book.publish_date.isoformat() if book.publish_date else None,
                'cover_url': book.cover_url,
                'summary': book.summary,
                'rating_avg': float(book.rating_avg),
                'rating_count': book.rating_count,
                'is_from_api': True
            }

            return JsonResponse({
                'code': 200,
                'message': '获取成功',
                'data': book_response
            })
        else:
            return JsonResponse({
                'code': 404,
                'message': '未找到对应ISBN的书籍',
                'data': {}
            }, status=404)

@csrf_exempt
def book_tags_handler(request, book_id):
    """处理书籍标签相关的请求，根据HTTP方法分发处理"""
    if request.method == 'GET':
        return get_book_tags(request, book_id)
    elif request.method == 'POST':
        return add_book_tag(request, book_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)

@require_http_methods(["GET"])
def get_book_tags(request, book_id):
    """获取书籍标签"""
    try:
        book = Book.objects.get(id=book_id)
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    # 获取标签
    tags = BookTag.objects.filter(book=book).select_related('tag')
    
    # 检查当前用户是否已认证，以确定 is_user_tagged 字段的值
    current_user = authenticate_user(request)
    tag_list = []
    
    for bt in tags:
        # 检查当前用户是否为此书添加了这个标签
        is_user_tagged = False
        if current_user:
            # 检查用户-书籍-标签关系是否存在
            is_user_tagged = UserBookTag.objects.filter(
                user=current_user,
                book=book,
                tag=bt.tag
            ).exists()
        
        tag_data = {
            'id': bt.tag.id,
            'name': bt.tag.name,
            'is_system': bt.tag.is_system,
            'usage_count': bt.tag.usage_count,
            'is_user_tagged': is_user_tagged
        }
        tag_list.append(tag_data)

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': tag_list  # 直接返回标签数组
    })


@csrf_exempt
@require_http_methods(["POST"])
def add_book_tag(request, book_id):
    """为书籍添加标签"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book = Book.objects.get(id=book_id)
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    if 'tag_name' not in data:
        return JsonResponse({
            'code': 400,
            'message': '标签名称是必填字段',
            'data': {}
        }, status=400)

    tag_name = data['tag_name'].strip()
    
    # 验证标签名称
    if not tag_name or len(tag_name) < 1 or len(tag_name) > 20:
        return JsonResponse({
            'code': 400,
            'message': '标签名称长度必须在1-20个字符之间',
            'data': {}
        }, status=400)

    # 检查用户为该书添加的标签数量（限制最多5个自定义标签）
    user_tag_count = UserBookTag.objects.filter(
        user=user,
        book=book
    ).count()
    
    if user_tag_count >= 5:
        return JsonResponse({
            'code': 400,
            'message': '每本书最多只能添加5个自定义标签',
            'data': {}
        }, status=400)

    # 创建或获取标签
    tag, created = Tag.objects.get_or_create(name=tag_name, defaults={'is_system': False})
    
    # 如果是新创建的标签，增加使用次数
    if created:
        tag.usage_count = 1
        tag.save(update_fields=['usage_count'])
    else:
        # 如果不是新标签，增加使用次数
        tag.usage_count = F('usage_count') + 1
        tag.save(update_fields=['usage_count'])

    # 创建书籍-标签关联
    book_tag, created = BookTag.objects.get_or_create(
        book=book,
        tag=tag,
        defaults={'source': 'user_generated'}
    )

    # 创建用户-书籍-标签关系
    user_book_tag, created = UserBookTag.objects.get_or_create(
        user=user,
        book=book,
        tag=tag
    )

    # 注意：不再更新book的tag_count字段，因为该字段在模型中不存在
    
    response_data = {
        'id': tag.id,
        'name': tag.name,
        'is_system': tag.is_system,
        'usage_count': tag.usage_count,
        'created_at': timezone.now().isoformat()  # 添加创建时间字段
    }

    return JsonResponse({
        'code': 201,  # 按照API文档要求返回201状态码
        'message': '标签添加成功',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_book_tag(request, book_id, tag_id):
    """删除书籍标签"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book = Book.objects.get(id=book_id)
        tag = Tag.objects.get(id=tag_id)
    except (Book.DoesNotExist, Tag.DoesNotExist):
        return JsonResponse({
            'code': 404,
            'message': '书籍或标签不存在',
            'data': {}
        }, status=404)

    try:
        book_tag = BookTag.objects.get(book=book, tag=tag)
        
        # 检查是否是用户自定义标签
        if book_tag.source != 'user_generated':
            return JsonResponse({
                'code': 400,
                'message': '只能删除用户自定义标签',
                'data': {}
            }, status=400)
        
        # 检查用户是否有权限删除此标签（即用户是否添加了此标签）
        user_book_tag = UserBookTag.objects.get(user=user, book=book, tag=tag)
        
        # 删除用户-书籍-标签关系
        user_book_tag.delete()
        
        # 删除书籍-标签关联
        book_tag.delete()
        
        # 减少标签使用次数
        tag.usage_count = F('usage_count') - 1
        tag.save(update_fields=['usage_count'])
        
        # 如果使用次数为0，删除标签
        if tag.usage_count <= 0:
            tag.delete()
        
    except BookTag.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '标签与书籍未关联',
            'data': {}
        }, status=404)
    except UserBookTag.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户未为此书添加此标签',
            'data': {}
        }, status=404)

    # 统计剩余标签数量
    remaining_tags = BookTag.objects.filter(book=book).count()

    response_data = {
        'tag_id': tag.id,
        'remaining_tags': remaining_tags
    }

    return JsonResponse({
        'code': 200,
        'message': '标签删除成功',
        'data': response_data
    })


@require_http_methods(["GET"])
def search_tags(request):
    """搜索标签"""
    query = request.GET.get('q', '').strip()
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)  # 最大限制为100

    # 构建查询条件
    filters = Q()
    
    # 模糊搜索标签名称
    if query:
        filters &= Q(name__icontains=query)

    # 查询标签并按使用次数排序
    tags = Tag.objects.filter(filters).order_by('-usage_count')

    # 分页
    paginator = Paginator(tags, limit)
    tags_page = paginator.get_page(page)

    # 准备响应数据
    tags_data = []
    for tag in tags_page:
        tag_data = {
            'id': tag.id,
            'name': tag.name,
            'usage_count': tag.usage_count,
            'is_system': tag.is_system
        }
        tags_data.append(tag_data)

    return JsonResponse({
        'code': 200,
        'message': '搜索成功',
        'data': tags_data,  # 直接返回标签数组
        'pagination': {
            'page': tags_page.number,
            'limit': limit,
            'total': paginator.count,
            'total_pages': paginator.num_pages
        }
    })