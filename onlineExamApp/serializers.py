from rest_framework import serializers
from .models import (
    EvaluationTransaction,
    EvaluationSheet,
    AnswerSheet,
    Question,
    Choice,
    CorrectAnswer
)


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id","description"]


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = [
            "id", "description", 
            "hint", "is_active", "choices"
        ]


class EvaluationSheetSerializer(serializers.ModelSerializer):
    question = QuestionSerializer(read_only=True)

    class Meta:
        model = EvaluationSheet
        fields = ["id", "code", "question", "points", "time_required_seconds", "is_bonus"]


class AnswerSheetSerializer(serializers.ModelSerializer):
    answered_choice = ChoiceSerializer(read_only=True)

    class Meta:
        model = AnswerSheet
        fields = ["id", "evaluation_transaction", "evaluation_sheet", "answered_choice", "points_obtained", "note"]


class CorrectAnswerSerializer(serializers.ModelSerializer):
    choice = ChoiceSerializer(read_only=True)
    question = QuestionSerializer(read_only=True)

    class Meta:
        model = CorrectAnswer
        fields = ["id", "question", "choice"]

class EvaluationTransactionSerializer(serializers.ModelSerializer):
    sheets = EvaluationSheetSerializer(many=True, read_only=True)
    answer_sheets = AnswerSheetSerializer(many=True, read_only=True)
    exam_sheets= serializers.SerializerMethodField()
    class Meta:
        model = EvaluationTransaction
        fields = "__all__"
    def get_exam_sheets(self, obj):
        """Expose the parent's sheets directly"""
        if obj.parent:
            sheets = obj.parent.sheets.all()
            return EvaluationSheetSerializer(sheets, many=True).data
        return []

    
# class EvaluationTransactionSerializer(serializers.ModelSerializer):
#     sheets = EvaluationSheetSerializer(many=True, read_only=True)
#     answer_sheets = AnswerSheetSerializer(many=True, read_only=True)
#     related_transactions = serializers.PrimaryKeyRelatedField(many=True, read_only=True)

#     class Meta:
#         model = EvaluationTransaction
#         fields = [
#             "id", "document_type", "partner", "code",
#             "status", "issued_date", "net_total",
#             "grand_total", "user", "related_transactions",
#             "note", "sheets", "answer_sheets"
#         ]
class UserAnswerSerializer(serializers.Serializer):
    evaluation_sheet_id = serializers.IntegerField()
    choice_id = serializers.IntegerField()

class SubmitExamSerializer(serializers.Serializer):
    exam_transaction_id = serializers.IntegerField()
    answers = UserAnswerSerializer(many=True)
    note = serializers.CharField(required=False, allow_blank=True)