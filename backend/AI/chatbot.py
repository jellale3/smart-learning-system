import os
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

# ── Load dataset once at module level ────────────────────────────────────────
_BASE = os.path.dirname(__file__)
_CSV_PATH = os.path.join(_BASE, 'dataset.csv')

_df = pd.read_csv(_CSV_PATH)
_vectorizer = TfidfVectorizer()
_question_matrix = _vectorizer.fit_transform(_df['question'])


def _find_best_answer(user_question: str, threshold: float = 0.25) -> str:
    """Return the best matching answer or a fallback message."""
    user_vec = _vectorizer.transform([user_question])
    scores = cosine_similarity(user_vec, _question_matrix).flatten()
    best_idx = scores.argmax()
    if scores[best_idx] >= threshold:
        return str(_df.iloc[best_idx]['answer'])
    return "I'm sorry, I don't have an answer to that. Try rephrasing your question!"


@csrf_exempt
def chatbot_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        body = json.loads(request.body)
        question = body.get('message', '').strip()
        if not question:
            return JsonResponse({'reply': 'Please type a question!'})
        answer = _find_best_answer(question)
        return JsonResponse({'reply': answer})
    except Exception as e:
        return JsonResponse({'reply': 'Something went wrong. Please try again.'})
