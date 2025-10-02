

# Create your views here.
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from django.db import transaction
from rest_framework import viewsets
from .services import ExamResultService, QuestionCsvService
from .models import (
    EvaluationTransaction,
    EvaluationSheet,
    AnswerSheet,
    Question,
    Choice,
    CorrectAnswer,
    User
   
)
from .serializers import (
    EvaluationTransactionSerializer,
    EvaluationSheetSerializer,
    AnswerSheetSerializer,
    QuestionSerializer,
    ChoiceSerializer,
    CorrectAnswerSerializer,

)


class EvaluationTransactionViewSet(viewsets.ModelViewSet):
    """_summary_
    =>this is all addistional endpoint
    POST   /api/transactions/{examId}/start_attempt/
    GET    /api/transactions/{examId}/attempts/
    GET    /api/transactions/{examId}/attempts/{attemptId}/questions/
    POST   /api/transactions/{examId}/attempts/{attemptId}/answers/
    POST   /api/transactions/{examId}/attempts/{attemptId}/submit/

    """
    queryset = EvaluationTransaction.objects.all()
    serializer_class = EvaluationTransactionSerializer
    
    @action(detail=True, methods=["post"], url_path="start_attempt")
    def start_attempt(self, request, pk=None):
        """Initialize a new attempt (transaction) for the exam"""
        exam_tx = get_object_or_404(EvaluationTransaction, pk=pk)
        user_id=request.data.get('user_id')
        user=get_object_or_404(User,pk=1)
        
        attempt = EvaluationTransaction.objects.create(
            code=f"ANS-{exam_tx.code}-{request.user.id}",  # use user id for uniqueness
            status=1,  # active
            partner=user.partner,
            parent=exam_tx,
            user=user
        )

        return Response({
            "examId": exam_tx.id,
            "attemptId": attempt.id,
            "status": attempt.status,
            "code": attempt.code,
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="attempts")
    def list_attempts(self, request, pk=None):
        """List all attempts for a transaction"""
        exam_tx = get_object_or_404(EvaluationTransaction, pk=pk)
        attempts = EvaluationTransaction.objects.filter(code__startswith=f"ANS-{exam_tx.code}")
        
        serializer = EvaluationTransactionSerializer(attempts, many=True)
        return Response(serializer.data)


    @action(detail=True, methods=["get"], url_path="attempts/(?P<attempt_id>[^/.]+)/questions")
    def get_questions(self, request, pk=None, attempt_id=None):
        """Fetch all exam questions once"""
        exam_tx = get_object_or_404(EvaluationTransaction, pk=pk)
        attempt = get_object_or_404(EvaluationTransaction, pk=attempt_id)

        sheets = exam_tx.sheets.all()
        serializer = EvaluationSheetSerializer(sheets, many=True)
        return Response({
            "examId": exam_tx.id,
            "attemptId": attempt.id,
            "questions": serializer.data
        })

    @action(detail=True, methods=["post"], url_path="attempts/(?P<attempt_id>[^/.]+)/answers")
    def submit_answer(self, request, pk=None, attempt_id=None):
        """Submit one answer at a time"""
        attempt = get_object_or_404(EvaluationTransaction, pk=attempt_id)
        question_id = request.data.get("questionId")
        choice_id = request.data.get("selectedOption")

        sheet = get_object_or_404(EvaluationSheet, pk=question_id)
        choice = get_object_or_404(Choice, pk=choice_id)
        answer, created = AnswerSheet.objects.update_or_create(
            evaluation_transaction=attempt,
            evaluation_sheet=sheet,
            defaults={"answered_choice": choice}
        )
        

        return Response(AnswerSheetSerializer(answer).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="attempts/(?P<attempt_id>[^/.]+)/submit")
    def submit_attempt(self, request, pk=None, attempt_id=None,):
        """Finalize exam attempt and calculate result"""
        attempt = get_object_or_404(EvaluationTransaction, pk=attempt_id)

        total = 0
        score = 0

        for ans in attempt.answer_sheets.all():
            # max points for this sheet
            total += float(ans.evaluation_sheet.points)

            # check if the chosen answer is correct
            is_correct = CorrectAnswer.objects.filter(
                question=ans.evaluation_sheet.question,
                choice=ans.answered_choice
            ).exists()

            if is_correct:
                ans.points_obtained = float(ans.evaluation_sheet.points)
                score += ans.points_obtained
            else:
                ans.points_obtained = 0

            ans.save()

        attempt.net_total = score
        attempt.grand_total = total
        attempt.status = 2  # finished
        attempt.save()

        return Response({
            "attemptId": attempt.id,
            "score": score,
            "total": total,
            "percentage": round(score / total * 100, 2) if total > 0 else 0
        })



class EvaluationSheetViewSet(viewsets.ModelViewSet):
    queryset = EvaluationSheet.objects.all()
    serializer_class = EvaluationSheetSerializer


class AnswerSheetViewSet(viewsets.ModelViewSet):
    queryset = AnswerSheet.objects.all()
    serializer_class = AnswerSheetSerializer


class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer


class ChoiceViewSet(viewsets.ModelViewSet):
    queryset = Choice.objects.all()
    serializer_class = ChoiceSerializer

class CorrectAnswerViewSet(viewsets.ModelViewSet):
    queryset = CorrectAnswer.objects.all()
    serializer_class = CorrectAnswerSerializer



class QuestionCSVImportView(APIView):
    """
    API endpoint for importing questions from CSV
    """
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request, *args, **kwargs):
        """
        Import questions from CSV file
        """
        csv_file = request.FILES.get('csv_file')
        
        if not csv_file:
            return Response({
                'success': False,
                'message': 'No CSV file provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not csv_file.name.endswith('.csv'):
            return Response({
                'success': False,
                'message': 'File must be a CSV'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Process CSV file
        result = QuestionCsvService.process_csv_file(csv_file)
        
        if result['success']:
            return Response({
                'success': True,
                'message': f'Successfully processed {result["processed_count"]} questions',
                'data': {
                    'processed_count': result["processed_count"],
                    'created_questions_ids': result["created_questions"]
                }
            }, status=status.HTTP_201_CREATED)
        
        elif result['processed_count'] > 0:
            return Response({
                'success': True,
                'message': f'Processed {result["processed_count"]} questions with {result["error_count"]} errors',
                'data': {
                    'processed_count': result["processed_count"],
                    'error_count': result["error_count"],
                    'created_questions_ids': result["created_questions"],
                    'errors': result["errors"]
                }
            }, status=status.HTTP_207_MULTI_STATUS)
        
        else:
            return Response({
                'success': False,
                'message': 'Failed to process any questions',
                'errors': result['errors']
            }, status=status.HTTP_400_BAD_REQUEST)

class QuestionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing questions
    """
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer
    
    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def bulk_import(self, request):
        """
        Custom action for bulk import via CSV
        """
        csv_file = request.FILES.get('csv_file')
        
        if not csv_file:
            return Response({
                'success': False,
                'message': 'No CSV file provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        result = QuestionCsvService.process_csv_file(csv_file)
        
        response_data = {
            'success': result['success'],
            'processed_count': result['processed_count'],
            'error_count': result['error_count'],
            'errors': result['errors'],
            'created_questions_ids': result['created_questions']
        }
        
        if result['success']:
            return Response(response_data, status=status.HTTP_201_CREATED)
        elif result['processed_count'] > 0:
            return Response(response_data, status=status.HTTP_207_MULTI_STATUS)
        else:
            return Response(response_data, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def export_template(self, request):
        """
        Export a CSV template for question import
        """
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="question_import_template.csv"'
        
        writer = csv.writer(response)
        # Updated header without TimeRequeredInSecond
        writer.writerow([
            'QuestionDescription',
            'Hint',
            'IsActive',
            'Choice1Description',
            'Choice2Description',
            'Choice3Description',
            'Choice4Description',
            'Choice5Description'
        ])
        
        # Add example row
        writer.writerow([
            'What is the capital of France?',
            'Think of European capital',
            'true',
            'London',
            'Berlin',
            'Paris',
            'Madrid',
            'Rome'
        ])
        
        return response

class ChoiceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing choices
    """
    queryset = Choice.objects.all()
    serializer_class = ChoiceSerializer
    
@api_view(['GET'])
def exam_result_detail(request, transaction_id):
    """
    Get detailed exam results for a specific evaluation transaction
    """
    result_data = ExamResultService.get_exam_result_data(transaction_id)
    
    if not result_data['success']:
        return Response(result_data, status=status.HTTP_404_NOT_FOUND)
    
    return Response(result_data)

@api_view(['GET'])
def student_exam_results(request, student_id):
    """
    Get all exam results for a specific student
    """
    result_data = ExamResultService.get_student_exam_results(student_id)
    
    if not result_data['success']:
        return Response(result_data, status=status.HTTP_400_BAD_REQUEST)
    
    return Response(result_data)
