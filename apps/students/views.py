from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Avg
from django.utils import timezone
from .models import Student, Installment, PaymentReceipt, StudentFeedback
from .serializers import (
    StudentSerializer,
    InstallmentSerializer,
    PaymentReceiptSerializer,
    StudentFeedbackSerializer,
)
from datetime import date

class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all().prefetch_related('installments')
    serializer_class = StudentSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'email', 'student_id', 'program_title']

    def create(self, request, *args, **kwargs):
        installments_data = request.data.get('installments', [])
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()

        # Create installments if provided
        for inst in installments_data:
            try:
                Installment.objects.create(
                    student=student,
                    month=inst.get('month', 1),
                    title=inst.get('title', f"Month {inst.get('month', 1)} Installment"),
                    amount=inst.get('amount', 0),
                    due_date=inst.get('dueDate') or inst.get('due_date') or date.today(),
                    status=inst.get('status', 'pending'),
                    paid_date=inst.get('paidDate') or inst.get('paid_date'),
                    transaction_ref=inst.get('transactionRef') or inst.get('transaction_ref'),
                    payment_method=inst.get('method') or inst.get('payment_method'),
                    note=inst.get('note', '')
                )
            except Exception:
                pass

        headers = self.get_success_headers(serializer.data)
        return Response(StudentSerializer(student).data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'], url_path='record-payment')
    def record_payment(self, request, pk=None):
        student = self.get_object()
        installment_id = request.data.get('installment_id')
        payment_method = request.data.get('payment_method', 'Online Card')
        transaction_ref = request.data.get('transaction_ref', f"TXN-{date.today().strftime('%Y%m%d%H%M%S')}")
        note = request.data.get('note', '')

        try:
            installment = student.installments.get(id=installment_id)
        except Installment.DoesNotExist:
            return Response({'error': 'Installment not found'}, status=status.HTTP_404_NOT_FOUND)

        installment.status = 'paid'
        installment.paid_date = date.today()
        installment.transaction_ref = transaction_ref
        installment.payment_method = payment_method
        installment.note = note
        installment.save()

        # Update student totals
        student.paid_amount += installment.amount
        student.remaining_balance = max(0, student.total_fee - student.paid_amount)
        student.save()

        # Create Receipt
        receipt = PaymentReceipt.objects.create(
            receipt_number=transaction_ref,
            student=student,
            installment=installment,
            amount=installment.amount,
            payment_date=date.today(),
            payment_method=payment_method,
            remaining_balance=student.remaining_balance
        )

        return Response({
            'message': 'Payment settled and receipt generated',
            'receipt': PaymentReceiptSerializer(receipt).data,
            'student': StudentSerializer(student).data
        })

    @action(detail=True, methods=['post'], url_path='adjust-fee')
    def adjust_fee(self, request, pk=None):
        student = self.get_object()
        new_total_fee = request.data.get('total_fee')
        new_remaining_balance = request.data.get('remaining_balance')
        installments_data = request.data.get('installments', [])

        if new_total_fee is not None:
            student.total_fee = new_total_fee
        if new_remaining_balance is not None:
            student.remaining_balance = new_remaining_balance
        else:
            student.remaining_balance = max(0, student.total_fee - student.paid_amount)
        student.save()

        for inst_data in installments_data:
            inst_id = inst_data.get('id')
            if inst_id:
                try:
                    inst = student.installments.get(id=inst_id)
                    if 'amount' in inst_data:
                        inst.amount = inst_data['amount']
                    if 'status' in inst_data:
                        inst.status = inst_data['status']
                    if 'title' in inst_data:
                        inst.title = inst_data['title']
                    inst.save()
                except Exception:
                    pass

        return Response({
            'message': 'Fee and due amount adjusted successfully',
            'student': StudentSerializer(student).data
        })


class InstallmentViewSet(viewsets.ModelViewSet):
    queryset = Installment.objects.all()
    serializer_class = InstallmentSerializer


class PaymentReceiptViewSet(viewsets.ModelViewSet):
    queryset = PaymentReceipt.objects.all().select_related('student')
    serializer_class = PaymentReceiptSerializer


class StudentFeedbackViewSet(viewsets.ModelViewSet):
    queryset = StudentFeedback.objects.all().select_related('student')
    serializer_class = StudentFeedbackSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['student_name', 'student_email', 'program_title', 'title', 'comments']

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get('category')
        fb_status = self.request.query_params.get('status')
        sentiment = self.request.query_params.get('sentiment')
        student_id = self.request.query_params.get('student_id')
        if category and category != 'all':
            qs = qs.filter(category=category)
        if fb_status and fb_status != 'all':
            qs = qs.filter(status=fb_status)
        if sentiment and sentiment != 'all':
            qs = qs.filter(sentiment=sentiment)
        if student_id:
            qs = qs.filter(student_id=student_id)
        return qs

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        overall = int(data.get('overall_rating', 5) or 5)
        if not data.get('sentiment'):
            if overall >= 4:
                data['sentiment'] = 'positive'
            elif overall == 3:
                data['sentiment'] = 'neutral'
            else:
                data['sentiment'] = 'needs_attention'
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'])
    def respond(self, request, pk=None):
        feedback = self.get_object()
        feedback.admin_response = request.data.get('admin_response', feedback.admin_response)
        feedback.status = request.data.get('status', 'reviewed')
        feedback.responded_by = request.data.get('responded_by', 'Admin')
        feedback.responded_at = timezone.now()
        feedback.save()
        return Response(StudentFeedbackSerializer(feedback).data)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        qs = StudentFeedback.objects.all()
        total = qs.count()
        agg = qs.aggregate(
            avg_overall=Avg('overall_rating'),
            avg_instructor=Avg('instructor_rating'),
            avg_curriculum=Avg('curriculum_rating'),
            avg_support=Avg('support_rating'),
        )
        return Response({
            'total': total,
            'avg_overall': round(agg['avg_overall'] or 0, 2),
            'avg_instructor': round(agg['avg_instructor'] or 0, 2),
            'avg_curriculum': round(agg['avg_curriculum'] or 0, 2),
            'avg_support': round(agg['avg_support'] or 0, 2),
            'positive_count': qs.filter(sentiment='positive').count(),
            'needs_attention_count': qs.filter(sentiment='needs_attention').count(),
            'pending_count': qs.filter(status='new').count(),
        })


