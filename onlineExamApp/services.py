# services.py
import csv
import io
import re
from typing import List, Dict
from django.db import transaction
from .models import CorrectAnswer, EvaluationTransaction, Question, Choice

class QuestionCsvService:
    """
    Service to process CSV data and create Question & Choice records
    """
    
    @staticmethod
    def process_csv_file(csv_file) -> Dict:
        """
        Process CSV file and create questions with choices
        """
        try:
            # Read CSV content
            csv_content = csv_file.read().decode('utf-8')
            csv_reader = csv.DictReader(io.StringIO(csv_content))
            
            return QuestionCsvService.process_csv_data(csv_reader)
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Error reading CSV file: {str(e)}',
                'processed_count': 0,
                'created_questions': []
            }
    
    @staticmethod
    def process_csv_data(csv_rows: List[Dict]) -> Dict:
        """
        Process CSV rows and create database records
        """
        processed_count = 0
        errors = []
        created_questions = []
        
        with transaction.atomic():
            for row_num, row in enumerate(csv_rows, start=2):
                try:
                    # Process single row
                    result = QuestionCsvService._process_single_question(row)
                    if result['success']:
                        processed_count += 1
                        created_questions.append(result['question_id'])
                    else:
                        errors.append(f"Row {row_num}: {result['message']}")
                        
                except Exception as e:
                    errors.append(f"Row {row_num}: Unexpected error - {str(e)}")
        
        return {
            'success': len(errors) == 0,
            'processed_count': processed_count,
            'error_count': len(errors),
            'errors': errors,
            'created_questions': created_questions
        }
    
    @staticmethod
    def _process_single_question(row: Dict) -> Dict:
        """
        Process a single CSV row and create Question with Choices
        """
        try:
            # Extract question data (ignore TimeRequeredInSecond)
            question_description = row.get('QuestionDescription', '').strip()
            hint = row.get('Hint', '').strip()
            is_active = row.get('IsActive', 'true').strip().lower() == 'true'
            
            # Validate required fields
            if not question_description:
                return {'success': False, 'message': 'QuestionDescription is required'}
            
            # Create question
            question = Question.objects.create(
                description=question_description,
                hint=hint if hint else None,
                is_active=is_active
            )
            
            # In your _process_single_question method - replace the choice processing part:

            # Process choices
            choices_data = [
                row.get('Choice1Description', '').strip(),
                row.get('Choice2Description', '').strip(),
                row.get('Choice3Description', '').strip(),
                row.get('Choice4Description', '').strip(),
                row.get('Choice5Description', '').strip(),
            ]

            # Filter out empty choices and get or create them
            valid_choices = []
            created_choices_count = 0
            existing_choices_count = 0
            

            for choice_desc in choices_data:
                cleaned_desc = re.sub(r'\s+', ' ', choice_desc.strip())
                if cleaned_desc:
                    # Normalize whitespace/case
                    normalized_desc = cleaned_desc.strip()

                    # First try to fetch (case-insensitive check)
                    existing_choice = Choice.objects.filter(description__iexact=normalized_desc).first()
                    
                    if existing_choice:
                        valid_choices.append(existing_choice)
                        existing_choices_count += 1
                    else:
                        # Safe create with cleaned description
                        choice = Choice.objects.create(description=normalized_desc)
                        valid_choices.append(choice)
                        created_choices_count += 1
                        # Add choices to question
                        if valid_choices:
                            question.choices.set(valid_choices)
            
            return {
                'success': True, 
                'question_id': question.id,
                'question_data': {
                    'id': question.id,
                    'description': question.description,
                    'hint': question.hint,
                    'is_active': question.is_active,
                    'choices_count': len(valid_choices)
                }
            }
            
        except Exception as e:
            return {'success': False, 'message': f'Processing error: {str(e)}'}
    """
    Service to process CSV data and create Question & Choice records
    """
    
   
    @staticmethod
    def _process_single_question(row: Dict) -> Dict:
        """
        Process a single CSV row and create Question with Choices
        """
        try:
            # Extract question data
            question_description = row.get('QuestionDescription', '').strip()
            time_required = row.get('TimeRequeredInSecond', '0').strip()
            hint = row.get('Hint', '').strip()
            is_active = row.get('IsActive', 'true').strip().lower() == 'true'
            
            # Validate required fields
            if not question_description:
                return {'success': False, 'message': 'QuestionDescription is required'}
            
            # Create question
            question = Question.objects.create(
                description=question_description,
                hint=hint if hint else None,
                is_active=is_active
            )
            
            # Process choices
            choices_data = [
                row.get('Choice1Description', '').strip(),
                row.get('Choice2Description', '').strip(),
                row.get('Choice3Description', '').strip(),
                row.get('Choice4Description', '').strip(),
                row.get('Choice5Description', '').strip(),
            ]
            
            # Filter out empty choices and create them
            valid_choices = []
            created_choices_count=0
            existing_choices_count=0
            for choice_desc in choices_data:
                cleaned_desc = re.sub(r'\s+', ' ', choice_desc.strip())
                if cleaned_desc:
                    # Case-insensitive manual lookup
                    existing_choice = Choice.objects.filter(description__iexact=cleaned_desc).first()
                    
                    if existing_choice:
                        print(existing_choice)
                        valid_choices.append(existing_choice)
                        existing_choices_count += 1
                    else:
                        print("here is cleend choice in else  ",cleaned_desc)
                        choice = Choice.objects.create(description=cleaned_desc)
                        valid_choices.append(choice)
                        created_choices_count += 1
            
            # Add choices to question
            if valid_choices:
                question.choices.set(valid_choices)
            
            return {'success': True, 'question_id': question.id}
            
        except Exception as e:
            return {'success': False, 'message': f'Processing error: {str(e)}'}
        
        
        
        




class ExamResultService:
    
    @staticmethod
    def _get_student_info(transaction: EvaluationTransaction) -> Dict:
        """
        Extract student information from Party/Person structure
        """
        student_info = {
            'name': "Unknown Student",
            'studentId': "N/A",
            'grade': "N/A",
            'department': "N/A",
            'photo': "/images/user/student.jpg"
        }
        
        # Try to get info from Party/Person first
        if transaction.partner:
            if hasattr(transaction.partner, 'person'):
                person = transaction.partner.person
                # Build full name from available name fields
                names = [person.first_name, person.second_name, person.third_name]
                full_name = " ".join([name for name in names if name])
                if full_name:
                    student_info['name'] = full_name
            
            # Use party code as student ID if available
            if hasattr(transaction.partner, 'code') and transaction.partner.code:
                student_info['studentId'] = transaction.partner.code
            else:
                student_info['studentId'] = f"PTY{transaction.partner.id}"
        
        # Fallback to user information
        elif transaction.user:
            user = transaction.user
            full_name = user.get_full_name()
            if full_name:
                student_info['name'] = full_name
            else:
                student_info['name'] = user.username
            
            student_info['studentId'] = f"USR{user.id}"
            
            # Try to get profile picture
            if user.profile_picture:
                student_info['photo'] = user.profile_picture.url
        
        return student_info

    @staticmethod
    def get_exam_result_data(transaction_id: int) -> Dict:
        """
        Get complete exam result data for a specific evaluation transaction
        """
        try:
            # Get the attempt transaction with parent relationship
            transaction = EvaluationTransaction.objects.select_related(
                'parent',  # Get the parent exam
                'partner__person',
                'user'
            ).prefetch_related(
                'answer_sheets__answered_choice',
                'answer_sheets__evaluation_sheet'
            ).get(id=transaction_id)
            
            return ExamResultService._process_exam_data(transaction)
            
        except EvaluationTransaction.DoesNotExist:
            return {
                'success': False,
                'message': f'Exam transaction {transaction_id} not found'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Error processing exam result: {str(e)}'
            }

    @staticmethod
    def get_student_exam_results(student_id: int) -> Dict:
        """
        Get all exam results for a specific student (all attempts/transactions)
        """
        try:
            # Fetch all exam attempt transactions for the student
            attempts = EvaluationTransaction.objects.select_related(
                'parent',
                'partner__person',
                'user'
            ).prefetch_related(
                'answer_sheets__answered_choice',
                'answer_sheets__evaluation_sheet',
                'parent__sheets__question__choices',
                'parent__sheets__question__correct_answers__choice'
            ).filter(
                user_id=student_id
            ).order_by('-issued_date')

            if not attempts.exists():
                return {
                    'success': False,
                    'message': f'No exam results found for student {student_id}'
                }

            # Get student info once (from first attempt)
            student_info = ExamResultService._get_student_info(attempts.first())

            # Collect processed results for each exam attempt
            exams_data = []
            for attempt in attempts:
                processed = ExamResultService._process_exam_data(attempt)
                if processed['success']:
                    exams_data.append(processed['data'])

            return {
                'success': True,
                'data': {
                    'studentInfo': student_info,
                    'exams': exams_data
                }
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error fetching exam results: {str(e)}'
            }

    @staticmethod
    def _process_exam_data(attempt: EvaluationTransaction) -> Dict:
        """
        Process exam attempt and generate result data using parent's sheets
        """
        # Get sheets from parent exam
        if not attempt.parent:
            return {
                'success': False,
                'message': 'No parent exam found for this attempt'
            }
            
        exam_sheets = attempt.parent.sheets.all().select_related('question').prefetch_related(
            'question__choices',
            'question__correct_answers__choice'
        )
        
        answer_sheets = attempt.answer_sheets.all()
        
        # Create a mapping of evaluation_sheet_id to answer for quick lookup
        answer_map = {}
        for answer in answer_sheets:
            if answer.evaluation_sheet_id:
                answer_map[answer.evaluation_sheet_id] = answer
        
        # Calculate statistics
        total_questions = exam_sheets.count()
        answered_questions = len(answer_map)
        
        correct_answers = 0
        total_possible_points = 0
        
        # Process each question to get detailed results
        detailed_questions = []
        
        for sheet in exam_sheets:
            question = sheet.question
            possible_points = float(sheet.points or 0)
            total_possible_points += possible_points
            
            # Get student's answer for this question
            student_answer = answer_map.get(sheet.id)
            
            # Get all correct choices for this question (support multiple correct answers)
            correct_choices = [ca.choice for ca in question.correct_answers.all()]

            # Check if student's answer is correct
            is_correct = False
            points_obtained = 0

            if student_answer and student_answer.answered_choice:
                is_correct = student_answer.answered_choice in correct_choices
                points_obtained = float(student_answer.points_obtained or 0)
                
                if is_correct:
                    correct_answers += 1

            # Prepare choices with status
            choices_data = []
            for choice in question.choices.all():
                choices_data.append({
                    'id': choice.id,
                    'text': choice.description,
                    'isCorrect': choice in correct_choices,
                    'isSelected': (
                        student_answer and 
                        student_answer.answered_choice and 
                        student_answer.answered_choice.id == choice.id
                    )
                })

            
            detailed_questions.append({
                'id': question.id,
                'question': question.description,
                'choices': choices_data,
                'explanation': question.hint,
                'points_obtained': points_obtained,
                'possible_points': possible_points,
                'is_correct': is_correct,
                'is_answered': student_answer is not None,
                'evaluation_sheet_id': sheet.id
            })
        
        # Calculate metrics - USE PRECALCULATED SCORES FROM TRANSACTION
        wrong_answers = answered_questions - correct_answers
        skipped_questions = total_questions - answered_questions
        
        # Use the pre-calculated scores from the transaction
        total_points_obtained = float(attempt.net_total)  # Use net_total as the actual score
        total_possible_points = float(attempt.grand_total)  # Use grand_total as maximum possible
        
        score_percentage = (total_points_obtained / total_possible_points * 100) if total_possible_points > 0 else 0
        
        # Get student info
        student_info = ExamResultService._get_student_info(attempt)
        
        # Prepare summary - using pre-calculated scores
        summary = {
            'totalQuestions': total_questions,
            'correctAnswers': correct_answers,
            'wrongAnswers': wrong_answers,
            'skippedQuestions': skipped_questions,
            'score': total_points_obtained,  # From transaction.net_total
            'totalMarks': total_possible_points,  # From transaction.grand_total
            'timeTaken': "N/A",
            'percentage': round(score_percentage, 2)
        }
        
        return {
            'success': True,
            'data': {
                'studentInfo': student_info,
                'summary': summary,
                'questions': detailed_questions,
                'examInfo': {
                    'code': attempt.parent.code,  # Use parent exam code
                    'issuedDate': attempt.issued_date.isoformat(),
                    'status': attempt.get_status_display(),
                    'grandTotal': float(attempt.grand_total),
                    'netTotal': float(attempt.net_total)
                }
            }
        }