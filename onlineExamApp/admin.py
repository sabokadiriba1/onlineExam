from django.contrib import admin
from django.urls import path

from onlineExamApp.models import Organization, Party, Person, User,Question, Choice

from django import forms
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse
import csv

from .services import QuestionCsvService  # Import your service

# Register your models here.
from django.contrib import admin
from .models import (
    AnswerSheet,
    Configuration,
    CorrectAnswer,
    SystemConstant,
    Party, Person, Organization,
    User,
    EvaluationTransaction,
    Choice, Question, EvaluationSheet,
  
)


# ---------------------------
# Inline Configurations
# ---------------------------

class PersonInline(admin.StackedInline):
    model = Person
    extra = 0
    can_delete = False


class OrganizationInline(admin.StackedInline):
    model = Organization
    extra = 0
    can_delete = False


class EvaluationSheetInline(admin.TabularInline):
    model = EvaluationSheet
    extra = 1

class CorrectAnswerInline(admin.TabularInline):
    model = CorrectAnswer
    extra = 1
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # Limit choices only to the current Question's choices
        if db_field.name == "choice":
            obj_id = request.resolver_match.kwargs.get('object_id')  # parent Question id
            if obj_id:
                kwargs["queryset"] = Question.objects.get(pk=obj_id).choices.all()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# ---------------------------
# Model Admins
# ---------------------------

@admin.register(SystemConstant)
class SystemConstantAdmin(admin.ModelAdmin):
    list_display = ("description", "category", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("description", "category")


@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ("id", "party_type")
    search_fields = ("id", "party_type")
    inlines = [PersonInline, OrganizationInline]


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "is_active", "partner")
    list_filter = ("is_active", "is_superuser")
    search_fields = ("username", "email")


@admin.register(EvaluationTransaction)
class EvaluationTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "document_type", "partner", "status", "issued_date","partner", "net_total", "grand_total")
    list_filter = ("status", "issued_date")
    search_fields = ("code", "partner__id")
    inlines = [EvaluationSheetInline]


@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ("id","description")
    search_fields = ("description",)


@admin.register(EvaluationSheet)
class EvaluationSheetAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "evaluation_transaction", "question", "points", "is_bonus")
    list_filter = ("is_bonus",)
    search_fields = ("code",)

@admin.register(AnswerSheet)
class AnswerSheetAdmin(admin.ModelAdmin):
    list_display = ("id", "evaluation_transaction", "evaluation_sheet", "answered_choice", "points_obtained")
    list_filter = ("evaluation_transaction",)
    search_fields = ("answer_text",)
@admin.register(CorrectAnswer)
class CorrectAnswerAdmin(admin.ModelAdmin):
    list_display = ('id', 'question', 'choice')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "choice":
            # If a question is already selected, filter choices
            if request.resolver_match.kwargs.get('object_id'):
                obj_id = request.resolver_match.kwargs['object_id']
                try:
                    correct_answer = CorrectAnswer.objects.get(pk=obj_id)
                    kwargs["queryset"] = correct_answer.question.choices.all()
                except CorrectAnswer.DoesNotExist:
                    pass
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

class CsvImportForm(forms.Form):
    csv_file = forms.FileField()

class CsvImportForm(forms.Form):
    csv_file = forms.FileField()

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['id', 'description', 'is_active', 'choices_count']
    list_filter = ['is_active']
    search_fields = ['description']
    inlines = [CorrectAnswerInline]
    # NOW this will work because the template exists in the right location
    change_list_template = "admin/questions_changelist.html"
    
    def choices_count(self, obj):
        return obj.choices.count()
    choices_count.short_description = 'Choices'
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'import-csv/',
                self.admin_site.admin_view(self.import_csv),
                name='questions_import_csv',
            ),
        ]
        return custom_urls + urls
    
    def import_csv(self, request):
        """
        Custom admin view for CSV import
        """
        if request.method == "POST":
            csv_file = request.FILES.get("csv_file")
            
            if not csv_file:
                self.message_user(request, "No CSV file provided", messages.ERROR)
                return redirect("..")
            
            # Use your existing service
            result = QuestionCsvService.process_csv_file(csv_file)
            
            if result['success']:
                self.message_user(
                    request, 
                    f"Successfully imported {result['processed_count']} questions",
                    messages.SUCCESS
                )
            elif result['processed_count'] > 0:
                self.message_user(
                    request,
                    f"Imported {result['processed_count']} questions with {result['error_count']} errors",
                    messages.WARNING
                )
                for error in result['errors'][:5]:
                    self.message_user(request, error, messages.ERROR)
            else:
                self.message_user(
                    request,
                    "Failed to import any questions",
                    messages.ERROR
                )
                for error in result['errors'][:5]:
                    self.message_user(request, error, messages.ERROR)
            
            return redirect("..")
        
        # Download template
        if request.GET.get('download_template'):
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="question_import_template.csv"'
            
            writer = csv.writer(response)
            writer.writerow([
                'QuestionDescription', 'Hint', 'IsActive',
                'Choice1Description', 'Choice2Description', 
                'Choice3Description', 'Choice4Description', 'Choice5Description'
            ])
            
            writer.writerow([
                'What is the capital of France?', 'Think of European capital', 'true',
                'London', 'Berlin', 'Paris', 'Madrid', 'Rome'
            ])
            
            return response
        
        form = CsvImportForm()
        return render(
            request, 
            "admin/csv_import.html", 
            {
                'form': form,
                'title': 'Import Questions from CSV',
                'opts': self.model._meta,
            }
        )
        
        


@admin.register(Configuration)
class ConfigurationAdmin(admin.ModelAdmin):
    list_display = ('constant', 'current_value', 'previous_value', 'description')
    list_filter = ('constant',)
    search_fields = ('constant__key', 'current_value', 'description')
    
    readonly_fields = ('previous_value',)

    fieldsets = (
        (None, {
            'fields': ('constant', 'current_value', 'previous_value', 'description')
        }),
    )

    def save_model(self, request, obj, form, change):
        """
        Automatically move current_value to previous_value if it changes
        """
        if change:
            old_obj = Configuration.objects.get(pk=obj.pk)
            if str(obj.current_value) != str(old_obj.current_value):
                obj.previous_value = old_obj.current_value
        super().save_model(request, obj, form, change)