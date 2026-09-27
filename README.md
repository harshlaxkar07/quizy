# Quizy

An AI-generated quiz app. Pick a category, choose how many questions you want, and **Google Gemini** writes a fresh multiple-choice quiz on the spot — with an explanation for every answer.

Built with **Django**, a custom user model and session-tracked scoring.

---

## Highlights

| | |
|---|---|
| **Questions written on demand** | Gemini generates a fresh set for whichever category you pick |
| **Explanations included** | Every choice carries a reason, shown after you answer |
| **Pick your length** | Anywhere from one to ten questions per round |
| **Immediate feedback** | Each answer is marked as you go, not saved until the end |
| **Round summary** | A final score with every question you missed and why |
| **Full account flow** | Sign up, sign in, sign out and password reset by email |
| **Custom user model** | `user_account.User` replaces Django's default from the start |

---

## The flow

```
Home
  │  pick a category and a question count (1–10)
  ▼
Quiz
  │  one question at a time, options shuffled on every render
  ▼
Result
  │  correct or not, with the explanation for the right answer
  ▼
Final results
     score, percentage, and a review of everything you missed
```

Questions are generated once per category and stored, so a category that has been played before starts instantly. Score, question count and the running list of wrong answers are kept in the session and cleared when you return home.

---

## The models

```python
class Category(models.Model):
    name = models.CharField(max_length=100)


class Question(models.Model):
    text       = models.TextField()
    categories = models.ManyToManyField(Category)

    def get_shuffled_options(self):
        return self.options.all().order_by('?')


class Choice(models.Model):
    question    = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    choice_text = models.CharField(max_length=255)
    is_correct  = models.BooleanField(default=False)
    explanation = models.TextField(blank=True, null=True)
```

Questions are many-to-many with categories, so one question can serve several topics. Options are shuffled at render time rather than stored in order.

---

## Tech stack

**Framework** Django 6
**Generation** Google Gemini (`gemini-2.5-flash`) via `google-genai`
**Auth** A custom user model with Django's password-reset views
**Front end** Django templates with purpose-built stylesheets per screen

---

## Getting started

### Prerequisites

- Python 3.12 or newer
- A [Google Gemini API key](https://aistudio.google.com/apikey)

### 1. Install

```bash
git clone https://github.com/harshlaxkar07/quizy.git
cd quizy

# with uv (recommended)
uv sync

# or with pip
python -m venv .venv && source .venv/bin/activate
pip install django google-genai python-dotenv
```

### 2. Configure

Create a `.env` file in the project root:

```ini
GEMINI_API_KEY=your-gemini-key
```

### 3. Set up the database

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 4. Add some categories

Through the admin at `/admin/`, or from the shell:

```bash
python manage.py shell -c "
from quiz.models import Category
for name in ['Python', 'General Knowledge', 'History', 'Science', 'Sports', 'Cinema']:
    Category.objects.get_or_create(name=name)
"
```

### 5. Run

```bash
python manage.py runserver
```

| URL | What it is |
|---|---|
| `http://localhost:8000/quiz/` | The quiz |
| `http://localhost:8000/user_account/signup/` | Create an account |
| `http://localhost:8000/admin/` | Django admin |

---

## Routes

### Quiz

| Path | Name | What it does |
|---|---|---|
| `/quiz/` | `home` | Pick a category and a question count |
| `/quiz/set-config/` | `set_quiz_config` | Stores your choice and starts the round |
| `/quiz/quiz/<category_id>/` | `quiz_view` | Serves questions and marks answers |

### Accounts

| Path | Name |
|---|---|
| `/user_account/signup/` | `signup` |
| `/user_account/signin/` | `signin` |
| `/user_account/signout/` | `signout` |
| `/user_account/forgot-password/` | `forgot_password` |
| `/user_account/reset-password/done/` | `password_reset_done` |
| `/user_account/reset-password/confirm/<uidb64>/<token>/` | `password_reset_confirm` |
| `/user_account/reset-password/complete/` | `password_reset_complete` |

---

## How generation works

`quiz/services.py` asks Gemini for a raw JSON list and writes the result in one transaction:

```python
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
      ...
    ]
  }}
]
"""
```

`ensure_question_inventory` tops a category up when it is running low, so a well-used category always has questions ready.

---

## Project structure

```
quizy/
├── manage.py
├── quizy/
│   ├── settings.py                  Project settings and the custom user model
│   └── urls.py                      Root URL configuration
├── quiz/
│   ├── models.py                    Category, Question, Choice
│   ├── views.py                     Home, configuration and the quiz loop
│   ├── services.py                  Gemini generation and inventory top-up
│   ├── urls.py                      Quiz routes
│   └── migrations/
├── user_account/
│   ├── models.py                    The custom User model
│   ├── views.py                     Sign up, sign in, sign out, password reset
│   ├── forms.py                     Account forms
│   └── urls.py                      Account routes
├── templates/
│   ├── quiz/                        home, quiz, result, final_results
│   └── user_account/                sign-in, sign-up and password-reset screens
└── static/css/                      A stylesheet per screen
```
