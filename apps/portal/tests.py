from django.core.management import call_command
from django.test import Client, TestCase


class SpokenVaniPlatformTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_spokenvani')

    def test_public_pages_return_200(self):
        client = Client()
        urls = [
            '/',
            '/courses/',
            '/courses/spoken-english/',
            '/online-spoken-english-classes-in-india/',
            '/about/',
            '/trainers/',
            '/reviews/',
            '/blogs/',
            '/blogs/how-to-stop-translating-in-your-head/',
            '/branches/',
            '/branches/online-live-academy/',
            '/contact/',
            '/book-demo/',
            '/search/?q=spoken',
            '/privacy-policy/',
            '/terms-and-conditions/',
            '/robots.txt',
            '/sitemap.xml',
            '/google38416d9b53a3f500.html',
        ]
        for url in urls:
            res = client.get(url)
            self.assertEqual(res.status_code, 200, f'Failed on {url}')

    def test_public_inquiry_api_and_duplicate_merge(self):
        client = Client()
        bad = client.post('/api/v1/public/inquiries/', {'name': 'A', 'phone': '123', 'consent': False}, content_type='application/json')
        self.assertEqual(bad.status_code, 400)

        ok = client.post('/api/v1/public/inquiries/', {
            'name': 'Test Learner',
            'phone': '+91 99988 77766',
            'course': 'spoken-english',
            'preferred_mode': 'online',
            'consent': True,
        }, content_type='application/json')
        self.assertEqual(ok.status_code, 201)
        self.assertTrue(ok.json()['ok'])

        dup = client.post('/api/v1/public/inquiries/', {
            'name': 'Test Learner',
            'phone': '+91 99988 77766',
            'course': 'spoken-english',
            'preferred_mode': 'online',
            'consent': True,
        }, content_type='application/json')
        self.assertEqual(dup.status_code, 200)
        self.assertTrue(dup.json()['duplicate_merged'])

    def test_role_based_access_control(self):
        client = Client()
        # Unauthenticated redirects to login
        self.assertEqual(client.get('/app/admin/').status_code, 302)

        # Student cannot access Admin ERP
        client.login(username='student', password='Password123!')
        self.assertEqual(client.get('/app/admin/').status_code, 403)
        for url in ['/app/student/', '/app/student/schedule/', '/app/student/attendance/', '/app/student/fees/', '/app/student/assignments/']:
            self.assertEqual(client.get(url).status_code, 200, f'Student failed on {url}')

        # Trainer cannot access Admin Fees
        client.login(username='trainer', password='Password123!')
        self.assertEqual(client.get('/app/admin/fees/').status_code, 403)
        for url in ['/app/trainer/', '/app/trainer/batches/', '/app/trainer/homework/']:
            self.assertEqual(client.get(url).status_code, 200, f'Trainer failed on {url}')

        # Admin can access all ERP pages
        client.login(username='admin', password='Password123!')
        for url in ['/app/admin/', '/app/admin/crm/', '/app/admin/demos/', '/app/admin/students/', '/app/admin/courses/', '/app/admin/batches/', '/app/admin/attendance/', '/app/admin/fees/', '/app/admin/cms/', '/app/admin/reports/', '/app/admin/settings/']:
            self.assertEqual(client.get(url).status_code, 200, f'Admin failed on {url}')

    def test_live_classroom_flow(self):
        from apps.academics.models import Batch, LiveRoom
        client = Client()
        batch = Batch.objects.filter(trainer__username='trainer').first()

        # Trainer starts live room
        client.login(username='trainer', password='Password123!')
        res = client.get(f'/app/trainer/batch/{batch.id}/start-room/')
        self.assertEqual(res.status_code, 302)
        room = LiveRoom.objects.filter(batch=batch, is_live=True).first()
        self.assertIsNotNone(room)

        # Student joins live room
        client.login(username='student', password='Password123!')
        join_res = client.get(f'/app/room/{room.room_code}/')
        self.assertEqual(join_res.status_code, 200)

        # Native WebRTC signaling & chat APIs
        api_join = client.post(f'/app/room/{room.room_code}/api/join/', {'peer_id': 'p1', 'display_name': 'Aarav', 'role': 'student'}, content_type='application/json')
        self.assertEqual(api_join.status_code, 200)
        api_chat = client.post(f'/app/room/{room.room_code}/api/chat/', {'sender_name': 'Aarav', 'text': 'Hello batch!'}, content_type='application/json')
        self.assertEqual(api_chat.status_code, 200)
        api_sync = client.post(f'/app/room/{room.room_code}/api/sync/', {'peer_id': 'p1', 'last_msg_id': 0}, content_type='application/json')
        self.assertEqual(api_sync.status_code, 200)
        self.assertEqual(len(api_sync.json()['messages']), 1)

        # Trainer ends live room
        client.login(username='trainer', password='Password123!')
        end_res = client.post(f'/app/room/{room.room_code}/end/')
        self.assertEqual(end_res.status_code, 302)
        room.refresh_from_db()
        self.assertFalse(room.is_live)
