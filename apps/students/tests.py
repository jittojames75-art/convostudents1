from rest_framework import status
from rest_framework.test import APITestCase


class StudentFeedbackAPITests(APITestCase):
    def test_feedback_crud_respond_and_summary(self):
        create_payload = {
            'student_name': 'Aarav Nair',
            'student_email': 'aarav@example.com',
            'program_title': 'Data Science and AI',
            'category': 'instructor',
            'overall_rating': 5,
            'instructor_rating': 5,
            'curriculum_rating': 4,
            'support_rating': 5,
            'title': 'Excellent mentoring',
            'comments': 'Clear explanations and practical lab exercises.',
            'suggestions': 'More weekend doubt-clearing clinics.',
            'is_anonymous': False,
        }
        res = self.client.post('/api/feedback/', create_payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        fb_id = res.data['id']
        self.assertEqual(res.data['sentiment'], 'positive')
        self.assertEqual(res.data['status'], 'new')

        list_res = self.client.get('/api/feedback/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)

        respond_res = self.client.post(
            f'/api/feedback/{fb_id}/respond/',
            {'admin_response': 'Thank you! Added weekly clinics.', 'status': 'actioned', 'responded_by': 'Admin'},
            format='json',
        )
        self.assertEqual(respond_res.status_code, status.HTTP_200_OK)
        self.assertEqual(respond_res.data['status'], 'actioned')
        self.assertEqual(respond_res.data['admin_response'], 'Thank you! Added weekly clinics.')

        summary_res = self.client.get('/api/feedback/summary/')
        self.assertEqual(summary_res.status_code, status.HTTP_200_OK)
        self.assertEqual(summary_res.data['total'], 1)
        self.assertEqual(summary_res.data['avg_overall'], 5.0)

        del_res = self.client.delete(f'/api/feedback/{fb_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
