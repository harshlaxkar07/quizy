from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Category, Question, Choice
from .services import ensure_question_inventory, generate_questions_for_category

def home(request):
    try:
        from google import genai
        print("[CHECK] AI Module and Key initialized.")
    except Exception as e:
        print(f"[ALERT] AI Configuration issue: {e}")
    
    keys_to_reset = ['score', 'num_questions', 'incorrect_answers', 'answered_questions', 'current_questions_list']
    for key in keys_to_reset:
        if key in request.session:
            del request.session[key]
            
    categories = Category.objects.all()
    return render(request, 'quiz/home.html', {'categories': categories})

@login_required
def set_quiz_config(request):
    if request.method == 'POST':
        max_questions = request.POST.get('max_questions', 5)
        category_id = request.POST.get('category_id')
        
        try:
            max_questions = int(max_questions)
            if max_questions < 1:
                max_questions = 1
            elif max_questions > 10:
                max_questions = 10
        except ValueError:
            max_questions = 5
        
        request.session['max_questions'] = max_questions
        return redirect('quiz_view', category_id=category_id)
    
    return redirect('home')

@login_required
def quiz_view(request, category_id):
    # Initialize session variables
    if 'score' not in request.session:
        request.session['score'] = 0
    if 'num_questions' not in request.session:
        request.session['num_questions'] = 0
    if 'incorrect_answers' not in request.session:
        request.session['incorrect_answers'] = []
    if 'answered_question_ids' not in request.session:
        request.session['answered_question_ids'] = []
    
    max_questions = request.session.get('max_questions', 5)
    category = get_object_or_404(Category, id=category_id)
    
    # Get or create question list for this quiz session
    if 'current_questions_list' not in request.session:
        questions = list(Question.objects.filter(categories=category))
        if not questions:
            print(f"No questions for {category.name}, generating...")
            success = generate_questions_for_category(category.name, count=max_questions)
            if not success:
                messages.error(request, "AI is currently unavailable. Please try again later.")
                return redirect('home')
            questions = list(Question.objects.filter(categories=category))
        # Store question IDs in session
        request.session['current_questions_list'] = [q.id for q in questions]
    else:
        question_ids = request.session['current_questions_list']
        questions = list(Question.objects.filter(id__in=question_ids))
    
    # POST handling (answer submission)
    if request.method == 'POST':
        selected_choice_id = request.POST.get('answer')
        current_question_id = int(request.POST.get('question_id'))
        
        selected_choice = get_object_or_404(Choice, id=selected_choice_id) if selected_choice_id else None
        current_question = get_object_or_404(Question, id=current_question_id)
        
        # Get correct answer for this question
        correct_choice = current_question.options.filter(is_correct=True).first()
        
        if not selected_choice_id:
            return render(request, 'quiz/quiz.html', {
                'category': category,
                'question': current_question,
                'options': current_question.get_shuffled_options(),
                'score': request.session['score'],
                'question_number': request.session['num_questions'] + 1,
                'total_questions': max_questions,
                'error': 'Please select an answer'
            })
        
        # Mark this question as answered
        if current_question_id not in request.session['answered_question_ids']:
            request.session['answered_question_ids'].append(current_question_id)
            request.session.modified = True
        
        request.session['num_questions'] += 1
        
        # Prepare common data for result page
        result_data = {
            'category': category,
            'current_score': request.session['score'],
            'question_number': request.session['num_questions'],
            'total_questions': max_questions,
            'questions_remaining': max_questions - request.session['num_questions']
        }
        
        if selected_choice.is_correct:
            request.session['score'] += 1
            result_data.update({
                'message': "Correct! 🎉",
                'message_type': "feedback-success",
                'explanation': selected_choice.explanation,
                'user_answer': selected_choice.choice_text,
                'correct_answer': correct_choice.choice_text,
                'was_correct': True
            })
        else:
            result_data.update({
                'message': "Incorrect! 📚",
                'message_type': "feedback-error",
                'explanation': selected_choice.explanation,
                'user_answer': selected_choice.choice_text,
                'correct_answer': correct_choice.choice_text,
                'was_correct': False
            })
            
            # Store incorrect answer for review
            incorrect_answers = request.session.get('incorrect_answers', [])
            incorrect_answers.append({
                'question': current_question.text,
                'user_answer': selected_choice.choice_text,
                'correct_answer': correct_choice.choice_text,
                'explanation': selected_choice.explanation or "No explanation available."
            })
            request.session['incorrect_answers'] = incorrect_answers
        
        # Check if quiz is complete
        if request.session['num_questions'] >= max_questions:
            final_score = request.session['score']
            incorrect_answers = request.session.get('incorrect_answers', [])
            
            # Clear session data
            keys_to_clear = ['score', 'num_questions', 'incorrect_answers', 'answered_question_ids', 'current_questions_list', 'max_questions']
            for key in keys_to_clear:
                if key in request.session:
                    del request.session[key]
            
            return render(request, 'quiz/final_results.html', {
                'score': final_score,
                'max_questions': max_questions,
                'incorrect_answers': incorrect_answers,
                'percentage': int((final_score / max_questions) * 100) if max_questions > 0 else 0
            })
        
        # Get next unanswered question
        remaining_question_ids = [q.id for q in questions if q.id not in request.session['answered_question_ids']]
        
        if remaining_question_ids:
            next_question = get_object_or_404(Question, id=remaining_question_ids[0])
            result_data['next_question'] = next_question
        else:
            # If no questions left, use the first one (should not happen)
            result_data['next_question'] = questions[0] if questions else None
        
        return render(request, 'quiz/result.html', result_data)
    
    # GET request - show first unanswered question
    answered_ids = request.session.get('answered_question_ids', [])
    unanswered_questions = [q for q in questions if q.id not in answered_ids]
    
    if not unanswered_questions and questions:
        # Reset if all questions answered (should not happen in GET)
        request.session['answered_question_ids'] = []
        request.session['num_questions'] = 0
        request.session['score'] = 0
        unanswered_questions = questions
    
    if not unanswered_questions:
        messages.error(request, "No questions available for this category")
        return redirect('home')
    
    question = unanswered_questions[0]
    
    return render(request, 'quiz/quiz.html', {
        'category': category,
        'question': question,
        'options': question.get_shuffled_options(),
        'score': request.session['score'],
        'question_number': request.session['num_questions'] + 1,
        'total_questions': max_questions
    })