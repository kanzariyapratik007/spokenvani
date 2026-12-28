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

    def test_online_classes_seo_and_indexability(self):
        import json
        import re
        client = Client()

        # Legacy URL and missing trailing slash redirect cleanly
        redir = client.get('/online-english-classes/')
        self.assertEqual(redir.status_code, 301)
        self.assertEqual(redir['Location'], '/online-spoken-english-classes-in-india/')
        slash_redir = client.get('/online-spoken-english-classes-in-india')
        self.assertEqual(slash_redir.status_code, 301)

        # Target page metadata, canonical (even with query params), JSON-LD, and placeholder filtering
        res = client.get('/online-spoken-english-classes-in-india/?utm_source=test')
        self.assertEqual(res.status_code, 200)
        html = res.content.decode('utf-8')
        self.assertIn('<title>Online Spoken English Classes in India | SpokenVani</title>', html)
        self.assertIn('Join online spoken English classes in India with SpokenVani. Practise speaking, grammar and pronunciation in live classes. Book your free demo.', html)
        self.assertNotIn('name="keywords"', html)
        self.assertEqual(len(re.findall(r'<link rel="canonical"', html)), 1)
        self.assertIn('<link rel="canonical" href="https://spokenvani.com/online-spoken-english-classes-in-india/">', html)
        self.assertNotIn('127.0.0.1', html)
        self.assertNotIn('AggregateRating', html)
        self.assertNotIn('Riya Desai', html)
        self.assertNotIn('Meera Kulkarni', html)

        # Heading hierarchy: single H1 and no skipped heading levels inside <main>
        main_html = re.search(r'<main>(.*?)</main>', html, flags=re.S).group(1)
        self.assertEqual(len(re.findall(r'<h1\b', main_html)), 1)
        heading_levels = [int(lvl) for lvl in re.findall(r'<h([1-6])\b', main_html)]
        for prev, curr in zip(heading_levels, heading_levels[1:]):
            self.assertLessEqual(curr, prev + 1, f'Skipped heading level: h{prev} -> h{curr}')

        # Validate all JSON-LD blocks parse cleanly and FAQPage matches visible <details>
        scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, flags=re.S)
        self.assertGreaterEqual(len(scripts), 2)
        faq_schema_count = 0
        for block in scripts:
            parsed = json.loads(block)
            if '@graph' in parsed:
                for node in parsed['@graph']:
                    if node.get('@type') == 'FAQPage':
                        faq_schema_count = len(node.get('mainEntity', []))
        visible_faq_count = len(re.findall(r'<section class="section" id="faq".*?</section>', html, flags=re.S)[0].split('<details')) - 1
        self.assertEqual(faq_schema_count, visible_faq_count)
        self.assertEqual(visible_faq_count, 18)

        # Verify expanded sections & DB-driven learning resources
        for expected_heading in [
            'Detailed Spoken English Course Curriculum',
            'Common English Speaking Challenges and How to Overcome Them',
            'Practical English Speaking Examples',
            'How to Choose the Right Online Spoken English Classes in India',
            'Daily Practice Plan to Improve Your Spoken English',
            'How Learning Progress Can Be Evaluated',
            'Live Online Learning vs Recorded English Lessons',
            'Group Classes vs One-on-One English Coaching',
            'Course Completion and Continued Learning',
            'English Learning Resources',
        ]:
            self.assertIn(expected_heading, html)

        # Search pages use noindex, follow; robots & sitemap use production HTTPS URLs
        search_res = client.get('/search/?q=english')
        self.assertEqual(search_res.status_code, 200)
        self.assertIn('noindex, follow', search_res.content.decode('utf-8'))

        robots_txt = client.get('/robots.txt').content.decode('utf-8')
        self.assertIn('Disallow: /app/', robots_txt)
        self.assertIn('Disallow: /search/', robots_txt)
        self.assertIn('Sitemap: https://spokenvani.com/sitemap.xml', robots_txt)

        sitemap_xml = client.get('/sitemap.xml').content.decode('utf-8')
        self.assertIn('https://spokenvani.com/online-spoken-english-classes-in-india/', sitemap_xml)
        self.assertNotIn('127.0.0.1', sitemap_xml)
        self.assertNotIn('/app/', sitemap_xml)
