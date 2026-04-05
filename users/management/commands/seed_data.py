import random
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from users.models import User
from records.models import FinancialRecord


class Command(BaseCommand):
    help = 'Seeds the database with sample users and financial records'

    def handle(self, *args, **kwargs):
        self.stdout.write('🌱 Seeding database...')

        # Create users
        users_data = [
            {'username': 'admin_user', 'password': 'Admin@123', 'role': 'admin',
             'email': 'admin@finance.com', 'first_name': 'Admin', 'last_name': 'User'},
            {'username': 'analyst_user', 'password': 'Analyst@123', 'role': 'analyst',
             'email': 'analyst@finance.com', 'first_name': 'Analyst', 'last_name': 'User'},
            {'username': 'viewer_user', 'password': 'Viewer@123', 'role': 'viewer',
             'email': 'viewer@finance.com', 'first_name': 'Viewer', 'last_name': 'User'},
        ]

        created_users = []
        for u in users_data:
            user, created = User.objects.get_or_create(username=u['username'])
            if created:
                user.set_password(u['password'])
                user.role = u['role']
                user.email = u['email']
                user.first_name = u['first_name']
                user.last_name = u['last_name']
                user.save()
                self.stdout.write(f'  ✅ Created user: {u["username"]} ({u["role"]})')
            else:
                self.stdout.write(f'  ⚠️  User already exists: {u["username"]}')
            created_users.append(user)

        # Sample financial records
        income_categories = ['salary', 'freelance', 'investment', 'other']
        expense_categories = ['rent', 'food', 'transport', 'utilities',
                              'entertainment', 'healthcare', 'shopping', 'education']

        income_samples = [
            (50000, 'salary', 'Monthly salary credit'),
            (15000, 'freelance', 'Web design project payment'),
            (8000, 'investment', 'Stock dividends received'),
            (12000, 'freelance', 'Consulting fee'),
            (3000, 'investment', 'Mutual fund returns'),
            (60000, 'salary', 'Salary + bonus'),
            (5000, 'other', 'Cashback and rewards'),
        ]

        expense_samples = [
            (15000, 'rent', 'Monthly apartment rent'),
            (4500, 'food', 'Groceries and dining'),
            (2000, 'transport', 'Petrol and cab rides'),
            (3500, 'utilities', 'Electricity and internet bill'),
            (2500, 'entertainment', 'OTT subscriptions and movies'),
            (1800, 'healthcare', 'Doctor consultation and medicines'),
            (6000, 'shopping', 'Clothing and accessories'),
            (5000, 'education', 'Online courses'),
            (1200, 'food', 'Restaurant outings'),
            (800, 'transport', 'Monthly metro pass'),
        ]

        admin_user = created_users[0]
        analyst_user = created_users[1]

        # Create records for past 6 months
        today = date.today()
        records_created = 0

        for month_offset in range(6):
            record_date = today - timedelta(days=30 * month_offset)

            for amount, category, notes in income_samples:
                variation = random.uniform(0.85, 1.15)
                FinancialRecord.objects.create(
                    created_by=random.choice([admin_user, analyst_user]),
                    amount=round(amount * variation, 2),
                    type='income',
                    category=category,
                    date=record_date - timedelta(days=random.randint(0, 15)),
                    notes=notes,
                )
                records_created += 1

            for amount, category, notes in expense_samples:
                variation = random.uniform(0.8, 1.2)
                FinancialRecord.objects.create(
                    created_by=random.choice([admin_user, analyst_user]),
                    amount=round(amount * variation, 2),
                    type='expense',
                    category=category,
                    date=record_date - timedelta(days=random.randint(0, 15)),
                    notes=notes,
                )
                records_created += 1

        self.stdout.write(f'  ✅ Created {records_created} financial records')
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('✅ Seeding complete!'))
        self.stdout.write('')
        self.stdout.write('📋 Login credentials:')
        self.stdout.write('  admin_user   / Admin@123    → Admin')
        self.stdout.write('  analyst_user / Analyst@123  → Analyst')
        self.stdout.write('  viewer_user  / Viewer@123   → Viewer')
        self.stdout.write('')
        self.stdout.write('🌐 Swagger UI: http://127.0.0.1:8000/api/docs/')
