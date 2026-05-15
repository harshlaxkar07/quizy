from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name

class Question(models.Model):
    text = models.TextField()
    categories = models.ManyToManyField(Category)

    def __str__(self):
        return self.text

    def get_shuffled_options(self):
        return self.options.all().order_by('?')

class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    choice_text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)
    explanation = models.TextField(blank=True, null=True)  # Make sure this line exists
    
    def __str__(self):
        return self.choice_text