from django import forms
from .models import Category, Course, CourseSection, Lesson, LessonResource

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name','description','is_active']
        widgets = {'name': forms.TextInput(attrs={'class':'form-control'}),'description':forms.Textarea(attrs={'class':'form-control','rows':4})}

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title','description','thumbnail','category','level','duration','price']
        widgets = {'title':forms.TextInput(attrs={'class':'form-control'}),'description':forms.Textarea(attrs={'class':'form-control','rows':7}),'category':forms.Select(attrs={'class':'form-select'}),'level':forms.Select(attrs={'class':'form-select'}),'duration':forms.NumberInput(attrs={'class':'form-control','min':'0'}),'price':forms.NumberInput(attrs={'class':'form-control','min':'0','step':'0.01'})}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['category'].queryset=Category.objects.filter(is_active=True)

class SectionForm(forms.ModelForm):
    class Meta:
        model=CourseSection; fields=['title','description','order']
        widgets={'title':forms.TextInput(attrs={'class':'form-control'}),'description':forms.Textarea(attrs={'class':'form-control','rows':3}),'order':forms.NumberInput(attrs={'class':'form-control'})}

class LessonForm(forms.ModelForm):
    class Meta:
        model=Lesson; fields=['title','description','video','video_url','transcript','duration_minutes','order','is_preview']
        widgets={'title':forms.TextInput(attrs={'class':'form-control'}),'description':forms.Textarea(attrs={'class':'form-control','rows':3}),'video_url':forms.URLInput(attrs={'class':'form-control'}),'transcript':forms.Textarea(attrs={'class':'form-control','rows':5}),'duration_minutes':forms.NumberInput(attrs={'class':'form-control'}),'order':forms.NumberInput(attrs={'class':'form-control'})}

class LessonResourceForm(forms.ModelForm):
    class Meta:
        model=LessonResource; fields=['title','file']
        widgets={'title':forms.TextInput(attrs={'class':'form-control'}),'file':forms.ClearableFileInput(attrs={'class':'form-control'})}
