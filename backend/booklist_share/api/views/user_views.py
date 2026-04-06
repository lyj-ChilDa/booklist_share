from urllib.parse import urljoin

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from django.utils import timezone
from django.conf import settings
from PIL import Image
import json
import os
import time
from ..models import User, BookList, BookListCollection, UserFollow
from .common import authenticate_user



@require_http_methods(["GET"])
def search_users(request):
    """搜索用户"""
    current_user = authenticate_user(request)
    
    # 获取查询参数
    query = request.GET.get('q', '').strip()
    
    if not query:
        return JsonResponse({
            'code': 400,
            'message': '搜索关键词不能为空',
            'data': {}
        }, status=400)
    
    # 搜索匹配的用户，支持昵称模糊匹配
    users = User.objects.filter(
        Q(nickname__icontains=query) | Q(username__icontains=query)
    ).filter(is_active=True)[:20]  # 限制返回结果数量
    
    results = []
    for user in users:
        # 判断当前用户是否关注了该用户
        is_followed = False
        if current_user:
            try:
                UserFollow.objects.get(follower=current_user, following=user)
                is_followed = True
            except UserFollow.DoesNotExist:
                is_followed = False
        
        # 处理头像URL
        avatar_url = user.avatar_url
        if avatar_url:
            avatar_url = request.build_absolute_uri(avatar_url)
        
        user_data = {
            'id': user.id,
            'username': user.username,
            'nickname': user.nickname or user.username,
            'avatar_url': avatar_url,
            'bio': user.bio,
            'is_verified': user.is_verified,
            'is_followed': is_followed,
            'created_at': user.created_at.isoformat()
        }
        results.append(user_data)
    
    return JsonResponse({
        'code': 200,
        'message': '搜索成功',
        'data': {
            'users': results,
            'total': len(results)
        }
    })

@csrf_exempt
def profile_handler(request):
    """处理用户资料相关的请求，根据HTTP方法分发处理"""
    if request.method == 'GET':
        return get_profile(request)
    elif request.method == 'PUT':
        return update_profile(request)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def get_profile(request):
    """获取用户资料"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    # 处理头像URL，确保返回完整URL
    avatar_url = user.avatar_url

    response_data = {
        'id': user.id,
        'username': user.username,
        'nickname': user.nickname,
        'email': user.email,
        'avatar_url': request.build_absolute_uri(avatar_url) if avatar_url else None,
        'bio': user.bio,
        'hide_activity': user.hide_activity,
        'is_verified': user.is_verified,
        'last_login_at': user.last_login_at.isoformat() if user.last_login_at else None,
        'created_at': user.created_at.isoformat(),
        'updated_at': user.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': response_data
    })



def update_profile(request):
    """更新用户资料"""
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

    # 只允许更新特定字段
    allowed_fields = {'nickname', 'bio', 'hide_activity'}
    invalid_fields = set(data.keys()) - allowed_fields
    if invalid_fields:
        return JsonResponse({
            'code': 400,
            'message': f'不允许更新字段: {", ".join(invalid_fields)}',
            'data': {}
        }, status=400)

    updated_fields = []
    for field in allowed_fields:
        if field in data:
            setattr(user, field, data[field])
            updated_fields.append(field)

    if updated_fields:
        user.save(update_fields=updated_fields)

    response_data = {
        'id': user.id,
        'nickname': user.nickname,
        'bio': user.bio,
        'hide_activity': user.hide_activity,
        'updated_at': user.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '用户信息更新成功',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["POST"])
def upload_avatar(request):
    """上传头像"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    if 'avatar' not in request.FILES:
        return JsonResponse({
            'code': 400,
            'message': '请选择头像文件',
            'data': {}
        }, status=400)

    avatar_file = request.FILES['avatar']

    # 检查文件类型
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif']
    extension = '.' + avatar_file.name.lower().split('.')[-1]
    if extension not in allowed_extensions:
        return JsonResponse({
            'code': 400,
            'message': '不支持的文件类型',
            'data': {}
        }, status=400)

    # 检查文件大小 (最大5MB)
    max_size = 5 * 1024 * 1024
    if avatar_file.size > max_size:
        return JsonResponse({
            'code': 413,
            'message': '文件过大，最大支持5MB',
            'data': {}
        }, status=413)

    # 保存文件（实际应用中应上传到CDN或云存储）
    # 这里只是模拟
    timestamp = str(int(timezone.now().timestamp()))
    avatar_filename = f"{user.id}_{timestamp}{extension}"

    # 创建存储目录
    avatar_dir = os.path.join(settings.MEDIA_ROOT, 'avatars')
    os.makedirs(avatar_dir, exist_ok=True)

    # 保存文件
    file_path = os.path.join(avatar_dir, avatar_filename)
    with open(file_path, 'wb+') as destination:
        for chunk in avatar_file.chunks():
            destination.write(chunk)

    # 调整图片尺寸（可选）
    try:
        img = Image.open(file_path)
        img.thumbnail((200, 200))
        img.save(file_path)
    except Exception:
        # 如果调整尺寸失败，继续执行
        pass

    # 删除旧头像文件
    old_avatar_path = None
    if user.avatar_url:
        # 从完整URL中提取相对路径部分
        # 首先判断是否是完整URL
        if user.avatar_url.startswith(request.build_absolute_uri(settings.MEDIA_URL)):
            # 是完整URL，需要提取相对路径部分
            media_url_full = request.build_absolute_uri(settings.MEDIA_URL)
            relative_path = user.avatar_url[len(media_url_full):]  # 去掉完整媒体URL前缀
            # 确保路径是相对于MEDIA_ROOT的
            old_avatar_path = os.path.join(settings.MEDIA_ROOT, relative_path.lstrip('/'))
        elif user.avatar_url.startswith(settings.MEDIA_URL):
            # 是相对路径，直接拼接
            relative_path = user.avatar_url[len(settings.MEDIA_URL):]  # 去掉MEDIA_URL前缀
            old_avatar_path = os.path.join(settings.MEDIA_ROOT, relative_path.lstrip('/'))
        
        # 检查并删除旧头像文件
        if old_avatar_path and os.path.exists(old_avatar_path):
            try:
                os.remove(old_avatar_path)
            except OSError as e:
                # 记录错误日志，但不中断后续流程
                print(f"删除旧头像文件失败: {e}")

    # 构建新的相对路径并保存到数据库
    relative_avatar_url = f"{settings.MEDIA_URL}avatars/{avatar_filename}"
    
    # 构建完整的URL用于返回
    absolute_avatar_url = request.build_absolute_uri(relative_avatar_url)
    
    user.avatar_url = relative_avatar_url  # 存储相对路径到数据库
    user.save(update_fields=['avatar_url'])

    response_data = {
        'avatar_url': absolute_avatar_url,  # 返回完整URL
        'updated_at': timezone.now().isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '头像上传成功',
        'data': response_data
    })


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_account(request):
    """删除账户"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    # 执行软删除：标记用户为非活跃并设置删除状态
    user.is_active = False
    user.is_deleted = True
    user.save(update_fields=['is_active', 'is_deleted'])

    return JsonResponse({
        'code': 200,
        'message': '账户已删除',
        'data': {}
    })


@require_http_methods(["GET"])
def get_user_public_info(request, user_id):
    """获取用户公开信息"""
    current_user = authenticate_user(request)
    
    try:
        target_user = User.objects.get(id=user_id, is_active=True)
    except User.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户不存在',
            'data': {}
        }, status=404)

    # 获取用户统计数据
    book_lists_count = BookList.objects.filter(user=target_user, is_public=True).count()
    collected_count = BookListCollection.objects.filter(user=target_user).count()

    # 处理头像URL，确保返回完整URL
    avatar_url = target_user.avatar_url
    if avatar_url is not None:
        avatar_url = request.build_absolute_uri(avatar_url)

    # 判断当前用户是否关注了目标用户
    is_followed = False
    if current_user:
        try:
            UserFollow.objects.get(follower=current_user, following=target_user)
            is_followed = True
        except UserFollow.DoesNotExist:
            is_followed = False

    response_data = {
        'id': target_user.id,
        'username': target_user.username,
        'nickname': target_user.nickname or target_user.username,
        'avatar_url': avatar_url,
        'bio': target_user.bio,
        'is_verified': target_user.is_verified,
        'book_lists_count': book_lists_count,
        'collected_count': collected_count,
        'is_followed': is_followed,  # 是否关注该用户
        'created_at': target_user.created_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': response_data
    })