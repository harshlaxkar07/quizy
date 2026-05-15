from django.contrib import admin
from .models import Category, Question, Choice

# Inline admin for Choices (edit choices directly within Question page)
class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4  # Shows 4 empty choice forms
    fields = ('choice_text', 'is_correct', 'explanation')  # Include explanation field
    classes = ('collapse',)  # Collapsible section

# Custom Question Admin
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'text', 'get_categories', 'get_choices_count')
    list_filter = ('categories',)
    search_fields = ('text',)
    filter_horizontal = ('categories',)  # Better UI for many-to-many
    inlines = [ChoiceInline]
    
    def get_categories(self, obj):
        return ", ".join([c.name for c in obj.categories.all()])
    get_categories.short_description = 'Categories'
    
    def get_choices_count(self, obj):
        return obj.options.count()
    get_choices_count.short_description = 'Choices'

# Custom Choice Admin
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'choice_text', 'question', 'is_correct', 'get_excerpt')
    list_filter = ('is_correct', 'question__categories')
    search_fields = ('choice_text', 'question__text')
    list_editable = ('is_correct',)  # Quickly mark correct/incorrect
    list_select_related = ('question',)
    
    def get_excerpt(self, obj):
        return obj.explanation[:100] + '...' if obj.explanation and len(obj.explanation) > 100 else obj.explanation
    get_excerpt.short_description = 'Explanation Preview'

# Custom Category Admin
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'get_questions_count')
    search_fields = ('name',)
    prepopulated_fields = {}  # Can add slug field if needed
    
    def get_questions_count(self, obj):
        return obj.question_set.count()
    get_questions_count.short_description = 'Questions'

# Register all models with their custom admin classes
admin.site.register(Category, CategoryAdmin)
admin.site.register(Question, QuestionAdmin)
admin.site.register(Choice, ChoiceAdmin)