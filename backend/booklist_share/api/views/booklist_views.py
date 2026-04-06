import json

from django.db import models
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.utils import timezone
from ..models import Book, BookList, BookListItem, BookListTag, BookTag, Tag, User, Like, BookListCollection
from .common import authenticate_user


@require_http_methods(["GET"])
def search_book_lists(request):
    """搜索书单"""
    q = request.GET.get('q', '').strip()
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)
    
    if not q:
        return JsonResponse({
            'code': 400,
            'message': '搜索关键词不能为空',
            'data': {}
        }, status=400)

    # 构建查询条件，只搜索公开书单
    filters = Q(is_public=True) & (
        Q(title__icontains=q) | Q(description__icontains=q)
    )

    # 查询匹配的书单
    book_lists = BookList.objects.filter(filters).select_related('user').order_by('-created_at')

    # 分页
    paginator = Paginator(book_lists, limit)
    book_lists_page = paginator.get_page(page)
    # 准备响应数据
    book_lists_data = []
    for book_list in book_lists_page:
        avatar_url = book_list.user.avatar_url
        if avatar_url:
            avatar_url = request.build_absolute_uri(avatar_url)
        item_data = {
            'id': book_list.id,
            'title': book_list.title,
            'description': book_list.description,
            'cover_url': request.build_absolute_uri(book_list.cover_url),
            'is_public': book_list.is_public,
            'book_count': book_list.book_count,
            'like_count': book_list.like_count,
            'view_count': book_list.view_count,
            'user': {
                'id': book_list.user.id,
                'username': book_list.user.username,
                'nickname': book_list.user.nickname or book_list.user.username,
                'avatar_url': avatar_url
            },
            'created_at': book_list.created_at.isoformat(),
            'updated_at': book_list.updated_at.isoformat()
        }
        book_lists_data.append(item_data)

    response_data = {
        'book_lists': book_lists_data,
        'pagination': {
            'page': book_lists_page.number,
            'limit': limit,
            'total': paginator.count,
            'total_pages': paginator.num_pages
        }
    }

    return JsonResponse({
        'code': 200,
        'message': '搜索成功',
        'data': response_data
    })


@csrf_exempt
def book_list_handler(request):
    """处理书单列表相关的请求，根据HTTP方法分发处理"""
    if request.method == 'POST':
        return create_book_list(request)
    elif request.method == 'GET':
        # 专门处理公开书单的GET请求
        return get_public_book_lists(request)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def get_public_book_lists(request):
    """获取公开书单"""
    q = request.GET.get('q', '')  # 搜索关键词
    user_id = request.GET.get('user_id', None)  # 筛选特定用户
    sort = request.GET.get('sort', 'latest')  # 排序方式
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 构建查询条件
    filters = Q(is_public=True)
    
    # 搜索功能
    if q:
        filters &= Q(title__icontains=q) | Q(description__icontains=q)
    
    # 用户筛选
    if user_id:
        try:
            user_id = int(user_id)
            filters &= Q(user_id=user_id)
        except ValueError:
            return JsonResponse({
                'code': 400,
                'message': 'user_id 参数无效',
                'data': {}
            }, status=400)
    
    # 查询书单
    book_lists = BookList.objects.filter(filters).select_related('user').order_by('-created_at')

    # 应用排序
    if sort == 'popular':
        # 按书籍数量排序
        book_lists = book_lists.order_by('-book_count', '-created_at')
    elif sort == 'likes':
        # 按点赞数排序
        book_lists = book_lists.order_by('-like_count', '-created_at')
    else:  # 默认 latest
        book_lists = book_lists.order_by('-created_at')

    # 分页
    paginator = Paginator(book_lists, limit)
    book_lists_page = paginator.get_page(page)

    # 准备响应数据
    book_lists_data = []
    for book_list in book_lists_page:
        item_data = {
            'id': book_list.id,
            'title': book_list.title,
            'description': book_list.description,
            'cover_url': request.build_absolute_uri(book_list.cover_url),
            'is_public': book_list.is_public,
            'book_count': book_list.book_count,
            'like_count': book_list.like_count,
            'view_count': book_list.view_count,
            'user': {
                'id': book_list.user.id,
                'username': book_list.user.username,
                'nickname': book_list.user.nickname or book_list.user.username,
                'avatar_url': book_list.user.avatar_url
            },
            'created_at': book_list.created_at.isoformat(),
            'updated_at': book_list.updated_at.isoformat()
        }
        book_lists_data.append(item_data)

    response_data = {
        'book_lists': book_lists_data,
        'pagination': {
            'page': book_lists_page.number,
            'limit': limit,
            'total': paginator.count,
            'total_pages': paginator.num_pages
        }
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': response_data
    })


def create_book_list(request):
    """创建书单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    # 只处理表单上传
    title = request.POST.get('title', '').strip()
    description = request.POST.get('description', '').strip()
    is_public = request.POST.get('is_public', 'true').lower() == 'true'
    cover_file = request.FILES.get('cover')

    if not title:
        return JsonResponse({
            'code': 400,
            'message': '书单标题是必填项',
            'data': {}
        }, status=400)

    if len(title) < 1 or len(title) > 200:
        return JsonResponse({
            'code': 400,
            'message': '书单标题长度必须在1-200个字符之间',
            'data': {}
        }, status=400)

    # 创建书单
    book_list = BookList.objects.create(
        user=user,
        title=title,
        description=description,
        is_public=is_public
    )


    # 如果有封面文件，上传并更新书单
    if cover_file:
        try:
            cover_url = _save_book_list_cover(cover_file, book_list.id)
            book_list.cover_url = cover_url
            book_list.save(update_fields=['cover_url'])
        except ValueError as e:
            # 删除已创建的书单
            book_list.delete()
            return JsonResponse({
                'code': 400,
                'message': str(e),
                'data': {}
            }, status=400)

    response_data = {
        'id': book_list.id,
        'title': book_list.title,
        'description': book_list.description,
        'is_public': book_list.is_public,
        'cover_url': request.build_absolute_uri(book_list.cover_url),
        'created_at': book_list.created_at.isoformat(),
        'updated_at': book_list.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 201,
        'message': '书单创建成功',
        'data': response_data
    })


@require_http_methods(["GET"])
def get_user_book_lists(request):
    """获取用户的书单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    is_public_param = request.GET.get('is_public')
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 构建查询条件
    filters = Q(user=user)
    
    if is_public_param is not None:
        is_public = is_public_param.lower() == 'true'
        filters &= Q(is_public=is_public)

    # 查询书单
    book_lists = BookList.objects.filter(filters).order_by('-created_at')

    # 分页
    paginator = Paginator(book_lists, limit)
    book_lists_page = paginator.get_page(page)

    # 准备响应数据
    book_lists_data = []
    for book_list in book_lists_page:
        item_data = {
            'id': book_list.id,
            'title': book_list.title,
            'description': book_list.description,
            'cover_url': request.build_absolute_uri(book_list.cover_url),
            'is_public': book_list.is_public,
            'book_count': book_list.book_count,
            'like_count': book_list.like_count,
            'view_count': book_list.view_count,
            'created_at': book_list.created_at.isoformat(),
            'updated_at': book_list.updated_at.isoformat()
        }
        book_lists_data.append(item_data)

    response_data = {
        'book_lists': book_lists_data,
        'pagination': {
            'page': book_lists_page.number,
            'limit': limit,
            'total': paginator.count,
            'total_pages': paginator.num_pages
        }
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': response_data
    })


@csrf_exempt
def book_list_detail_handler(request, book_list_id):
    """处理书单详情相关的请求，根据HTTP方法分发处理"""
    if request.method == 'GET':
        return get_book_list_detail(request, book_list_id)
    elif request.method == 'POST':
        return update_book_list(request, book_list_id)
    elif request.method == 'DELETE':
        return delete_book_list(request, book_list_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def get_book_list_detail(request, book_list_id):
    """获取书单详情"""
    try:
        book_list = BookList.objects.select_related('user').get(id=book_list_id)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在',
            'data': {}
        }, status=404)

    # 检查权限：如果是私密书单，只有创建者可以访问
    if not book_list.is_public:
        user = authenticate_user(request)
        if not user or user.id != book_list.user_id:
            # 在拒绝访问的同时返回创建者信息
            creator_data = {
                'id': book_list.user.id,
                'username': book_list.user.username,
                'nickname': book_list.user.nickname or book_list.user.username,
                'avatar_url': request.build_absolute_uri(book_list.user.avatar_url)
            }
            
            return JsonResponse({
                'code': 403,
                'message': '无权限访问私密书单',
                'data': {'creator': creator_data}
            }, status=403)

    # 增加浏览数
    book_list.view_count = F('view_count') + 1
    book_list.save(update_fields=['view_count'])

    # 获取当前用户是否点赞和收藏状态
    user = authenticate_user(request)
    is_liked = False
    is_collected = False
    if user:
        is_liked = Like.objects.filter(
            user=user,
            target_type='book_list',
            target_id=book_list_id
        ).exists()
        
        is_collected = BookListCollection.objects.filter(
            user=user,
            book_list=book_list
        ).exists()

    avatar_url = book_list.user.avatar_url
    if avatar_url:
        avatar_url = request.build_absolute_uri(avatar_url)

    # 获取创建者信息
    creator_data = {
        'id': book_list.user.id,
        'username': book_list.user.username,
        'nickname': book_list.user.nickname or book_list.user.username,
        'avatar_url': avatar_url,
    }

    # 获取书单的标签
    book_list_tags = BookListTag.objects.filter(
        book_list=book_list
    ).select_related('tag').order_by('-tag__usage_count')

    tags_data = []
    for blt in book_list_tags:
        tag_data = {
            'id': blt.tag.id,
            'name': blt.tag.name,
            'is_system': blt.tag.is_system,
            'usage_count': blt.tag.usage_count
        }
        tags_data.append(tag_data)

    response_data = {
        'id': book_list.id,
        'user_id': book_list.user_id,
        'title': book_list.title,
        'description': book_list.description,
        'cover_url': request.build_absolute_uri(book_list.cover_url),
        'is_public': book_list.is_public,
        'book_count': book_list.book_count,
        'like_count': book_list.like_count,
        'view_count': book_list.view_count,
        'creator': creator_data,
        'is_liked': is_liked,
        'is_collected': is_collected,
        'tags': tags_data,  # 新增：返回书单标签
        'created_at': book_list.created_at.isoformat(),
        'updated_at': book_list.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': response_data
    })


def update_book_list(request, book_list_id):
    """更新书单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id, user=user)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在或无权限修改',
            'data': {}
        }, status=404)

    # 只处理表单上传
    title = request.POST.get('title')
    description = request.POST.get('description')
    is_public_str = request.POST.get('is_public')
    cover_file = request.FILES.get('cover')
    
    # 解析布尔值
    if is_public_str is not None:
        is_public = is_public_str.lower() == 'true'
    else:
        is_public = None

    # 更新字段
    if title is not None:
        title = title.strip()
        if len(title) < 1 or len(title) > 200:
            return JsonResponse({
                'code': 400,
                'message': '书单标题长度必须在1-200个字符之间',
                'data': {}
            }, status=400)
        book_list.title = title

    if description is not None:
        book_list.description = description.strip()

    if is_public is not None:
        book_list.is_public = bool(is_public)
    print(request)
    # 如果有封面文件，上传并更新
    if cover_file:
        try:
            # 删除旧封面
            _delete_old_cover(book_list.cover_url)
            # 保存新封面
            cover_url = _save_book_list_cover(cover_file, book_list.id)
            book_list.cover_url = cover_url
        except ValueError as e:
            return JsonResponse({
                'code': 400,
                'message': str(e),
                'data': {}
            }, status=400)

    book_list.save(update_fields=['title', 'description', 'is_public', 'cover_url', 'updated_at'])

    response_data = {
        'id': book_list.id,
        'title': book_list.title,
        'description': book_list.description,
        'is_public': book_list.is_public,
        'cover_url': request.build_absolute_uri(book_list.cover_url),
        'updated_at': book_list.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '更新成功',
        'data': response_data
    })


def delete_book_list(request, book_list_id):
    """删除书单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id, user=user)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在或无权限删除',
            'data': {}
        }, status=404)

    # 删除书单及其相关数据
    book_list.delete()

    return JsonResponse({
        'code': 200,
        'message': '书单已删除',
        'data': {}
    })


@require_http_methods(["GET"])
def get_user_collected_book_lists(request):
    """获取用户收藏的书单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 获取用户收藏的书单
    collected_book_lists = BookListCollection.objects.filter(
        user=user
    ).select_related(
        'book_list', 
        'book_list__user'
    ).order_by('-created_at')

    # 分页
    paginator = Paginator(collected_book_lists, limit)
    collected_page = paginator.get_page(page)

    # 准备响应数据
    book_lists_data = []
    for collection in collected_page:
        book_list = collection.book_list
        item_data = {
            'id': book_list.id,
            'title': book_list.title,
            'description': book_list.description,
            'cover_url': request.build_absolute_uri(book_list.cover_url),
            'is_public': book_list.is_public,
            'book_count': book_list.book_count,
            'like_count': book_list.like_count,
            'view_count': book_list.view_count,
            'user': {
                'id': book_list.user.id,
                'username': book_list.user.username,
                'nickname': book_list.user.nickname or book_list.user.username,
                'avatar_url': book_list.user.avatar_url
            },
            'collected_at': collection.created_at.isoformat(),
            'created_at': book_list.created_at.isoformat(),
            'updated_at': book_list.updated_at.isoformat()
        }
        book_lists_data.append(item_data)

    response_data = {
        'book_lists': book_lists_data,
        'pagination': {
            'page': collected_page.number,
            'limit': limit,
            'total': paginator.count,
            'total_pages': paginator.num_pages
        }
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': response_data
    })


@csrf_exempt
def book_list_books_handler(request, book_list_id):
    """处理书单内书籍的请求，根据HTTP方法分发处理"""
    if request.method == 'GET':
        return get_book_list_books(request, book_list_id)
    elif request.method == 'POST':
        return add_book_to_list(request, book_list_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def get_book_list_books(request, book_list_id):
    """获取书单内的书籍"""
    try:
        book_list = BookList.objects.get(id=book_list_id)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在',
            'data': {}
        }, status=404)

    # 检查权限：如果是私密书单，只有创建者可以访问
    if not book_list.is_public:
        user = authenticate_user(request)
        if not user or user.id != book_list.user_id:
            return JsonResponse({
                'code': 403,
                'message': '无权限访问私密书单',
                'data': {}
            }, status=403)

    # 获取书单内的书籍
    book_items = BookListItem.objects.filter(book_list=book_list).select_related(
        'book'
    ).prefetch_related(
        'book__bookcontributor_set__contributor'  # 修正：使用正确的关系字段
    ).order_by('position')

    books_data = []
    for item in book_items:
        # 获取作者信息 - 使用正确的关系字段
        contributors = item.book.bookcontributor_set.filter(role_type='author')
        authors = [bc.contributor.name for bc in contributors]

        book_data = {
            'item_id': item.id,
            'position': item.position,
            'book': {
                'id': item.book.id,
                'title': item.book.title,
                'author': ', '.join(authors) if authors else '未知作者',
                'cover_url': item.book.cover_url,
                'rating_avg': float(item.book.rating_avg) if item.book.rating_avg else 0.0,
                'rating_count': item.book.rating_count
            },
            'added_at': item.created_at.isoformat()
        }
        books_data.append(book_data)

    response_data = {
        'book_list_id': book_list.id,
        'book_list_title': book_list.title,
        'books': books_data,
        'count': len(books_data)
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': response_data
    })


def add_book_to_list(request, book_list_id):
    """向书单添加书籍"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id, user=user)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在或无权限修改',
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

    book_id = data.get('book_id')
    if not book_id:
        return JsonResponse({
            'code': 400,
            'message': '书籍ID是必填项',
            'data': {}
        }, status=400)

    try:
        book = Book.objects.get(id=book_id)
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    # 检查书籍是否已在书单中
    if BookListItem.objects.filter(book_list=book_list, book=book).exists():
        return JsonResponse({
            'code': 400,
            'message': '书籍已在书单中',
            'data': {}
        }, status=400)

    # 获取位置
    position = data.get('position', None)
    if position is None:
        # 追加到末尾
        max_position = BookListItem.objects.filter(book_list=book_list).aggregate(
            models.Max('position')
        )['position__max'] or -1
        position = max_position + 1
    else:
        # 如果指定了位置，将该位置及之后的项目位置+1
        BookListItem.objects.filter(
            book_list=book_list,
            position__gte=position
        ).update(position=F('position') + 1)

    # 创建书单项
    book_item = BookListItem.objects.create(
        book_list=book_list,
        book=book,
        position=position
    )

    # 更新书单书籍数量
    book_list.book_count = F('book_count') + 1
    book_list.save(update_fields=['book_count'])

    # 分析并更新书单标签
    analyze_and_update_book_list_tags(book_list)

    response_data = {
        'item_id': book_item.id,
        'book_list_id': book_list.id,
        'book_id': book.id,
        'position': position
    }

    return JsonResponse({
        'code': 200,
        'message': '书籍已添加到书单',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["DELETE"])
def book_list_item_handler(request, book_list_id, item_id):
    """处理书单中的具体书籍项（删除）"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id, user=user)
        book_item = BookListItem.objects.get(id=item_id, book_list=book_list)
    except (BookList.DoesNotExist, BookListItem.DoesNotExist):
        return JsonResponse({
            'code': 404,
            'message': '书单或书单项不存在',
            'data': {}
        }, status=404)

    # 删除书单项
    book_item.delete()

    # 更新书单书籍数量
    book_list.book_count = F('book_count') - 1
    book_list.save(update_fields=['book_count'])

    # 分析并更新书单标签
    analyze_and_update_book_list_tags(book_list)

    return JsonResponse({
        'code': 200,
        'message': '书籍已从书单中移除',
        'data': {}
    })


def analyze_and_update_book_list_tags(book_list):
    """
    分析书单中的书籍标签，获取满足条件（数量大于3）的数量最少的两个标签作为书单标签
    """
    from collections import Counter
    
    # 获取书单中所有书籍的ID
    book_ids = BookListItem.objects.filter(book_list=book_list).values_list('book_id', flat=True)
    
    if not book_ids:
        # 书单中没有书籍，不需要更新标签
        return
    
    # 获取这些书籍的所有系统标签
    system_tags = BookTag.objects.filter(
        book_id__in=book_ids,
        tag__is_system=True  # 只考虑系统标签
    ).select_related('tag')
    
    # 统计每个系统标签出现的次数
    tag_counter = Counter()
    for book_tag in system_tags:
        tag_counter[book_tag.tag.id] = tag_counter.get(book_tag.tag.id, 0) + 1
    
    # 找出出现超过3次的标签，并按出现次数升序排序
    common_system_tags_with_counts = [
        (tag_id, count) for tag_id, count in tag_counter.items() 
        if count > 3
    ]
    
    # 按出现次数升序排序
    common_system_tags_with_counts.sort(key=lambda x: x[1])
    
    # 取数量最少的两个标签
    selected_tag_ids = [tag_id for tag_id, count in common_system_tags_with_counts[:2]]
    
    # 获取当前书单已有标签
    current_book_list_tags = set(
        BookListTag.objects.filter(book_list=book_list).values_list('tag_id', flat=True)
    )
    
    # 需要添加的新标签
    tags_to_add = set(selected_tag_ids) - current_book_list_tags
    
    # 添加新标签
    for tag_id in tags_to_add:
        tag = Tag.objects.get(id=tag_id)
        BookListTag.objects.get_or_create(book_list=book_list, tag=tag)
    
    # 需要移除的标签（当前存在但不在新选中的标签中）
    tags_to_remove = current_book_list_tags - set(selected_tag_ids)
    
    # 移除不再需要的标签
    BookListTag.objects.filter(
        book_list=book_list,
        tag_id__in=tags_to_remove
    ).delete()


@csrf_exempt
@require_http_methods(["PUT"])
def reorder_book_in_list(request, book_list_id, item_id):
    """调整书单中书籍的顺序"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id, user=user)
        book_item = BookListItem.objects.get(id=item_id, book_list=book_list)
    except (BookList.DoesNotExist, BookListItem.DoesNotExist):
        return JsonResponse({
            'code': 404,
            'message': '书单或书单项不存在',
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

    new_position = data.get('position')
    if new_position is None:
        return JsonResponse({
            'code': 400,
            'message': '新位置是必填项',
            'data': {}
        }, status=400)

    if new_position < 0:
        return JsonResponse({
            'code': 400,
            'message': '位置不能小于0',
            'data': {}
        }, status=400)

    # 获取当前所有书单项
    all_items = BookListItem.objects.filter(book_list=book_list).order_by('position')
    total_items = all_items.count()

    # 检查新位置是否有效
    if new_position >= total_items:
        new_position = total_items - 1

    # 调整其他书单项的位置
    if new_position < book_item.position:
        # 向前移动，将介于新位置和当前位置之间的项目位置+1
        BookListItem.objects.filter(
            book_list=book_list,
            position__gte=new_position,
            position__lt=book_item.position
        ).update(position=F('position') + 1)
    elif new_position > book_item.position:
        # 向后移动，将介于当前位置和新位置之间的项目位置-1
        BookListItem.objects.filter(
            book_list=book_list,
            position__gt=book_item.position,
            position__lte=new_position
        ).update(position=F('position') - 1)

    # 更新当前项目的最新位置
    book_item.position = new_position
    book_item.save(update_fields=['position'])

    response_data = {
        'item_id': book_item.id,
        'book_list_id': book_list.id,
        'new_position': new_position
    }

    return JsonResponse({
        'code': 200,
        'message': '书籍顺序已调整',
        'data': response_data
    })


@require_http_methods(["GET"])
def check_user_collection_status(request, book_list_id):
    """检查用户是否收藏了指定书单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在',
            'data': {}
        }, status=404)

    # 检查用户是否收藏了此书单
    is_collected = BookListCollection.objects.filter(
        user=user,
        book_list=book_list
    ).exists()

    response_data = {
        'book_list_id': book_list.id,
        'is_collected': is_collected
    }

    return JsonResponse({
        'code': 200,
        'message': '获取收藏状态成功',
        'data': response_data
    })

@csrf_exempt
def book_list_like_handler(request, book_list_id):
    """处理书单点赞/取消点赞"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在',
            'data': {}
        }, status=404)

    if request.method == 'POST':
        # 点赞
        like, created = Like.objects.get_or_create(
            user=user,
            target_type='book_list',
            target_id=book_list_id
        )

        if created:
            # 增加书单点赞数
            book_list.like_count = F('like_count') + 1
            book_list.save(update_fields=['like_count'])

            response_data = {
                'book_list_id': book_list.id,
                'is_liked': True,
                'like_count': book_list.like_count
            }

            return JsonResponse({
                'code': 200,
                'message': '点赞成功',
                'data': response_data
            })
        else:
            # 已经点赞过
            response_data = {
                'book_list_id': book_list.id,
                'is_liked': True,
                'like_count': book_list.like_count
            }

            return JsonResponse({
                'code': 200,
                'message': '已经点赞过',
                'data': response_data
            })

    elif request.method == 'DELETE':
        # 取消点赞
        try:
            like = Like.objects.get(
                user=user,
                target_type='book_list',
                target_id=book_list_id
            )
            like.delete()

            # 减少书单点赞数
            book_list.like_count = F('like_count') - 1
            book_list.save(update_fields=['like_count'])

            response_data = {
                'book_list_id': book_list.id,
                'is_liked': False,
                'like_count': book_list.like_count
            }

            return JsonResponse({
                'code': 200,
                'message': '已取消点赞',
                'data': response_data
            })
        except Like.DoesNotExist:
            return JsonResponse({
                'code': 400,
                'message': '未点赞过该书单',
                'data': {}
            }, status=400)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


@csrf_exempt
def book_list_collect_handler(request, book_list_id):
    """处理书单收藏/取消收藏"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        book_list = BookList.objects.get(id=book_list_id)
    except BookList.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书单不存在',
            'data': {}
        }, status=404)

    if request.method == 'POST':
        # 收藏
        collection, created = BookListCollection.objects.get_or_create(
            user=user,
            book_list=book_list
        )

        if created:
            response_data = {
                'book_list_id': book_list.id,
                'is_collected': True
            }

            return JsonResponse({
                'code': 200,
                'message': '收藏成功',
                'data': response_data
            })
        else:
            # 已经收藏过
            response_data = {
                'book_list_id': book_list.id,
                'is_collected': True
            }

            return JsonResponse({
                'code': 200,
                'message': '已经收藏过',
                'data': response_data
            })

    elif request.method == 'DELETE':
        # 取消收藏
        try:
            collection = BookListCollection.objects.get(
                user=user,
                book_list=book_list
            )
            collection.delete()

            response_data = {
                'book_list_id': book_list.id,
                'is_collected': False
            }

            return JsonResponse({
                'code': 200,
                'message': '已取消收藏',
                'data': response_data
            })
        except BookListCollection.DoesNotExist:
            return JsonResponse({
                'code': 400,
                'message': '未收藏过该书单',
                'data': {}
            }, status=400)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def _save_book_list_cover(cover_file, book_list_id):
    """保存书单封面文件并返回URL"""
    from django.conf import settings
    from PIL import Image
    import os
    import uuid
    
    # 检查文件类型
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif']
    extension = '.' + cover_file.name.lower().split('.')[-1]
    print(extension)
    if extension not in allowed_extensions:
        raise ValueError('不支持的文件类型')

    # 检查文件大小 (最大5MB)
    max_size = 5 * 1024 * 1024
    if cover_file.size > max_size:
        raise ValueError('文件过大，最大支持5MB')

    # 生成唯一文件名
    unique_id = str(uuid.uuid4())[:8]  # 使用UUID的一部分确保唯一性
    cover_filename = f"booklist_{book_list_id}_{unique_id}{extension}"
    print(cover_filename)
    # 创建存储目录
    cover_dir = os.path.join(settings.MEDIA_ROOT, 'booklist_covers')
    os.makedirs(cover_dir, exist_ok=True)

    # 保存文件
    file_path = os.path.join(cover_dir, cover_filename)
    with open(file_path, 'wb+') as destination:
        for chunk in cover_file.chunks():
            destination.write(chunk)

    # 调整图片尺寸（可选）
    try:
        img = Image.open(file_path)
        img.thumbnail((400, 600))  # 设置合适的缩略图尺寸
        img.save(file_path)
    except Exception:
        # 如果调整尺寸失败，继续执行
        pass

    # 返回封面URL
    return f"{settings.MEDIA_URL}booklist_covers/{cover_filename}"


def _delete_old_cover(cover_url):
    """删除旧封面文件"""
    if cover_url:
        from django.conf import settings
        import os
        
        # 从 cover_url 提取相对路径部分
        cover_relative_path = cover_url.replace(settings.MEDIA_URL, '', 1)
        old_cover_path = os.path.join(settings.MEDIA_ROOT, cover_relative_path)
        
        # 检查并删除旧封面文件
        if os.path.exists(old_cover_path):
            try:
                os.remove(old_cover_path)
            except OSError as e:
                # 记录错误日志，但不中断后续流程
                print(f"删除旧封面文件失败: {e}")