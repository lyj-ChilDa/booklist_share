import time
import secrets
import jwt
from django.conf import settings
from django.http import JsonResponse
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Q, Avg, F
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import requests
from ..models import User, VerificationToken
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator


def generate_token(user_id):
    """生成JWT令牌"""
    payload = {
        'user_id': user_id,
        'exp': timezone.now() + timezone.timedelta(days=7),  # 7天有效期
        'iat': timezone.now()
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


def decode_token(token):
    """解码JWT令牌"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        return payload['user_id']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def authenticate_user(request):
    """验证用户身份"""
    auth_header = request.META.get('HTTP_AUTHORIZATION')
    
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    
    token = auth_header.split(' ')[1]
    user_id = decode_token(token)
    
    if not user_id:
        return None
        
    try:
        user = User.objects.get(id=user_id, is_active=True)
        return user
    except User.DoesNotExist:
        return None


def send_verification_email_to_user(email, token):
    """发送验证邮件给用户"""
    # 从设置中获取邮件配置
    smtp_server = getattr(settings, 'EMAIL_HOST', 'smtp.qq.com')
    smtp_port = getattr(settings, 'EMAIL_PORT', 465)
    sender_email = getattr(settings, 'EMAIL_HOST_USER', '')
    sender_password = getattr(settings, 'EMAIL_HOST_PASSWORD', '')
    
    # 验证邮件配置
    if not sender_email or not sender_password:
        raise Exception("邮件配置不完整，请检查EMAIL_HOST_USER和EMAIL_HOST_PASSWORD设置")
    
    # 验证邮件链接（在实际应用中，这应该是前端的验证页面）
    verification_link = f"http://localhost:8000/api/v1/auth/verify-email?token={token}"
    
    subject = "请验证您的邮箱地址"
    body = f"""
    <html>
        <body>
            <h2>邮箱验证</h2>
            <p>请点击下面的链接验证您的邮箱地址：</p>
            <div style="margin: 20px 0;">
                <a href="{verification_link}" style="background-color: #007cba; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">验证邮箱</a>
            </div>
            
            <p><strong>重要提示：</strong>如果上述链接无法直接访问，请复制以下链接地址到浏览器中打开：</p>
            <div style="background-color: #f5f5f5; padding: 10px; border-radius: 4px; word-break: break-all; margin: 10px 0;">
                {verification_link}
            </div>
            
            <p>此链接将在1小时内失效。</p>
        </body>
    </html>
    """
    
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = email
    msg['Subject'] = subject
    
    msg.attach(MIMEText(body, 'html'))
    
    try:
        # 根据端口选择合适的连接方式
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port)
        else:
            server = smtplib.SMTP(smtp_server, smtp_port)
            if getattr(settings, 'EMAIL_USE_TLS', False):
                server.starttls()
        
        server.login(sender_email, sender_password)
        text = msg.as_string()
        server.sendmail(sender_email, email, text)
        server.quit()
    except smtplib.SMTPException as e:
        raise Exception(f"SMTP错误: {str(e)}")
    except Exception as e:
        raise Exception(f"邮件发送错误: {str(e)}")


def send_password_reset_email(email, token):
    """发送密码重置邮件给用户"""
    # 从设置中获取邮件配置
    smtp_server = getattr(settings, 'EMAIL_HOST', 'smtp.qq.com')
    smtp_port = getattr(settings, 'EMAIL_PORT', 465)
    sender_email = getattr(settings, 'EMAIL_HOST_USER', '')
    sender_password = getattr(settings, 'EMAIL_HOST_PASSWORD', '')
    
    # 验证邮件配置
    if not sender_email or not sender_password:
        raise Exception("邮件配置不完整，请检查EMAIL_HOST_USER和EMAIL_HOST_PASSWORD设置")
    
    # 重置密码链接
    reset_link = f"http://localhost:8000/api/v1/auth/reset-password?token={token}"
    
    subject = "密码重置请求"
    body = f"""
    <html>
        <body>
            <h2>密码重置</h2>
            <p>您收到此邮件是因为您（或其他人）请求了密码重置。</p>
            <p>如果您希望重置密码，请点击下面的链接：</p>
            <div style="margin: 20px 0;">
                <a href="{reset_link}" style="background-color: #007cba; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">重置密码</a>
            </div>
            
            <p><strong>重要提示：</strong>如果上述链接无法直接访问，请复制以下链接地址到浏览器中打开：</p>
            <div style="background-color: #f5f5f5; padding: 10px; border-radius: 4px; word-break: break-all; margin: 10px 0;">
                {reset_link}
            </div>
            
            <p>此链接将在1小时内失效。</p>
            
            <p>如果您没有请求密码重置，请忽略此邮件。</p>
        </body>
    </html>
    """
    
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = email
    msg['Subject'] = subject
    
    msg.attach(MIMEText(body, 'html'))
    
    try:
        # 根据端口选择合适的连接方式
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port)
        else:
            server = smtplib.SMTP(smtp_server, smtp_port)
            if getattr(settings, 'EMAIL_USE_TLS', False):
                server.starttls()
        
        server.login(sender_email, sender_password)
        text = msg.as_string()
        server.sendmail(sender_email, email, text)
        server.quit()
    except smtplib.SMTPException as e:
        raise Exception(f"SMTP错误: {str(e)}")
    except Exception as e:
        raise Exception(f"邮件发送错误: {str(e)}")


def get_book_info_from_douban(isbn):
    """从豆瓣API获取书籍信息"""
    # 根据API文档，使用豆瓣API获取书籍信息
    url = f"https://api.douban.com/v2/book/isbn/{isbn}"
    
    # 使用POST请求，包含apikey在请求体中
    payload = {"apikey": "0ab215a8b1977939201640fa14c66bab"}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"豆瓣API请求失败，状态码: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"请求豆瓣API时发生错误: {str(e)}")
        return None