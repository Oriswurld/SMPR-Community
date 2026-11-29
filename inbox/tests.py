from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Conversation
from . import services


class InboxPrivacyTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.alice = U.objects.create_user('alice', password='pw')
        self.bob = U.objects.create_user('bob', password='pw')
        self.admin = U.objects.create_user('boss', password='pw', is_staff=True)
        self.c = services.start_conversation(self.alice, 'Hello', 'question', 'Is anyone there?')

    def test_member_cannot_open_someone_elses_thread(self):
        self.client.login(username='bob', password='pw')
        self.assertEqual(self.client.get(reverse('inbox:thread', args=[self.c.pk])).status_code, 404)

    def test_member_cannot_reach_admin_inbox(self):
        self.client.login(username='alice', password='pw')
        self.assertEqual(self.client.get(reverse('inbox_admin:list')).status_code, 404)
        self.assertEqual(self.client.get(reverse('inbox_admin:thread', args=[self.c.pk])).status_code, 404)

    def test_admin_can_read_and_reply(self):
        self.client.login(username='boss', password='pw')
        self.assertEqual(self.client.get(reverse('inbox_admin:thread', args=[self.c.pk])).status_code, 200)
        self.client.post(reverse('inbox_admin:thread', args=[self.c.pk]), {'body': 'Hi Alice'})
        self.assertEqual(self.c.messages.count(), 2)

    def test_unread_counts(self):
        self.assertEqual(services.unread_count(self.admin), 1)     # Alice's message
        self.assertEqual(services.unread_count(self.alice), 0)
        services.add_message(self.c, self.admin, 'Reply')
        self.assertEqual(services.unread_count(self.alice), 1)

    def test_member_reply_reopens_closed_conversation(self):
        self.c.status = Conversation.Status.CLOSED
        self.c.save()
        services.add_message(self.c, self.alice, 'One more thing')
        self.c.refresh_from_db()
        self.assertTrue(self.c.is_open)

    def test_anonymous_is_sent_to_login(self):
        self.assertEqual(self.client.get(reverse('inbox:list')).status_code, 302)
