from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.utils import timezone
from django.db import transaction
import json
from .common import authenticate_user
from ..models import User, Book, Review, Comment, Like, UserBookRelation


@csrf_exempt
def review_handler(request):
    """处理书评相关的请求，根据HTTP方法分发处理"""
    if request.method == 'POST':
        return create_review(request)
    elif request.method == 'GET':
        # GET请求需要带review_id，所以不应该在这个处理函数中处理
        return JsonResponse({
            'code': 405,
            'message': '方法不允许，请使用 /api/v1/reviews/{id} 获取书评详情',
            'data': {}
        }, status=405)
    elif request.method == 'PUT':
        return JsonResponse({
            'code': 405,
            'message': '方法不允许，请使用 /api/v1/reviews/{id} 修改书评',
            'data': {}
        }, status=405)
    elif request.method == 'DELETE':
        return JsonResponse({
            'code': 405,
            'message': '方法不允许，请使用 /api/v1/reviews/{id} 删除书评',
            'data': {}
        }, status=405)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


@csrf_exempt
def review_detail_handler(request, review_id):
    """处理特定书评的请求，根据HTTP方法分发处理"""
    if request.method == 'GET':
        return get_review_detail(request, review_id)
    elif request.method == 'PUT':
        return update_review(request, review_id)
    elif request.method == 'DELETE':
        return delete_review(request, review_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


@csrf_exempt
def review_like_handler(request, review_id):
    """处理书评点赞相关的请求，根据HTTP方法分发处理"""
    if request.method == 'POST':
        return like_review(request, review_id)
    elif request.method == 'DELETE':
        return unlike_review(request, review_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


@csrf_exempt
def review_comment_handler(request, review_id):
    """处理书评评论相关的请求，根据HTTP方法分发处理"""
    if request.method == 'POST':
        return create_comment(request, review_id)
    elif request.method == 'GET':
        return get_comments(request, review_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


@csrf_exempt
@require_http_methods(["POST"])
def create_review(request):
    """发布书评"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    required_fields = ['book_id', 'content']
    for field in required_fields:
        if field not in data:
            return JsonResponse({
                'code': 400,
                'message': f'{field} 是必填字段',
                'data': {}
            }, status=400)

    try:
        book = Book.objects.get(id=data['book_id'])
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    # 检查用户是否已经为这本书发布过书评
    if Review.objects.filter(user=user, book=book).exists():
        return JsonResponse({
            'code': 409,
            'message': '您已经为此书发布过书评',
            'data': {}
        }, status=409)

    # 创建书评
    review = Review.objects.create(
        user=user,
        book=book,
        title=data.get('title', ''),
        content=data.get('content', ''),
        is_spoiler=data.get('is_spoiler', False),
        is_public=data.get('is_public', True),
        word_count=len(data.get('content', ''))
    )

    # 增加书籍的书评数量
    book.review_count = F('review_count') + 1
    book.save(update_fields=['review_count'])

    # 准备响应数据
    response_data = _build_review_detail_data(review, user)

    return JsonResponse({
        'code': 201,
        'message': '书评发布成功',
        'data': response_data
    })


def get_my_reviews(request):
    """获取我的书评列表"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    # 获取查询参数
    is_public = request.GET.get('is_public')
    book_id = request.GET.get('book_id')
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 构建查询条件
    filters = Q(user=user)

    if is_public is not None:
        filters &= Q(is_public=(is_public.lower() == 'true'))

    if book_id:
        filters &= Q(book_id=book_id)

    # 查询书评
    reviews = Review.objects.filter(filters).select_related('book').order_by('-created_at')

    # 分页
    paginator = Paginator(reviews, limit)
    reviews_page = paginator.get_page(page)

    # 准备响应数据
    reviews_data = []
    for review in reviews_page:
        # 尝试获取用户对该书的评分
        try:
            user_relation = UserBookRelation.objects.get(user=user, book=review.book)
            rating = float(user_relation.rating) if user_relation.rating else None
        except UserBookRelation.DoesNotExist:
            rating = None

        review_data = {
            'id': review.id,
            'book_id': review.book_id,
            'title': review.title,
            'content': review.content[:200] + '...' if len(review.content) > 200 else review.content,
            'is_spoiler': review.is_spoiler,
            'is_public': review.is_public,
            'like_count': review.like_count,
            'comment_count': review.comment_count,
            'rating': rating,
            'created_at': review.created_at.isoformat(),
            'book': {
                'id': review.book.id,
                'title': review.book.title,
                'cover_url': review.book.cover_url
            }
        }
        reviews_data.append(review_data)

    response_data = {
        'reviews': reviews_data,
        'pagination': {
            'page': reviews_page.number,
            'limit': limit,
            'total': paginator.count
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


def get_review_detail(request, review_id):
    """获取书评详情"""
    try:
        review = Review.objects.select_related('user', 'book').get(id=review_id)
    except Review.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书评不存在',
            'data': {}
        }, status=404)

    if not review.is_public and review.user != request.user:
        return JsonResponse({
            'code': 403,
            'message': '书评为私密',
            'data': {}
        }, status=403)

    # 检查用户是否登录以获取额外信息
    current_user = authenticate_user(request)

    response_data = _build_review_detail_data(review, current_user)

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


def _build_review_detail_data(review, current_user=None):
    """构建书评详情数据"""
    # 获取用户对该书的评分（如果有）
    my_rating = None
    if current_user:
        try:
            user_relation = UserBookRelation.objects.get(user=current_user, book=review.book)
            my_rating = float(user_relation.rating) if user_relation.rating else None
        except UserBookRelation.DoesNotExist:
            pass

    # 检查当前用户是否点赞了这条书评
    is_liked = False
    if current_user:
        is_liked = Like.objects.filter(
            user=current_user,
            target_type='review',
            target_id=review.id
        ).exists()

    return {
        'id': review.id,
        'user_id': review.user.id,
        'book_id': review.book.id,
        'title': review.title,
        'content': review.content,
        'is_spoiler': review.is_spoiler,
        'is_public': review.is_public,
        'like_count': review.like_count,
        'comment_count': review.comment_count,
        'word_count': review.word_count,
        'created_at': review.created_at.isoformat(),
        'updated_at': review.updated_at.isoformat(),
        'user': {
            'id': review.user.id,
            'username': review.user.username,
            'nickname': review.user.nickname,
            'avatar_url': review.user.avatar_url
        },
        'book': {
            'id': review.book.id,
            'title': review.book.title,
            'author': [bc.contributor.name for bc in review.book.bookcontributor_set.filter(role_type='author')],
            'cover_url': review.book.cover_url
        },
        'is_liked': is_liked,
        'my_rating': my_rating
    }


@csrf_exempt
@require_http_methods(["PUT"])
def update_review(request, review_id):
    """修改书评"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        review = Review.objects.get(id=review_id)
    except Review.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书评不存在',
            'data': {}
        }, status=404)

    if review.user != user:
        return JsonResponse({
            'code': 403,
            'message': '无权限修改此书评',
            'data': {}
        }, status=403)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    # 更新字段
    update_fields = []
    if 'title' in data:
        review.title = data['title']
        update_fields.append('title')

    if 'content' in data:
        review.content = data['content']
        review.word_count = len(data['content'])
        update_fields.extend(['content', 'word_count'])

    if 'is_spoiler' in data:
        review.is_spoiler = data['is_spoiler']
        update_fields.append('is_spoiler')

    if 'is_public' in data:
        review.is_public = data['is_public']
        update_fields.append('is_public')

    if not update_fields:
        return JsonResponse({
            'code': 400,
            'message': '请至少提供一个要更新的字段',
            'data': {}
        }, status=400)

    review.save(update_fields=update_fields)

    response_data = {
        'id': review.id,
        'title': review.title,
        'content': review.content,
        'is_spoiler': review.is_spoiler,
        'is_public': review.is_public,
        'word_count': review.word_count,
        'updated_at': review.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '书评更新成功',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_review(request, review_id):
    """删除书评"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        review = Review.objects.get(id=review_id)
    except Review.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书评不存在',
            'data': {}
        }, status=404)

    if review.user != user:
        return JsonResponse({
            'code': 403,
            'message': '无权限删除此书评',
            'data': {}
        }, status=403)

    # 保存相关信息用于响应
    book_id = review.book_id
    
    # 删除书评
    review.delete()

    # 减少书籍的书评数量
    book = Book.objects.get(id=book_id)
    book.review_count = F('review_count') - 1
    book.save(update_fields=['review_count'])

    response_data = {
        'id': review_id,
        'book_id': book_id
    }

    return JsonResponse({
        'code': 200,
        'message': '书评已删除',
        'data': response_data
    })


def get_book_reviews(request, book_id):
    """获取书籍书评列表"""
    try:
        book = Book.objects.get(id=book_id)
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    # 获取查询参数
    sort = request.GET.get('sort', 'latest')  # latest, popular, rating
    has_spoiler = request.GET.get('has_spoiler')
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 构建查询条件
    filters = Q(book=book, is_public=True)

    if has_spoiler is not None:
        filters &= Q(is_spoiler=(has_spoiler.lower() == 'true'))

    # 查询书评
    reviews = Review.objects.filter(filters).select_related('user').order_by('-created_at')

    # 排序
    if sort == 'popular':
        reviews = reviews.order_by('-like_count', '-created_at')
    elif sort == 'rating':
        # 需要通过用户书籍关系获取评分信息
        reviews_with_rating = []
        for review in reviews:
            try:
                relation = UserBookRelation.objects.get(user=review.user, book=book)
                review.my_rating = relation.rating
                reviews_with_rating.append(review)
            except UserBookRelation.DoesNotExist:
                continue
        reviews = sorted(reviews_with_rating, key=lambda x: x.my_rating or 0, reverse=True)
    else:  # 默认按最新排序
        reviews = reviews.order_by('-created_at')

    # 分页
    paginator = Paginator(reviews, limit)
    reviews_page = paginator.get_page(page)

    # 准备响应数据
    reviews_data = []
    for review in reviews_page:
        review_data = {
            'id': review.id,
            'user_id': review.user.id,
            'title': review.title,
            'content': review.content[:200] + '...' if len(review.content) > 200 else review.content,
            'is_spoiler': review.is_spoiler,
            'like_count': review.like_count,
            'comment_count': review.comment_count,
            'rating': getattr(review, 'my_rating', None),
            'word_count': review.word_count,
            'created_at': review.created_at.isoformat(),
            'user': {
                'id': review.user.id,
                'username': review.user.username,
                'nickname': review.user.nickname,
                'avatar_url': review.user.avatar_url
            }
        }
        reviews_data.append(review_data)

    response_data = {
        'reviews': reviews_data,
        'pagination': {
            'page': reviews_page.number,
            'limit': limit,
            'total': paginator.count,
            'total_pages': paginator.num_pages
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


def get_user_reviews(request, user_id):
    """获取用户书评列表"""
    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户不存在',
            'data': {}
        }, status=404)

    # 获取查询参数
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 查询该用户公开的书评
    reviews = Review.objects.filter(
        user=target_user,
        is_public=True
    ).select_related('book').order_by('-created_at')

    # 分页
    paginator = Paginator(reviews, limit)
    reviews_page = paginator.get_page(page)

    # 准备响应数据
    reviews_data = []
    for review in reviews_page:
        try:
            relation = UserBookRelation.objects.get(user=target_user, book=review.book)
            rating = float(relation.rating) if relation.rating else None
        except UserBookRelation.DoesNotExist:
            rating = None

        review_data = {
            'id': review.id,
            'book_id': review.book_id,
            'title': review.title,
            'is_spoiler': review.is_spoiler,
            'like_count': review.like_count,
            'rating': rating,
            'created_at': review.created_at.isoformat(),
            'book': {
                'id': review.book.id,
                'title': review.book.title,
                'cover_url': review.book.cover_url
            }
        }
        reviews_data.append(review_data)

    response_data = {
        'reviews': reviews_data,
        'pagination': {
            'page': reviews_page.number,
            'limit': limit,
            'total': paginator.count
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["POST"])
def like_review(request, review_id):
    """点赞书评"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        review = Review.objects.get(id=review_id)
    except Review.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书评不存在',
            'data': {}
        }, status=404)

    # 检查是否已点赞
    like_exists = Like.objects.filter(
        user=user,
        target_type='review',
        target_id=review_id
    ).exists()

    if like_exists:
        return JsonResponse({
            'code': 400,
            'message': '已点赞过该书评',
            'data': {}
        }, status=400)

    # 创建点赞记录
    with transaction.atomic():
        like = Like.objects.create(
            user=user,
            target_type='review',
            target_id=review_id
        )
        
        # 增加书评的点赞数
        review.like_count = F('like_count') + 1
        review.save(update_fields=['like_count'])

    response_data = {
        'is_liked': True,
        'like_count': review.like_count
    }

    return JsonResponse({
        'code': 200,
        'message': '点赞成功',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["DELETE"])
def unlike_review(request, review_id):
    """取消点赞书评"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        review = Review.objects.get(id=review_id)
    except Review.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书评不存在',
            'data': {}
        }, status=404)

    # 检查是否已点赞
    try:
        like = Like.objects.get(
            user=user,
            target_type='review',
            target_id=review_id
        )
    except Like.DoesNotExist:
        return JsonResponse({
            'code': 400,
            'message': '未点赞过该书评',
            'data': {}
        }, status=400)

    # 删除点赞记录
    with transaction.atomic():
        like.delete()
        
        # 减少书评的点赞数
        review.like_count = F('like_count') - 1
        review.save(update_fields=['like_count'])

    response_data = {
        'is_liked': False,
        'like_count': review.like_count
    }

    return JsonResponse({
        'code': 200,
        'message': '已取消点赞',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["POST"])
def create_comment(request, review_id):
    """对书评发表评论"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        review = Review.objects.get(id=review_id)
    except Review.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书评不存在',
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

    required_fields = ['content']
    for field in required_fields:
        if field not in data:
            return JsonResponse({
                'code': 400,
                'message': f'{field} 是必填字段',
                'data': {}
            }, status=400)

    content = data['content'].strip()
    if not content:
        return JsonResponse({
            'code': 400,
            'message': '评论内容不能为空',
            'data': {}
        }, status=400)

    if len(content) > 1000:
        return JsonResponse({
            'code': 400,
            'message': '评论内容不能超过1000个字符',
            'data': {}
        }, status=400)

    # 检查父评论是否存在（如果提供了parent_id）
    parent_comment = None
    if 'parent_id' in data and data['parent_id']:
        try:
            parent_comment = Comment.objects.get(id=data['parent_id'], review=review)
        except Comment.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'message': '父评论不存在',
                'data': {}
            }, status=404)

    # 创建评论
    comment = Comment.objects.create(
        user=user,
        review=review,
        parent=parent_comment,
        content=content
    )

    # 增加书评的评论数
    review.comment_count = F('comment_count') + 1
    review.save(update_fields=['comment_count'])

    response_data = {
        'id': comment.id,
        'user_id': comment.user.id,
        'review_id': comment.review.id,
        'parent_id': comment.parent.id if comment.parent else None,
        'content': comment.content,
        'like_count': comment.like_count,
        'created_at': comment.created_at.isoformat(),
        'user': {
            'id': comment.user.id,
            'username': comment.user.username,
            'nickname': comment.user.nickname,
            'avatar_url': comment.user.avatar_url
        }
    }

    return JsonResponse({
        'code': 201,
        'message': '评论成功',
        'data': response_data
    }, status=201)


def get_comments(request, review_id):
    """获取书评的评论列表"""
    try:
        review = Review.objects.get(id=review_id)
    except Review.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书评不存在',
            'data': {}
        }, status=404)

    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 获取所有一级评论（parent_id 为 None）
    comments = Comment.objects.filter(
        review=review,
        parent__isnull=True
    ).select_related('user').order_by('created_at')

    # 分页
    paginator = Paginator(comments, limit)
    comments_page = paginator.get_page(page)

    # 准备响应数据
    comments_data = []
    for comment in comments_page:
        # 获取该评论的回复
        replies = Comment.objects.filter(
            parent=comment
        ).select_related('user').order_by('created_at')

        reply_list = []
        for reply in replies:
            reply_data = {
                'id': reply.id,
                'user_id': reply.user.id,
                'parent_id': reply.parent.id,
                'content': reply.content,
                'like_count': reply.like_count,
                'created_at': reply.created_at.isoformat(),
                'user': {
                    'id': reply.user.id,
                    'username': reply.user.username,
                    'nickname': reply.user.nickname,
                    'avatar_url': reply.user.avatar_url
                }
            }
            reply_list.append(reply_data)

        comment_data = {
            'id': comment.id,
            'user_id': comment.user.id,
            'parent_id': None,
            'content': comment.content,
            'like_count': comment.like_count,
            'created_at': comment.created_at.isoformat(),
            'user': {
                'id': comment.user.id,
                'username': comment.user.username,
                'nickname': comment.user.nickname,
                'avatar_url': comment.user.avatar_url
            },
            'replies': reply_list
        }
        comments_data.append(comment_data)

    response_data = {
        'comments': comments_data,
        'pagination': {
            'page': comments_page.number,
            'limit': limit,
            'total': paginator.count
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_comment(request, comment_id):
    """删除评论"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        comment = Comment.objects.select_related('review__user').get(id=comment_id)
    except Comment.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '评论不存在',
            'data': {}
        }, status=404)

    # 检查权限：评论作者或书评作者可以删除评论
    if comment.user != user and comment.review.user != user:
        return JsonResponse({
            'code': 403,
            'message': '无权限删除此评论',
            'data': {}
        }, status=403)

    # 保存相关信息用于响应
    review_id = comment.review_id

    # 获取需要减少的评论数（包括回复的数量）
    sub_comments_count = Comment.objects.filter(parent=comment).count()

    # 删除评论及其所有回复
    comment.delete()

    # 减少书评的评论数（包括回复）
    review = comment.review
    total_deleted = 1 + sub_comments_count
    review.comment_count = F('comment_count') - total_deleted
    review.save(update_fields=['comment_count'])

    response_data = {
        'id': comment_id,
        'review_id': review_id
    }

    return JsonResponse({
        'code': 200,
        'message': '评论已删除',
        'data': response_data
    })
