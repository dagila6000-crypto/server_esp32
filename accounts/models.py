from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        MANAGER = 'MANAGER', 'Manager'
        OPERATOR = 'OPERATOR', 'Operator'
        CONTRACTOR = 'CONTRACTOR', 'Contractor'
        BENEFICIARY = 'BENEFICIARY', 'Beneficiary'
        STAFF = 'STAFF', 'Staff'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.BENEFICIARY)

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER

    @property
    def is_operator(self):
        return self.role == self.Role.OPERATOR

    @property
    def is_contractor(self):
        return self.role == self.Role.CONTRACTOR

    @property
    def is_beneficiary(self):
        return self.role == self.Role.BENEFICIARY

    @property
    def is_staff_role(self):
        return self.role == self.Role.STAFF
