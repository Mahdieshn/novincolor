import io
import tempfile

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from accounts.models import User
from .homepage import HomeItem, HomePage, HomeSection, HomeStep, validate_home_link


class HomepageApiTests(TestCase):
    def test_initial_content_and_images_are_present(self):
        response = self.client.get('/api/homepage/')
        self.assertEqual(response.status_code, 200)
        content = response.json()
        self.assertEqual(len(content['sections']), 10)
        hero = content['sections'][0]
        self.assertEqual(hero['key'], 'hero')
        self.assertEqual(len(hero['items']), 3)
        images = [item['image'] for section in content['sections'] for item in section['items'] if item['image']]
        self.assertEqual(len(images), 8)
        self.assertEqual(len(set(images)), 8)
        self.assertTrue(all(url.startswith('/media/homepage/') for url in images))

    def test_edits_visibility_and_order_are_reflected_immediately(self):
        section = HomeSection.objects.get(key='hero')
        section.note = 'متن جدید صاحب فروشگاه'
        section.save()
        items = list(section.items.all())
        items[0].is_active = False
        items[0].save()
        items[2].sort_order = 0
        items[2].title = 'اسلاید ویرایش‌شده'
        items[2].save()
        data = self.client.get('/api/homepage/').json()['sections'][0]
        self.assertEqual(data['note'], section.note)
        self.assertEqual([item['id'] for item in data['items']], [items[2].pk, items[1].pk])
        self.assertEqual(data['items'][0]['title'], items[2].title)
        section.is_active = False
        section.save()
        self.assertNotIn('hero', [s['key'] for s in self.client.get('/api/homepage/').json()['sections']])

    def test_guide_steps_are_editable_and_ordered(self):
        guide = HomeItem.objects.filter(section__key='routine').first()
        guide.steps.update(sort_order=10)
        step = HomeStep.objects.create(item=guide, sort_order=0, title='مرحله جدید', description='راهنمای جدید', link_url='/products')
        sections = self.client.get('/api/homepage/').json()['sections']
        routine = next(s for s in sections if s['key'] == 'routine')
        self.assertEqual(routine['items'][0]['steps'][0]['id'], step.pk)

    def test_public_endpoint_cannot_edit_content(self):
        self.assertEqual(self.client.post('/api/homepage/', {'seo_title': 'تغییر'}).status_code, 405)
        self.assertNotEqual(HomePage.objects.get(pk=1).seo_title, 'تغییر')

    def test_link_validation(self):
        for link in ['/products', '/search?q=پولیش', '/#care-routine', '']:
            validate_home_link(link)
        for link in ['javascript:alert(1)', '//evil.example', '/\\evil.example', 'https://evil.example', '/\nevil']:
            with self.assertRaises(ValidationError):
                validate_home_link(link)


@override_settings(ADMIN_GATE_ENABLED=False)
class HomepageAdminTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser('09120000111', 'local-test-password')
        self.client.force_login(self.staff)

    def test_admin_forms_have_upload_fields_preview_and_guide_steps(self):
        hero = HomeSection.objects.get(key='hero')
        response = self.client.get(f'/admin/pages/homesection/{hero.pk}/change/')
        self.assertContains(response, 'type="file"')
        self.assertContains(response, '/media/homepage/initial/hero-car-banner.webp')
        guide = HomeItem.objects.filter(section__key='routine').first()
        response = self.client.get(f'/admin/pages/homeitem/{guide.pk}/change/')
        self.assertContains(response, 'steps-TOTAL_FORMS')
        self.assertContains(response, 'name="image"')

    def test_upload_replaces_the_public_image(self):
        item = HomeItem.objects.filter(section__key='hero').first()
        buffer = io.BytesIO()
        Image.new('RGB', (30, 20), 'red').save(buffer, 'PNG')
        with tempfile.TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            response = self.client.post(f'/admin/pages/homeitem/{item.pk}/change/', {
                'title': 'عنوان تازه صاحب فروشگاه', 'is_active': 'on', 'sort_order': 0,
                'image': SimpleUploadedFile('replacement.png', buffer.getvalue(), content_type='image/png'),
                'image_alt': 'تصویر تازه',
            })
            self.assertEqual(response.status_code, 302)
            item.refresh_from_db()
            self.assertTrue(item.image.storage.exists(item.image.name))
            hero = self.client.get('/api/homepage/').json()['sections'][0]
            self.assertEqual(hero['items'][0]['image'], item.image.url)
            self.assertEqual(hero['items'][0]['image_alt'], 'تصویر تازه')
            self.assertEqual(hero['items'][0]['title'], 'عنوان تازه صاحب فروشگاه')

    def test_singleton_and_fixed_sections_cannot_be_added_or_deleted(self):
        self.assertEqual(self.client.get('/admin/pages/homepage/add/').status_code, 403)
        self.assertEqual(self.client.get('/admin/pages/homesection/add/').status_code, 403)
        self.assertEqual(self.client.get('/admin/pages/homepage/1/delete/').status_code, 403)
