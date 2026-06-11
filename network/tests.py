from django.test import TestCase, Client
from django.urls import reverse
from .models import User, Post

class NetworkTestCase(TestCase):
    def setUp(self):
        # Create users
        self.u1 = User.objects.create_user(username="alice", email="alice@example.com", password="password")
        self.u2 = User.objects.create_user(username="bob", email="bob@example.com", password="password")
        
        # Create posts
        self.p1 = Post.objects.create(user=self.u1, content="Alice's first post")
        self.p2 = Post.objects.create(user=self.u2, content="Bob's first post")

    def test_user_creation(self):
        self.assertEqual(User.objects.count(), 2)

    def test_post_creation(self):
        self.assertEqual(Post.objects.count(), 2)
        self.assertEqual(self.p1.content, "Alice's first post")

    def test_follow_relationship(self):
        self.u1.following.add(self.u2)
        self.assertTrue(self.u1.following.filter(pk=self.u2.pk).exists())
        self.assertTrue(self.u2.followers.filter(pk=self.u1.pk).exists())

    def test_like_post(self):
        self.p1.likes.add(self.u2)
        self.assertEqual(self.p1.likes.count(), 1)
        self.assertTrue(self.p1.likes.filter(pk=self.u2.pk).exists())

    def test_index_view(self):
        c = Client()
        response = c.get(reverse("index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "first post")

    def test_profile_view(self):
        c = Client()
        response = c.get(reverse("profile", args=[self.u1.username]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "first post")

    def test_edit_post_unauthorized(self):
        c = Client()
        # Non-logged in edit post
        response = c.post(reverse("edit_post", args=[self.p1.id]), data={"content": "New content"})
        # Should redirect to login since it's @login_required
        self.assertEqual(response.status_code, 302)

    def test_edit_post_authorized(self):
        c = Client()
        c.login(username="alice", password="password")
        json_data = '{"content": "Alice\'s edited post"}'
        response = c.post(reverse("edit_post", args=[self.p1.id]), data=json_data, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.content, "Alice's edited post")

    def test_edit_post_other_user(self):
        c = Client()
        c.login(username="bob", password="password")
        response = c.post(reverse("edit_post", args=[self.p1.id]), data='{"content": "Bob tries to edit Alice\'s post"}', content_type="application/json")
        self.assertEqual(response.status_code, 403)
