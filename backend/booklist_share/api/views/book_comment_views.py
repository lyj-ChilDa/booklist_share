# api/views/book_comment_views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.utils import timezone
from django.db import transaction
import json
from .common import authenticate_user
from ..models import User, Book, Comment, Like


@csrf_exempt
@require_http_methods(["POST"])
def create_book_comment(request, book_id):
    """对书籍发表评论"""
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
            parent_comment = Comment.objects.get(id=data['parent_id'], book=book)
        except Comment.DoesNotExist:
            return JsonResponse({
                'code': 404,
                'message': '父评论不存在',
                'data': {}
            }, status=404)

    # 创建评论
    comment = Comment.objects.create(
        user=user,
        book=book,
        parent=parent_comment,
        content=content
    )

    response_data = {
        'id': comment.id,
        'user_id': comment.user.id,
        'book_id': comment.book.id,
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


def get_book_comments(request, book_id):
    """获取书籍的评论列表"""
    try:
        book = Book.objects.get(id=book_id)
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 获取当前用户（用于判断点赞状态）
    current_user = authenticate_user(request)

    # 获取所有一级评论（parent_id 为 None）
    comments = Comment.objects.filter(
        book=book,
        parent__isnull=True
    ).select_related('user').order_by('-created_at')

    # 分页
    paginator = Paginator(comments, limit)
    comments_page = paginator.get_page(page)

    # 准备响应数据
    comments_data = []
    for comment in comments_page:
        # 检查当前用户是否点赞了这条评论
        is_liked = False
        if current_user:
            is_liked = Like.objects.filter(
                user=current_user,
                target_type='comment',
                target_id=comment.id
            ).exists()

        # 获取该评论的回复
        replies = Comment.objects.filter(
            parent=comment
        ).select_related('user').order_by('created_at')

        reply_list = []
        for reply in replies:
            # 检查当前用户是否点赞了这条回复
            reply_is_liked = False
            if current_user:
                reply_is_liked = Like.objects.filter(
                    user=current_user,
                    target_type='comment',
                    target_id=reply.id
                ).exists()

            reply_data = {
                'id': reply.id,
                'user_id': reply.user.id,
                'parent_id': reply.parent.id,
                'content': reply.content,
                'like_count': reply.like_count,
                'created_at': reply.created_at.isoformat(),
                'is_liked': reply_is_liked,  # 添加是否点赞字段
                'user': {
                    'id': reply.user.id,
                    'username': reply.user.username,
                    'nickname': reply.user.nickname,
                    'avatar_url': request.build_absolute_uri(reply.user.avatar_url) if reply.user.avatar_url else None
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
            'is_liked': is_liked,  # 添加是否点赞字段
            'user': {
                'id': comment.user.id,
                'username': comment.user.username,
                'nickname': comment.user.nickname,
                'avatar_url': request.build_absolute_uri(comment.user.avatar_url) if comment.user.avatar_url else None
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
def delete_book_comment(request, comment_id):
    """删除书籍评论"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        comment = Comment.objects.select_related('book').get(id=comment_id, book__isnull=False)
    except Comment.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '评论不存在',
            'data': {}
        }, status=404)

    # 检查权限：评论作者可以删除评论
    if comment.user != user:
        return JsonResponse({
            'code': 403,
            'message': '无权限删除此评论',
            'data': {}
        }, status=403)

    # 保存相关信息用于响应
    book_id = comment.book_id

    # 获取需要减少的评论数（包括回复的数量）
    sub_comments_count = Comment.objects.filter(parent=comment).count()

    # 删除评论及其所有回复
    comment.delete()

    response_data = {
        'id': comment_id,
        'book_id': book_id
    }

    return JsonResponse({
        'code': 200,
        'message': '评论已删除',
        'data': response_data
    })

@csrf_exempt
def book_comment_like_handler(request, comment_id):
    """处理书籍评论点赞相关的请求，根据HTTP方法分发处理"""
    if request.method == 'POST':
        return like_book_comment(request, comment_id)
    elif request.method == 'DELETE':
        return unlike_book_comment(request, comment_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


@csrf_exempt
@require_http_methods(["POST"])
def like_book_comment(request, comment_id):
    """点赞书籍评论"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        comment = Comment.objects.get(id=comment_id, book__isnull=False)
    except Comment.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '评论不存在',
            'data': {}
        }, status=404)

    # 检查是否已点赞
    like_exists = Like.objects.filter(
        user=user,
        target_type='comment',
        target_id=comment_id
    ).exists()

    if like_exists:
        return JsonResponse({
            'code': 400,
            'message': '已点赞过该评论',
            'data': {}
        }, status=400)

    # 创建点赞记录
    with transaction.atomic():
        like = Like.objects.create(
            user=user,
            target_type='comment',
            target_id=comment_id
        )
        
        # 增加评论的点赞数
        comment.like_count = F('like_count') + 1
        comment.save(update_fields=['like_count'])

    response_data = {
        'is_liked': True,
        'like_count': comment.like_count
    }

    return JsonResponse({
        'code': 200,
        'message': '点赞成功',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["DELETE"])
def unlike_book_comment(request, comment_id):
    """取消点赞书籍评论"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        comment = Comment.objects.get(id=comment_id, book__isnull=False)
    except Comment.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '评论不存在',
            'data': {}
        }, status=404)

    # 检查是否已点赞
    try:
        like = Like.objects.get(
            user=user,
            target_type='comment',
            target_id=comment_id
        )
    except Like.DoesNotExist:
        return JsonResponse({
            'code': 400,
            'message': '未点赞过该评论',
            'data': {}
        }, status=400)

    # 删除点赞记录
    with transaction.atomic():
        like.delete()
        
        # 减少评论的点赞数
        comment.like_count = F('like_count') - 1
        comment.save(update_fields=['like_count'])

    response_data = {
        'is_liked': False,
        'like_count': comment.like_count
    }

    return JsonResponse({
        'code': 200,
        'message': '已取消点赞',
        'data': response_data
    })