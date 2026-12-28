"""
REST API v1 Endpoints (/api/v1/*) for Flutter Student Mobile App — 100% SQLite/PostgreSQL Backed.
"""
import secrets
from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import PasswordResetRequest, User
from apps.admissions.models import Document
from apps.admissions.selectors import build_student_portal_payload
from apps.admissions.services import upload_document_file
from apps.clearances.models import PaymentVoucher
from apps.clearances.services import confirm_voucher_payment
from apps.core.models import Notification
from apps.housing.services import get_theme_catalog
from apps.operations.services import handle_student_portal_post
from apps.saar.client import fetch_saar_student, load_saar_registry


@api_view(['GET'])
@permission_classes([AllowAny])
def api_health_view(request):
    return Response({
        'status': 'ok',
        'mode': 'DJANGO_SQLITE_CLEAN_ARCHITECTURE',
        'saar_students_loaded': len(load_saar_registry().get('students', {})),
        'timestamp': timezone.now().isoformat(),
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def api_login_view(request):
    ident = (request.data.get('university_id') or request.data.get('username') or '').strip()
    pw = request.data.get('password') or ''
    user = authenticate(request, username=ident, password=pw)
    if not user or not user.is_active:
        return Response({'detail': 'بيانات الدخول غير صحيحة.'}, status=401)
    refresh = RefreshToken.for_user(user)
    return Response({
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'must_change_password': user.must_change_password,
        'user': {
            'id': user.id,
            'username': user.username,
            'full_name': user.full_name,
            'role': user.role,
        },
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def api_forgot_password_view(request):
    ident = (request.data.get('university_id') or request.data.get('identifier') or '').strip()
    phone = (request.data.get('phone') or '').strip()
    ref = f'SU-PWD-{secrets.token_hex(3).upper()}'
    target_u = User.objects.filter(username=ident).first()
    PasswordResetRequest.objects.create(ref_code=ref, identifier=ident, phone=phone, target_user=target_u)
    return Response({'ok': True, 'ref_code': ref, 'message': 'تم إرسال طلب استعادة كلمة المرور بنجاح.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_change_password_view(request):
    new_pw = request.data.get('new_password') or ''
    if len(new_pw) < 6:
        return Response({'ok': False, 'detail': 'كلمة المرور قصيرة.'}, status=400)
    request.user.set_password(new_pw)
    request.user.must_change_password = False
    request.user.save(update_fields=['password', 'must_change_password'])
    return Response({'ok': True, 'message': 'تم تحديث كلمة المرور بنجاح.'})


@api_view(['GET'])
@permission_classes([AllowAny])
def api_saar_preview_view(request):
    uid = (request.GET.get('university_id') or '').strip()
    rec = fetch_saar_student(uid)
    if not rec:
        return Response({'found': False, 'error': 'رقم القيد غير موجود في نظام سار.'}, status=404)
    return Response({
        'found': True,
        'already_registered': User.objects.filter(username=uid).exists(),
        'student': rec,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_student_dashboard_view(request):
    payload = build_student_portal_payload(request.user)
    if payload.get('application'):
        for d in payload['application']['documents']:
            d.pop('active_version', None)
    return Response(payload)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_student_action_view(request, action_code: str):
    ok, msg = handle_student_portal_post(request.user, action_code, request.data, request.FILES, request=request)
    return Response({'ok': ok, 'message': msg}, status=200 if ok else 400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_student_doc_upload_view(request, doc_id: int):
    doc = Document.objects.filter(id=doc_id).first()
    if not doc:
        return Response({'ok': False, 'detail': 'المستند غير موجود.'}, status=404)
    ok, msg = upload_document_file(doc, request.FILES.get('document_file') or request.FILES.get('file'), actor=request.user, request=request)
    return Response({'ok': ok, 'message': msg}, status=200 if ok else 400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_student_voucher_sync_view(request, hafitha_id: int):
    v = PaymentVoucher.objects.filter(id=hafitha_id).first()
    if not v:
        return Response({'ok': False, 'detail': 'الحافظة غير موجودة.'}, status=404)
    ok, msg = confirm_voucher_payment(v, channel='مزامنة تطبيق الجوال مع سار', actor=request.user, request=request)
    return Response({'ok': ok, 'message': msg})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_notification_read_view(request, notif_id: int = 0):
    if notif_id:
        Notification.objects.filter(id=notif_id).update(is_read=True, read_at=timezone.now())
    else:
        Notification.objects.filter(recipient_user=request.user, is_read=False).update(is_read=True, read_at=timezone.now())
    return Response({'ok': True})


@api_view(['GET'])
@permission_classes([AllowAny])
def api_card_theme_view(request):
    return Response({'themes': get_theme_catalog()})
