from django.test import TestCase
#from django.contrib.auth import get_user_model
from .models import NewAccount


class UserAccountTest(TestCase):

    def test_new_superuser(self):
        db = NewAccount
        super_user = db.objects.create_superuser(
            email='testuser@super.com',
            user_name='username',
            first_name='firstname',
            password='password',
        )
        self.assertEqual(super_user.email, 'testuser@super.com')
        self.assertEqual(super_user.user_name, 'username')
        self.assertEqual(super_user.first_name, 'firstname')
        self.assertTrue(super_user.is_superuser)
        self.assertTrue(super_user.is_staff)
        self.assertTrue(super_user.is_active)
        self.assertEqual(str(super_user), 'username')

        with self.assertRaises(ValueError):
            db.objects.create_superuser(
                email='testuser@super.com', user_name='username1',
                first_name='first_name', password='password', is_superuser=False,
            )

        with self.assertRaises(ValueError):
            db.objects.create_superuser(
                email='testuser@super.com', user_name='username1',
                first_name='first_name', password='password', is_staff=False,
            )

        with self.assertRaises(ValueError):
            db.objects.create_superuser(
                email='testuser@super.com', user_name='username1',
                first_name='first_name', password='password', is_active=False,
            )

        with self.assertRaises(ValueError):
            db.objects.create_superuser(
                email='', user_name='username1',
                first_name='first_name', password='password',
            )

    def test_new_user(self):
        db = NewAccount
        user = db.objects.create_user(
            email='testuser@user.com',
            user_name='username',
            first_name='firstname',
            password='password',
        )
        self.assertEqual(user.email, 'testuser@user.com')
        self.assertEqual(user.user_name, 'username')
        self.assertEqual(user.first_name, 'firstname')
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password('password'))
        self.assertEqual(str(user), 'username')

        with self.assertRaises(ValueError):
            db.objects.create_user(
                email='', user_name='a', first_name='first_name', password='password',
            )

def test_email_is_normalized(self):
    user = NewAccount.objects.create_user(
        email="  Mostafa@GMAIL.com ",
        user_name="mostafa",
        first_name="Mostafa",
        password="password",
    )
    self.assertEqual(user.email, "mostafa@gmail.com")
