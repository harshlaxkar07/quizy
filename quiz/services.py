import os
from dotenv import load_dotenv
from google import genai
import json
import re
from django.db import transaction
from .models import Question, Choice, Category

# Load the variables from .env
load_dotenv()

# Fetch the key safely
API_KEY = os.getenv("GEMINI_API_KEY")

# Initialize the client
client = genai.Client(api_key=API_KEY)

def generate_questions_for_category(category_name, count=5):
    print(f"--- Generating questions for: {category_name} ---")
    
    model_name = "models/gemini-2.5-flash"
    
    prompt = f"""
    Generate {count} unique multiple-choice questions for the category: {category_name}.
    Return ONLY a raw JSON list. No markdown, no backticks, no extra text.
    
    Format:
    [
    {{
        "text": "Question text here?",
        "choices": [
            {{"text": "Correct Option", "is_correct": true}},
            {{"text": "Wrong 1", "is_correct": false}},
            {{"text": "Wrong 2", "is_correct": false}},
            {{"text": "Wrong 3", "is_correct": false}}
        ]
    }}
    ]
    
    Make sure each question has exactly ONE correct answer.
    """
    
    response = client.models.generate_content(
        model=model_name,
        contents=prompt
    )
    
    raw_text = response.text.strip()
    raw_text = re.sub(r'```json\s*', '', raw_text)
    raw_text = re.sub(r'```\s*', '', raw_text)
    raw_text = raw_text.strip()
    
    print(f"Response received, length: {len(raw_text)} characters")
    
    try:
        questions_data = json.loads(raw_text)
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        print(f"Raw response preview: {raw_text[:500]}")
        return False
    
    category_obj, _ = Category.objects.get_or_create(name=category_name)
    
    saved_count = 0
    with transaction.atomic():
        for q_data in questions_data:
            correct_count = sum(1 for c in q_data.get('choices', []) if c.get('is_correct', False))
            if correct_count != 1:
                print(f"Skipping question - has {correct_count} correct answers")
                continue
            
            # Create question
            question = Question.objects.create(text=q_data['text'])
            question.categories.add(category_obj)
            
            # Find correct answer first
            correct_text = None
            for c_data in q_data['choices']:
                if c_data['is_correct']:
                    correct_text = c_data['text']
                    break
            
            # Create choices with explanations
            for c_data in q_data['choices']:
                explanation = generate_explanation_for_choice(
                    question.text, 
                    c_data['text'], 
                    correct_text, 
                    c_data['is_correct']
                )
                
                Choice.objects.create(
                    question=question,
                    choice_text=c_data['text'],
                    is_correct=c_data['is_correct'],
                    explanation=explanation  # Store explanation
                )
            saved_count += 1
    
    print(f"Successfully saved {saved_count} questions for {category_name}")
    return saved_count > 0

def generate_explanation_for_choice(question_text, choice_text, correct_text, is_correct):
    """Generate explanation for a specific choice"""
    model_name = "models/gemini-2.5-flash"
    
    if is_correct:
        prompt = f"""
        Create a helpful explanation for why this is the correct answer.
        
        Question: "{question_text}"
        Correct Answer: "{choice_text}"
        
        Provide a brief, educational explanation (2-3 sentences) explaining:
        - Why this answer is correct
        - Key concept the user should remember
        
        Keep it encouraging and under 100 words.
        """
    else:
        prompt = f"""
        Create a helpful explanation for why this answer is incorrect.
        
        Question: "{question_text}"
        User's Incorrect Answer: "{choice_text}"
        Correct Answer: "{correct_text}"
        
        Provide a brief, educational explanation (2-3 sentences) explaining:
        - Why the user's answer is wrong
        - What the correct answer is and why
        
        Keep it encouraging and under 100 words.
        """
    
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt
        )
        explanation = response.text.strip()
        return explanation
    except Exception as e:
        print(f"Error generating explanation: {e}")
        if is_correct:
            return f"Correct! {choice_text} is the right answer because it accurately addresses the question."
        else:
            return f"Actually, the correct answer is '{correct_text}'. Keep studying and you'll get it next time!"

def ensure_question_inventory(category_obj, min_questions=5):
    """Ensure we have at least min_questions for a category"""
    count = Question.objects.filter(categories=category_obj).count()
    if count < min_questions:
        print(f"Inventory low ({count}/{min_questions}) for {category_obj.name}. Generating more...")
        needed = (min_questions - count) + 5
        return generate_questions_for_category(category_obj.name, count=min(needed, 10))
    return False