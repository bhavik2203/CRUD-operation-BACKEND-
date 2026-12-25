# Software License Management System - Assignment 02

## Setup
Backend:

    pip install -r requirements.txt
    python manage.py migrate
    python manage.py seed_demo --password "<your-demo-password>"
    python manage.py runserver

Frontend (its own repository):

    npm install
    npm start

Settings are read from environment variables (see .env.example; set them in your terminal).

Demo users: demo_super, demo_admin, demo_manager, demo_employee.

## Implemented
- Register, login, logout, JWT refresh, lockout after 5 failed logins
- Four roles with backend permissions on licenses and master data
- Role request at registration, approved by Super Admin (API)
- User list, role and active status (API)
- Department, Employee and Software APIs
- Dashboard: summary cards, licenses by department, upcoming expirations
- Soft delete

## Pending
- License assign, revoke, transfer; renewal
- Change, forgot and reset password
- Expiry levels, notifications, management command for expiry
- Charts, renewal expenses, recent activity on dashboard
- Search, filters, pagination; recycle bin and restore
- Full activity logs; Excel import/export; remaining PDF reports
- Angular reactive forms, guards, lazy routes
- Automated tests, test report, ER diagram
