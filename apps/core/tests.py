from rest_framework import status
from rest_framework.test import APITestCase
from apps.core.models import Organization


class OrganizationCustomizationTests(APITestCase):
    def test_organization_current_and_patch_customizations(self):
        res = self.client.get('/api/organizations/current/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        org_id = res.data['id']

        payload = {
            'subname': 'Engineering & Cybersecurity Academy',
            'tagline': 'Industry-First Training',
            'website': 'https://academy.convosis.com',
            'customizations': {
                'brandAccent': 'indigo',
                'minAttendanceThreshold': 80,
                'feedbackEnabled': True,
                'invoicePrefix': 'CONV/26-27/',
                'bankName': 'HDFC Bank',
            },
        }
        patch_res = self.client.patch(f'/api/organizations/{org_id}/', payload, format='json')
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['subname'], 'Engineering & Cybersecurity Academy')
        self.assertEqual(patch_res.data['customizations']['minAttendanceThreshold'], 80)

        org = Organization.objects.get(pk=org_id)
        self.assertEqual(org.customizations.get('brandAccent'), 'indigo')
