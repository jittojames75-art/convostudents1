from rest_framework import serializers
from .models import Student, Installment, PaymentReceipt, StudentFeedback

class InstallmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Installment
        fields = '__all__'


class PaymentReceiptSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.name')
    student_email = serializers.ReadOnlyField(source='student.email')

    class Meta:
        model = PaymentReceipt
        fields = '__all__'


class StudentSerializer(serializers.ModelSerializer):
    installments = InstallmentSerializer(many=True, read_only=True)

    class Meta:
        model = Student
        fields = '__all__'


class StudentFeedbackSerializer(serializers.ModelSerializer):
    student_ref = serializers.CharField(source='student.student_id', read_only=True)

    class Meta:
        model = StudentFeedback
        fields = [
            'id', 'student', 'student_ref', 'student_name', 'student_email',
            'program_title', 'category', 'overall_rating', 'instructor_rating',
            'curriculum_rating', 'support_rating', 'title', 'comments',
            'suggestions', 'sentiment', 'status', 'is_anonymous',
            'admin_response', 'responded_by', 'responded_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


