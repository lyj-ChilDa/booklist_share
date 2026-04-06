from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.utils import timezone
from django.db import transaction
import json
from .common import authenticate_user
# 导入新增模型
from ..models import User, UserFollow, Review, BookList, UserBookRelation, Book, BookContributor, Comment, BookTag, UserBookTag
from datetime import date

def get_user_activities(request, user_id):
    """获取指定用户的公开动态"""
    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户不存在',
            'data': {}
        }, status=404)

    activity_type = request.GET.get('type', None)
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 如果用户设置了隐藏活动，则只返回书单和书评
    if target_user.hide_activity:
        all_activities = []

        # 获取发布的书评动态
        if activity_type in [None, 'review']:
            reviews = Review.objects.filter(
                user=target_user,
                is_public=True
            ).select_related('book').order_by('-created_at')
            for review in reviews:
                contributors = BookContributor.objects.filter(
                    book=review.book
                ).select_related('contributor')
                authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

                all_activities.append({
                    'id': f"review_{review.id}",
                    'user_id': target_user.id,
                    'action_type': 'write_review',
                    'target_type': 'review',
                    'target_id': review.id,
                    'timestamp': review.created_at.isoformat(),
                    'target': {
                        'type': 'review',
                        'book': {
                            'id': review.book.id,
                            'title': review.book.title,
                            'cover_url': review.book.cover_url
                        },
                        'title': review.title,
                        'like_count': review.like_count,
                        'comment_count': review.comment_count
                    }
                })

        # 获取创建的书单动态
        if activity_type in [None, 'book_list']:
            book_lists = BookList.objects.filter(
                user=target_user
            ).order_by('-created_at')
            for book_list in book_lists:
                all_activities.append({
                    'id': f"book_list_{book_list.id}",
                    'user_id': target_user.id,
                    'action_type': 'create_book_list',
                    'target_type': 'book_list',
                    'target_id': book_list.id,
                    'timestamp': book_list.created_at.isoformat(),
                    'target': {
                        'type': 'book_list',
                        'title': book_list.title,
                        'description': book_list.description,
                        'cover_url': request.build_absolute_uri(book_list.cover_url) if book_list.cover_url else None,
                        'book_count': book_list.book_count,
                        'like_count': book_list.like_count
                    }
                })

        # 按时间排序所有动态
        all_activities.sort(key=lambda x: x['timestamp'], reverse=True)

        # 分页处理
        start_index = (page - 1) * limit
        end_index = start_index + limit
        paginated_activities = all_activities[start_index:end_index]
        
        total_count = len(all_activities)

        response_data = {
            'data': paginated_activities,
            'pagination': {
                'page': page,
                'limit': limit,
                'total': total_count,
                'has_more': end_index < total_count
            }
        }

        return JsonResponse({
            'code': 200,
            'message': 'success',
            'data': response_data
        })

    # 原有的全部活动逻辑
    # 根据不同类型获取动态数据
    all_activities = []

    # 获取发布的书评动态
    if activity_type in [None, 'review']:
        reviews = Review.objects.filter(
            user=target_user,
            is_public=True
        ).select_related('book').order_by('-created_at')
        for review in reviews:
            contributors = BookContributor.objects.filter(
                book=review.book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

            all_activities.append({
                'id': f"review_{review.id}",
                'user_id': target_user.id,
                'action_type': 'write_review',
                'target_type': 'review',
                'target_id': review.id,
                'timestamp': review.created_at.isoformat(),
                'target': {
                    'type': 'review',
                    'book': {
                        'id': review.book.id,
                        'title': review.book.title,
                        'cover_url': review.book.cover_url
                    },
                    'title': review.title,
                    'like_count': review.like_count,
                    'comment_count': review.comment_count
                }
            })

    # 获取发布的短评动态（针对书籍）
    if activity_type in [None, 'comment']:
        comments = Comment.objects.filter(
            user=target_user,
            is_deleted=False,
            book__isnull=False  # 只包括对书籍的评论，而不是对书评的评论
        ).select_related('book').order_by('-created_at')
        for comment in comments:
            all_activities.append({
                'id': f"comment_{comment.id}",
                'user_id': target_user.id,
                'action_type': 'write_comment',
                'target_type': 'comment',
                'target_id': comment.id,
                'timestamp': comment.created_at.isoformat(),
                'target': {
                    'type': 'comment',
                    'book': {
                        'id': comment.book.id,
                        'title': comment.book.title,
                        'cover_url': comment.book.cover_url
                    },
                    'content': comment.content[:100] + "..." if len(comment.content) > 100 else comment.content,  # 截取部分内容
                    'parent_id': comment.parent_id,
                    'like_count': comment.like_count
                }
            })

    # 获取创建的书单动态
    if activity_type in [None, 'book_list']:
        book_lists = BookList.objects.filter(
            user=target_user
        ).order_by('-created_at')
        for book_list in book_lists:
            all_activities.append({
                'id': f"book_list_{book_list.id}",
                'user_id': target_user.id,
                'action_type': 'create_book_list',
                'target_type': 'book_list',
                'target_id': book_list.id,
                'timestamp': book_list.created_at.isoformat(),
                'target': {
                    'type': 'book_list',
                    'title': book_list.title,
                    'description': book_list.description,
                    'cover_url': request.build_absolute_uri(book_list.cover_url) if book_list.cover_url else None,
                    'book_count': book_list.book_count,
                    'like_count': book_list.like_count
                }
            })

    # 获取完成阅读的动态（包括相关标签）
    if activity_type in [None, 'finish_book']:
        finished_books = UserBookRelation.objects.filter(
            user=target_user,
            status='read'
        ).select_related('book').order_by('-finish_date').filter(finish_date__isnull=False)
        for relation in finished_books:
            contributors = BookContributor.objects.filter(
                book=relation.book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

            # 获取这本书的相关标签
            book_tags = UserBookTag.objects.filter(
                user=target_user,
                book=relation.book
            ).select_related('tag')

            all_activities.append({
                'id': f"finish_book_{relation.id}",
                'user_id': target_user.id,
                'action_type': 'finish_book',
                'target_type': 'book',
                'target_id': relation.id,
                'timestamp': relation.updated_at.isoformat() if relation.finish_date is None else relation.finish_date.isoformat(),
                'target': {
                    'type': 'book',
                    'book': {
                        'id': relation.book.id,
                        'title': relation.book.title,
                        'author': authors,
                        'cover_url': relation.book.cover_url
                    },
                    'rating': float(relation.rating) if relation.rating else None,
                    'tags': [{'id': ut.tag.id, 'name': ut.tag.name} for ut in book_tags]
                }
            })

    # 按时间排序所有动态
    all_activities.sort(key=lambda x: x['timestamp'], reverse=True)

    # 分页处理
    start_index = (page - 1) * limit
    end_index = start_index + limit
    paginated_activities = all_activities[start_index:end_index]
    
    total_count = len(all_activities)

    response_data = {
        'data': paginated_activities,
        'pagination': {
            'page': page,
            'limit': limit,
            'total': total_count,
            'has_more': end_index < total_count
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


def get_user_feed(request):
    """获取所有用户的短评动态（分页）"""

    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 查询所有用户的短评（针对书籍）
    comments = Comment.objects.filter(
        is_deleted=False,
        book__isnull=False  # 只包括对书籍的评论，而不是对书评的评论
    ).select_related('user', 'book').order_by('-created_at')

    # 分页处理
    start_index = (page - 1) * limit
    end_index = start_index + limit
    paginated_comments = comments[start_index:end_index]
    
    total_count = comments.count()

    # 构建活动数据
    all_activities = []
    for comment in paginated_comments:
        # 跳过隐藏活动的用户
        if comment.user.hide_activity:
            continue
            
        user_data = {
            'id': comment.user.id,
            'username': comment.user.username,
            'nickname': comment.user.nickname or comment.user.username,
            'avatar_url': comment.user.avatar_url
        }

        all_activities.append({
            'id': f"comment_{comment.id}",
            'user_id': comment.user.id,
            'action_type': 'write_comment',
            'target_type': 'comment',
            'target_id': comment.id,
            'timestamp': comment.created_at.isoformat(),
            'user': user_data,
            'target': {
                'type': 'comment',
                'book': {
                    'id': comment.book.id,
                    'title': comment.book.title,
                    'cover_url': comment.book.cover_url
                },
                'content': comment.content[:100] + "..." if len(comment.content) > 100 else comment.content,  # 截取部分内容
                'parent_id': comment.parent_id,
                'like_count': comment.like_count
            }
        })

    response_data = {
        'data': all_activities,
        'pagination': {
            'page': page,
            'limit': limit,
            'total': total_count,
            'has_more': end_index < total_count
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


def get_following_feed(request):
    """仅获取关注用户的动态"""
    current_user = authenticate_user(request)
    if not current_user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    activity_type = request.GET.get('type', None)
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 获取当前用户关注的用户ID列表
    following_ids = UserFollow.objects.filter(
        follower=current_user
    ).values_list('following_id', flat=True)

    # 查询关注用户的动态
    all_activities = []

    # 获取关注用户的书评
    if activity_type in [None, 'review']:
        reviews = Review.objects.filter(
            user__id__in=following_ids,
            is_public=True
        ).select_related('book', 'user').order_by('-created_at')
        for review in reviews:
            if review.user.hide_activity:
                continue
                
            contributors = BookContributor.objects.filter(
                book=review.book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

            user_data = {
                'id': review.user.id,
                'username': review.user.username,
                'nickname': review.user.nickname or review.user.username,
                'avatar_url': review.user.avatar_url
            }

            all_activities.append({
                'id': f"review_{review.id}",
                'user_id': review.user.id,
                'action_type': 'write_review',
                'target_type': 'review',
                'target_id': review.id,
                'timestamp': review.created_at.isoformat(),
                'user': user_data,
                'target': {
                    'type': 'review',
                    'book': {
                        'id': review.book.id,
                        'title': review.book.title,
                        'cover_url': review.book.cover_url
                    },
                    'title': review.title,
                    'like_count': review.like_count,
                    'comment_count': review.comment_count
                }
            })

    # 获取关注用户的短评（针对书籍）
    if activity_type in [None, 'comment']:
        comments = Comment.objects.filter(
            user__id__in=following_ids,
            is_deleted=False,
            book__isnull=False  # 只包括对书籍的评论，而不是对书评的评论
        ).select_related('user', 'book').order_by('-created_at')
        for comment in comments:
            if comment.user.hide_activity:
                continue

            user_data = {
                'id': comment.user.id,
                'username': comment.user.username,
                'nickname': comment.user.nickname or comment.user.username,
                'avatar_url': comment.user.avatar_url
            }

            all_activities.append({
                'id': f"comment_{comment.id}",
                'user_id': comment.user.id,
                'action_type': 'write_comment',
                'target_type': 'comment',
                'target_id': comment.id,
                'timestamp': comment.created_at.isoformat(),
                'user': user_data,
                'target': {
                    'type': 'comment',
                    'book': {
                        'id': comment.book.id,
                        'title': comment.book.title,
                        'cover_url': comment.book.cover_url
                    },
                    'content': comment.content[:100] + "..." if len(comment.content) > 100 else comment.content,  # 截取部分内容
                    'parent_id': comment.parent_id,
                    'like_count': comment.like_count
                }
            })

    # 获取关注用户的书单
    if activity_type in [None, 'book_list']:
        book_lists = BookList.objects.filter(
            user__id__in=following_ids
        ).select_related('user').order_by('-created_at')
        for book_list in book_lists:
            if book_list.user.hide_activity:
                continue

            user_data = {
                'id': book_list.user.id,
                'username': book_list.user.username,
                'nickname': book_list.user.nickname or book_list.user.username,
                'avatar_url': book_list.user.avatar_url
            }

            all_activities.append({
                'id': f"book_list_{book_list.id}",
                'user_id': book_list.user.id,
                'action_type': 'create_book_list',
                'target_type': 'book_list',
                'target_id': book_list.id,
                'timestamp': book_list.created_at.isoformat(),
                'user': user_data,
                'target': {
                    'type': 'book_list',
                    'title': book_list.title,
                    'book_count': book_list.book_count,
                    'like_count': book_list.like_count
                }
            })

    # 获取关注用户完成阅读的书籍（包括相关标签）
    if activity_type in [None, 'finish_book']:
        finished_books = UserBookRelation.objects.filter(
            user__id__in=following_ids,
            status='read'
        ).select_related('book', 'user').order_by('-finish_date').filter(finish_date__isnull=False)
        for relation in finished_books:
            if relation.user.hide_activity:
                continue
                
            contributors = BookContributor.objects.filter(
                book=relation.book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

            user_data = {
                'id': relation.user.id,
                'username': relation.user.username,
                'nickname': relation.user.nickname or relation.user.username,
                'avatar_url': relation.user.avatar_url
            }

            # 获取这本书的相关标签
            book_tags = UserBookTag.objects.filter(
                user=relation.user,
                book=relation.book
            ).select_related('tag')

            all_activities.append({
                'id': f"finish_book_{relation.id}",
                'user_id': relation.user.id,
                'action_type': 'finish_book',
                'target_type': 'book',
                'target_id': relation.id,
                'timestamp': relation.updated_at.isoformat() if relation.finish_date is None else relation.finish_date.isoformat(),
                'user': user_data,
                'target': {
                    'type': 'book',
                    'book': {
                        'id': relation.book.id,
                        'title': relation.book.title,
                        'author': authors,
                        'cover_url': relation.book.cover_url
                    },
                    'rating': float(relation.rating) if relation.rating else None,
                    'tags': [{'id': ut.tag.id, 'name': ut.tag.name} for ut in book_tags]
                }
            })

    # 按时间排序所有动态
    all_activities.sort(key=lambda x: x['timestamp'], reverse=True)

    # 分页处理
    start_index = (page - 1) * limit
    end_index = start_index + limit
    paginated_activities = all_activities[start_index:end_index]
    
    total_count = len(all_activities)

    response_data = {
        'data': paginated_activities,
        'pagination': {
            'page': page,
            'limit': limit,
            'total': total_count,
            'has_more': end_index < total_count
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


# 其他函数保持不变
@csrf_exempt
def follow_user(request, user_id):
    """关注/取消关注用户"""
    current_user = authenticate_user(request)
    if not current_user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户不存在',
            'data': {}
        }, status=404)

    if request.method == 'POST':
        # 关注用户
        if current_user.id == target_user.id:
            return JsonResponse({
                'code': 400,
                'message': '不能关注自己',
                'data': {}
            }, status=400)

        # 检查是否已关注
        existing_follow, created = UserFollow.objects.get_or_create(
            follower=current_user,
            following=target_user
        )

        if created:
            # 创建关注关系成功
            response_data = {
                'following_id': target_user.id,
                'created_at': existing_follow.created_at.isoformat()
            }

            return JsonResponse({
                'code': 200,
                'message': '关注成功',
                'data': response_data
            })
        else:
            # 已经关注过
            response_data = {
                'following_id': target_user.id,
                'created_at': existing_follow.created_at.isoformat()
            }

            return JsonResponse({
                'code': 200,
                'message': '已经关注过',
                'data': response_data
            })

    elif request.method == 'DELETE':
        # 取消关注
        try:
            follow_obj = UserFollow.objects.get(
                follower=current_user,
                following=target_user
            )
            follow_obj.delete()

            response_data = {
                'unfollowed_id': target_user.id
            }

            return JsonResponse({
                'code': 200,
                'message': '已取消关注',
                'data': response_data
            })
        except UserFollow.DoesNotExist:
            return JsonResponse({
                'code': 400,
                'message': '未关注该用户',
                'data': {}
            }, status=400)

    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def check_follow_status(request, user_id):
    """检查是否关注了某个用户"""
    current_user = authenticate_user(request)
    if not current_user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户不存在',
            'data': {}
        }, status=404)

    is_following = UserFollow.objects.filter(
        follower=current_user,
        following=target_user
    ).exists()

    response_data = {
        'user_id': target_user.id,
        'is_following': is_following
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })


def get_following_list(request):
    """获取当前用户关注的用户列表"""
    current_user = authenticate_user(request)
    if not current_user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 查询关注的用户
    following_relations = UserFollow.objects.filter(
        follower=current_user
    ).select_related('following').order_by('-created_at')

    # 分页
    paginator = Paginator(following_relations, limit)
    following_page = paginator.get_page(page)

    # 准备响应数据
    following_data = []
    for relation in following_page:
        user = relation.following
        
        # 获取被关注用户的统计信息
        book_count = UserBookRelation.objects.filter(user=user).count()
        review_count = Review.objects.filter(user=user).count()
        
        user_data = {
            'user_id': user.id,
            'followed_at': relation.created_at.isoformat(),
            'user': {
                'id': user.id,
                'username': user.username,
                'nickname': user.nickname or user.username,
                'avatar_url': user.avatar_url,
                'bio': user.bio,
                'book_count': book_count,
                'review_count': review_count
            }
        }
        following_data.append(user_data)

    response_data = {
        'data': following_data,
        'pagination': {
            'page': following_page.number,
            'limit': limit,
            'total': paginator.count
        }
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })