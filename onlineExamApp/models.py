
from datetime import timezone
from sqlite3 import Date
from django.db import models
from django.forms import ValidationError
from django.contrib.auth.models import AbstractUser
from django.db import transaction as db_transaction




# Create your models here.

class BaseEntity(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True   # <--- important

class SystemConstant(BaseEntity):
    description = models.CharField(max_length=255)
    category = models.CharField(max_length=100, null=True, blank=True)
    parent = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name="children"
    )
    is_active = models.BooleanField(default=True)
    class Meta:
        db_table = 'system_constant'
    def __str__(self):
        return f"{self.description} ({self.category})" if self.category else self.description 

class Party(BaseEntity):
    """The core entity that represents any person or organization"""
    PARTY_TYPES = (
        ('PERSON', 'Person'),
        ('ORGANIZATION', 'Organization'),
    )
    
    party_type = models.CharField(max_length=20, choices=PARTY_TYPES)
    
    
    class Meta:
        db_table = 'party'
        verbose_name_plural = 'parties'
    
    def __str__(self):
        # This will be implemented in the child models
        if hasattr(self, 'person'):
            return str(self.person)
        elif hasattr(self, 'organization'):
            return str(self.organization)
        return f"Party #{self.id}"

class Person(BaseEntity):
    """Details specific to individual people"""
    party = models.OneToOneField(
        Party, 
        on_delete=models.CASCADE, 
        primary_key=True,
        related_name='person'
    )
    first_name = models.CharField(max_length=150)
    second_name = models.CharField(max_length=150, null=True, blank=True)
    third_name = models.CharField(max_length=150, null=True, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    
    class Meta:
        db_table = 'person'
    
    def __str__(self):
        names = [self.first_name, self.second_name, self.third_name]
        return " ".join([name for name in names if name])

class Organization(BaseEntity):
    """Details specific to companies and organizations with hierarchy support"""
    party = models.OneToOneField(
        Party, 
        on_delete=models.CASCADE, 
        primary_key=True,
        related_name='organization'
    )
    legal_name = models.CharField(max_length=255)
    trade_name = models.CharField(max_length=255, null=True, blank=True)
    tax_id = models.CharField(max_length=50, null=True, blank=True)
    website = models.URLField(null=True, blank=True)
    founded_date = models.DateField(null=True, blank=True)
    
    # Organizational hierarchy - self-referencing
    parent_organization = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='child_organizations'
    )
    
    # Organization type classification
    ORGANIZATION_TYPES = (
        ('COMPANY', 'Company'),
        ('BRANCH', 'Branch'),
        ('DIVISION', 'Division'),
        ('DEPARTMENT', 'Department'),
        ('TEAM', 'Team'),
        ('BUSINESS_UNIT', 'Business Unit'),
        ('SUBSIDIARY', 'Subsidiary'),
    )
    organization_type = models.CharField(
        max_length=20, 
        choices=ORGANIZATION_TYPES,
        default='COMPANY'
    )
    
    class Meta:
        db_table = 'organization'   # <-- fixed typo
        unique_together = [['party']]
    
    def __str__(self):
        return self.trade_name or self.legal_name
    
    @property
    def is_root_organization(self):
        return self.parent_organization is None
    
    def get_all_children(self, include_self=False):
        """Get all descendant organizations"""
        children = []
        if include_self:
            children.append(self)
        for child in self.child_organizations.all():
            children.extend(child.get_all_children(include_self=True))
        return children
    
    def get_hierarchy_path(self):
        """Get the full organizational path"""
        path = []
        current = self
        while current:
            path.insert(0, current)
            current = current.parent_organization
        return path

    """Links parties to the roles they play (this is the powerful part!)"""
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    # Role-specific attributes (e.g., job title for employees)
    custom_attribute = models.CharField(max_length=255, null=True, blank=True)
    
    class Meta:
        db_table = 'orginization'
        unique_together = [['party',]]
    
    def __str__(self):
        return f"{self.party}"
class User(AbstractUser):
    # Extra fields
    partner = models.ForeignKey(Party, on_delete=models.PROTECT,null=True,related_name="users")
    is_active = models.BooleanField(default=True)  # override if you want custom rules
    profile_picture = models.ImageField(upload_to="profiles/", null=True, blank=True)
    def __str__(self):
        return f"{self.username} ({self.partner})" 
class EvaluationTransaction(BaseEntity):
    STATUS_CHOICES = [
        (0, "Draft"),
        (1, "Submitted"),
        (2, "Cancelled"),
    ]

    # Example adapted fields (you may adjust as needed)
    document_type = models.ForeignKey(
        SystemConstant,
        on_delete=models.PROTECT,
        related_name='evaluation_transactions_document_type',
        default=1
    )
    partner = models.ForeignKey(
        Party,  # student or candidate
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='evaluation_transactions_psrtner'
    )
    code = models.CharField(max_length=140, blank=True)  # exam code or naming series
    status = models.IntegerField(choices=STATUS_CHOICES, default=0)
    issued_date = models.DateField(default=Date.today)
    net_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='transactions'
    )
    # 👇 self-referential One-to-Many
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="attempts"
    )
    note = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'evaluation_transaction'

    def __str__(self):
        return f"EvaluationTransaction {self.id} ({self.get_status_display()})"


class Choice(models.Model):   
    description = models.TextField(unique=True)  # choice text
    class Meta:
        db_table = "choice"

    def __str__(self):
        return f"{self.description[:40] if self.description else ''}"


class Question(models.Model):
    description = models.TextField(null=True, blank=True)  # main question text
    hint = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    choices = models.ManyToManyField(
        Choice,
        related_name="questions",
        blank=True
    )

    class Meta:
        db_table = "question"
        ordering = ["id"]

    def __str__(self):
        return f"Question {self.id}: {self.description[:50] if self.description else ''}"


class EvaluationSheet(BaseEntity):
    code = models.CharField(max_length=50, null=True, blank=True)
    evaluation_transaction = models.ForeignKey(
        EvaluationTransaction,  # link to your EvaluationTransaction model
        on_delete=models.CASCADE,
        related_name="sheets"
    )
    question = models.ForeignKey(
        "Question",  # assuming you have a Question model
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evaluation_sheets"
    )
    points = models.DecimalField(  # numeric instead of string
        max_digits=6, decimal_places=2, null=True, blank=True
    )
    time_required_seconds = models.IntegerField(  # clearer than string
        null=True, blank=True
    )
    is_bonus = models.BooleanField(default=False)

    
    class Meta:
        db_table = "evaluation_sheet"

    def __str__(self):
        return f"EvaluationSheet {self.id} - {self.code or ''}"

class AnswerSheet(BaseEntity):
    """
    Represents a student's answer to a question, linked to an evaluation transaction
    and a specific evaluation sheet entry.
    """
    evaluation_transaction = models.ForeignKey(
        "EvaluationTransaction",   # The parent transaction (e.g., exam attempt)
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="answer_sheets"
    )
    evaluation_sheet = models.ForeignKey(
        "EvaluationSheet",   # The specific question setup
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="answers"
    )
    answered_choice = models.ForeignKey(Choice,                                      
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    points_obtained = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Marks/points obtained for this answer"
    )
    note = models.TextField(
        null=True,
        blank=True,
        help_text="Optional teacher/examiner remark"
    )

    class Meta:
        db_table = "answer_sheet"

    def __str__(self):
        return f"AnswerSheet {self.id} ({self.evaluation_transaction})"
class CorrectAnswer(BaseEntity):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="correct_answers")
    choice=models.ForeignKey(Choice,on_delete=models.CASCADE)
    def __str__(self):
        return f"Correct answer for: -> {self.choice.id}"
    

from django.contrib.auth import get_user_model
User = get_user_model()

class Configuration(BaseEntity):
    constant = models.ForeignKey(SystemConstant, on_delete=models.CASCADE, unique=True)
    current_value = models.TextField()
    previous_value = models.TextField(null=True, blank=True)
    description=models.TextField(null=True,blank=True)
    

    class Meta:
        db_table = "configuration"

    def __str__(self):
        return f"{self.constant.id}: {self.current_value}"

    def update_value(self, new_value, user=None):
        """
        Safely update configuration: move current → previous and save new value
        """
        if str(new_value) != str(self.current_value):
            self.previous_value = self.current_value
            self.current_value = new_value
            self.save()
