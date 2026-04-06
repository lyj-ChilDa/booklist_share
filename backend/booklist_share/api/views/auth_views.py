# api/auth_views.py
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.hashers import check_password
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.db.models import Q
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
import json
import secrets
import re
from ..models import User, VerificationToken, PasswordReset
from .common import (
    generate_token, decode_token, authenticate_user,
    send_verification_email_to_user, send_password_reset_email
)


def validate_password_strength(password):
    """验证密码强度"""
    if len(password) < 8:
        return False, "密码长度至少8位"
    
    if not re.search(r"[a-z]", password):
        return False, "密码必须包含小写字母"
    
    if not re.search(r"[A-Z]", password):
        return False, "密码必须包含大写字母"
    
    if not re.search(r"\d", password):
        return False, "密码必须包含数字"
    
    return True, ""

@csrf_exempt
def validate_token(request):
    """验证token是否有效"""
    if request.method != 'GET':
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)

    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': 'Token无效或已过期',
            'data': {}
        }, status=401)

    # Token有效，返回用户信息
    response_data = {
        'id': user.id,
        'username': user.username,
        'nickname': user.nickname,
        'avatar_url': request.build_absolute_uri(user.avatar_url) if user.avatar_url else None,
        'is_verified': user.is_verified,
        'last_login_at': user.last_login_at.isoformat() if user.last_login_at else None,
        'created_at': user.created_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': 'Token有效',
        'data': response_data
    })

@csrf_exempt
@require_http_methods(["POST"])
def register(request):
    """用户注册"""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')

    # 验证必填字段
    if not username or not email or not password:
        return JsonResponse({
            'code': 400,
            'message': '用户名、邮箱和密码都是必填项',
            'data': {}
        }, status=400)

    # 验证用户名格式
    if len(username) > 50:
        return JsonResponse({
            'code': 422,
            'message': '用户名长度不能超过50个字符',
            'data': {}
        }, status=422)

    # 验证邮箱格式
    email_validator = EmailValidator()
    try:
        email_validator(email)
    except ValidationError:
        return JsonResponse({
            'code': 400,
            'message': '邮箱格式无效',
            'data': {}
        }, status=400)

    # 验证邮箱长度
    if len(email) > 100:
        return JsonResponse({
            'code': 400,
            'message': '邮箱长度不能超过100个字符',
            'data': {}
        }, status=400)

    # 验证密码强度
    is_valid, message = validate_password_strength(password)
    if not is_valid:
        return JsonResponse({
            'code': 400,
            'message': message,
            'data': {}
        }, status=400)

    # 检查用户名是否已存在
    if User.objects.filter(username=username).exists():
        return JsonResponse({
            'code': 409,
            'message': '用户名已存在',
            'data': {}
        }, status=409)

    # 检查邮箱是否已存在
    if User.objects.filter(email=email).exists():
        return JsonResponse({
            'code': 409,
            'message': '邮箱已被注册',
            'data': {}
        }, status=409)

    # 创建用户
    try:
        user = User.objects.create(
            username=username,
            email=email,
            avatar_url=getattr(settings, 'DEFAULT_AVATAR_URL', '/static/default-avatar.png')
        )
        user.set_password(password)
        user.save()

        # 生成验证令牌
        verification_token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(hours=1)

        VerificationToken.objects.create(
            user=user,
            token=verification_token,
            expires_at=expires_at
        )

        # 发送验证邮件
        try:
            send_verification_email_to_user(user.email, verification_token)
        except Exception as e:
            # 即使邮件发送失败，也要返回成功，因为用户已创建
            pass

        response_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_verified': user.is_verified,
            'created_at': user.created_at.isoformat()
        }

        return JsonResponse({
            'code': 201,
            'message': '注册成功，请查收验证邮件',
            'data': response_data
        })
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'注册失败: {str(e)}',
            'data': {}
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def login(request):
    """用户登录"""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    username_or_email = data.get('username', '').strip()
    password = data.get('password', '')

    if not username_or_email or not password:
        return JsonResponse({
            'code': 400,
            'message': '用户名/邮箱和密码都是必填项',
            'data': {}
        }, status=400)

    # 检查是用户名还是邮箱
    try:
        # 先尝试按邮箱查找
        email_validator = EmailValidator()
        email_validator(username_or_email)
        user = User.objects.get(email=username_or_email)
    except ValidationError:
        # 不是邮箱格式，按用户名查找
        try:
            user = User.objects.get(username=username_or_email)
        except User.DoesNotExist:
            return JsonResponse({
                'code': 401,
                'message': '用户名或密码错误',
                'data': {}
            }, status=401)
    except User.DoesNotExist:
        return JsonResponse({
            'code': 401,
            'message': '用户名或密码错误',
            'data': {}
        }, status=401)

    if not user.check_password(password):
        return JsonResponse({
            'code': 401,
            'message': '用户名或密码错误',
            'data': {}
        }, status=401)

    # 检查账户是否激活
    if not user.is_active:
        return JsonResponse({
            'code': 401,
            'message': '账户已被禁用',
            'data': {}
        }, status=401)

    # 更新最后登录时间
    user.last_login_at = timezone.now()
    user.save(update_fields=['last_login_at'])

    # 生成token
    token = generate_token(user.id)

    response_data = {
        'id': user.id,
        'username': user.username,
        'nickname': user.nickname,
        'avatar_url': request.build_absolute_uri(user.avatar_url) if user.avatar_url is not None else None,
        'is_verified': user.is_verified,
        'last_login_at': user.last_login_at.isoformat() if user.last_login_at else None
    }

    return JsonResponse({
        'code': 200,
        'message': '登录成功',
        'data': response_data,
        'token': token,
        'expires_in': 604800  # 7天
    })


@csrf_exempt
@require_http_methods(["POST"])
def send_verification_email(request):
    """发送验证邮件"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    if user.is_verified:
        return JsonResponse({
            'code': 400,
            'message': '邮箱已经验证过了',
            'data': {}
        }, status=400)

    # 生成验证令牌
    verification_token = secrets.token_urlsafe(32)
    expires_at = timezone.now() + timedelta(hours=1)  # 1小时后过期，使用时区感知时间

    # 存储验证令牌到数据库
    # 先删除旧的验证令牌
    try:
        VerificationToken.objects.filter(user=user).delete()

        # 创建新的验证令牌记录
        VerificationToken.objects.create(
            user=user,
            token=verification_token,
            expires_at=expires_at
        )
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'创建验证令牌失败: {str(e)}',
            'data': {}
        }, status=500)

    # 发送验证邮件
    try:
        send_verification_email_to_user(user.email, verification_token)

        response_data = {
            'email': user.email,
            'expires_in': 3600  # 1小时
        }

        return JsonResponse({
            'code': 200,
            'message': '验证邮件已发送',
            'data': response_data
        })
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'发送邮件失败: {str(e)}',
            'data': {}
        }, status=500)


# 创建一个可以处理GET和POST请求的视图
@csrf_exempt
def verify_email(request):
    """验证邮箱"""
    if request.method == 'GET':
        # 处理GET请求，显示验证页面
        token = request.GET.get('token')

        if not token:
            # 如果没有提供token，返回错误页面
            html_content = '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>邮箱验证</title>
                <meta charset="utf-8">
            </head>
            <body>
                <div style="max-width: 600px; margin: 50px auto; padding: 20px; font-family: Arial, sans-serif; border: 1px solid #ddd;">
                    <h2 style="color: #d9534f;">验证失败</h2>
                    <p>缺少验证令牌，请检查链接是否完整。</p>
                    <a href="/" style="display: inline-block; margin-top: 20px; padding: 10px 20px; background-color: #007cba; color: white; text-decoration: none; border-radius: 4px;">返回首页</a>
                </div>
            </body>
            </html>
            '''
            return HttpResponse(html_content, status=400)

        try:
            # 查找验证令牌
            verification_record = VerificationToken.objects.get(token=token)

            if verification_record.expires_at < timezone.now():
                # 令牌已过期
                verification_record.delete()
                html_content = '''
                <!DOCTYPE html>
                <html>
                <head>
                    <title>邮箱验证</title>
                    <meta charset="utf-8">
                </head>
                <body>
                    <div style="max-width: 600px; margin: 50px auto; padding: 20px; font-family: Arial, sans-serif; border: 1px solid #ddd;">
                        <h2 style="color: #d9534f;">验证失败</h2>
                        <p>验证令牌已过期，请重新申请验证邮件。</p>
                        <a href="/" style="display: inline-block; margin-top: 20px; padding: 10px 20px; background-color: #007cba; color: white; text-decoration: none; border-radius: 4px;">返回首页</a>
                    </div>
                </body>
                </html>
                '''
                return HttpResponse(html_content, status=400)

            # 验证成功，激活用户邮箱
            user = verification_record.user
            user.is_verified = True
            user.save(update_fields=['is_verified'])

            # 删除验证令牌
            verification_record.delete()

            html_content = '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>邮箱验证</title>
                <meta charset="utf-8">
            </head>
            <body>
                <div style="max-width: 600px; margin: 50px auto; padding: 20px; font-family: Arial, sans-serif; border: 1px solid #ddd;">
                    <h2 style="color: #5cb85c;">验证成功</h2>
                    <p>您的邮箱已成功验证！</p>
                    <a href="/" style="display: inline-block; margin-top: 20px; padding: 10px 20px; background-color: #007cba; color: white; text-decoration: none; border-radius: 4px;">返回首页</a>
                </div>
            </body>
            </html>
            '''
            return HttpResponse(html_content)

        except VerificationToken.DoesNotExist:
            html_content = '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>邮箱验证</title>
                <meta charset="utf-8">
            </head>
            <body>
                <div style="max-width: 600px; margin: 50px auto; padding: 20px; font-family: Arial, sans-serif; border: 1px solid #ddd;">
                    <h2 style="color: #d9534f;">验证失败</h2>
                    <p>验证令牌无效，请检查链接是否正确。</p>
                    <a href="/" style="display: inline-block; margin-top: 20px; padding: 10px 20px; background-color: #007cba; color: white; text-decoration: none; border-radius: 4px;">返回首页</a>
                </div>
            </body>
            </html>
            '''
            return HttpResponse(html_content, status=400)

    elif request.method == 'POST':
        # 处理POST请求，发送验证邮件
        return send_verification_email(request)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


@csrf_exempt
@require_http_methods(["POST"])
def forgot_password(request):
    """忘记密码"""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    email = data.get('email', '').strip()

    if not email:
        return JsonResponse({
            'code': 400,
            'message': '邮箱是必填项',
            'data': {}
        }, status=400)

    # 验证邮箱格式
    email_validator = EmailValidator()
    try:
        email_validator(email)
    except ValidationError:
        return JsonResponse({
            'code': 400,
            'message': '邮箱格式无效',
            'data': {}
        }, status=400)

    # 查找用户
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        # 为了安全起见，即使邮箱不存在也返回成功消息
        return JsonResponse({
            'code': 200,
            'message': '如果邮箱存在，密码重置邮件已发送',
            'data': {}
        })

    # 生成重置令牌
    reset_token = secrets.token_urlsafe(32)
    expires_at = timezone.now() + timedelta(hours=1)

    # 保存重置令牌
    try:
        PasswordReset.objects.update_or_create(
            email=user.email,
            defaults={
                'token': reset_token,
                'expires_at': expires_at
            }
        )

        # 发送重置邮件
        send_password_reset_email(user.email, reset_token)

        response_data = {
            'email': user.email,
            'expires_in': 3600  # 1小时
        }

        return JsonResponse({
            'code': 200,
            'message': '密码重置邮件已发送',
            'data': response_data
        })
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'发送邮件失败: {str(e)}',
            'data': {}
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def reset_password(request):
    """重置密码"""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    token = data.get('token', '').strip()
    new_password = data.get('new_password', '')

    if not token or not new_password:
        return JsonResponse({
            'code': 400,
            'message': '重置令牌和新密码都是必填项',
            'data': {}
        }, status=400)

    # 验证密码强度
    is_valid, message = validate_password_strength(new_password)
    if not is_valid:
        return JsonResponse({
            'code': 400,
            'message': message,
            'data': {}
        }, status=400)

    try:
        # 查找重置令牌
        reset_entry = PasswordReset.objects.get(token=token)

        if reset_entry.expires_at < timezone.now():
            # 令牌已过期
            reset_entry.delete()
            return JsonResponse({
                'code': 400,
                'message': '重置令牌已过期',
                'data': {}
            }, status=400)

        # 找到对应的用户
        user = User.objects.get(email=reset_entry.email)

        # 设置新密码
        user.set_password(new_password)
        user.save(update_fields=['password_hash'])

        # 删除重置令牌
        reset_entry.delete()

        return JsonResponse({
            'code': 200,
            'message': '密码重置成功，请使用新密码登录',
            'data': {
                'updated_at': timezone.now().isoformat()
            }
        })
    except PasswordReset.DoesNotExist:
        return JsonResponse({
            'code': 400,
            'message': '重置令牌无效或已过期',
            'data': {}
        }, status=400)
    except User.DoesNotExist:
        return JsonResponse({
            'code': 400,
            'message': '重置令牌无效或已过期',
            'data': {}
        }, status=400)


@csrf_exempt
def change_password(request):
    """修改密码"""
    if request.method != 'PUT':
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)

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

    old_password = data.get('current_password', '')
    new_password = data.get('new_password', '')

    if not old_password or not new_password:
        return JsonResponse({
            'code': 400,
            'message': '旧密码和新密码都是必填项',
            'data': {}
        }, status=400)

    # 验证旧密码
    if not user.check_password(old_password):
        return JsonResponse({
            'code': 400,
            'message': '旧密码错误',
            'data': {}
        }, status=400)

    # 验证新密码强度
    is_valid, message = validate_password_strength(new_password)
    if not is_valid:
        return JsonResponse({
            'code': 400,
            'message': message,
            'data': {}
        }, status=400)

    # 设置新密码
    user.set_password(new_password)
    user.save(update_fields=['password_hash'])

    return JsonResponse({
        'code': 200,
        'message': '密码修改成功',
        'data': {
            'updated_at': timezone.now().isoformat()
        }
    })