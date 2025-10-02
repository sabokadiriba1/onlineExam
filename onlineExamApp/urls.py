from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import (
    EvaluationTransactionViewSet,
    EvaluationSheetViewSet,
    AnswerSheetViewSet,
    QuestionCSVImportView,
    QuestionViewSet,
    ChoiceViewSet,
    CorrectAnswerViewSet,
   
)
from onlineExamApp import views

router = DefaultRouter()
router.register(r"transactions", EvaluationTransactionViewSet, basename="transaction")
router.register(r"sheets", EvaluationSheetViewSet, basename="sheet")
router.register(r"answers", AnswerSheetViewSet, basename="answer")
router.register(r"questions", QuestionViewSet, basename="question")
router.register(r"choices", ChoiceViewSet, basename="choice")
router.register(r"correct-answers", CorrectAnswerViewSet, basename="correct-answer")


urlpatterns = [
    path("", include(router.urls)),
     # Add the import view as a separate path, not in the router
    path('import-questions/', views.QuestionCSVImportView.as_view(), name='import-questions'),
    path('exam-results/<int:transaction_id>/', views.exam_result_detail, name='exam-result-detail'),
    path('students/<int:student_id>/exam-results/', views.student_exam_results, name='student-exam-results'),
]
