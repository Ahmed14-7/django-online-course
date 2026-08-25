from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views import generic
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from .models import Course, Lesson, Enrollment, Question, Choice, Submission

class CourseListView(generic.ListView):
    template_name = 'onlinecourse/course_list.html'
    context_object_name = 'course_list'

    def get_queryset(self):
        return Course.objects.all()

class CourseDetailView(generic.DetailView):
    model = Course
    template_name = 'onlinecourse/course_detail.html'
    context_object_name = 'course'

def enroll(request, course_id):
    if request.method == 'POST':
        course = get_object_or_404(Course, pk=course_id)
        if request.user.is_authenticated:
            user = request.user
        else:
            user, _ = User.objects.get_or_create(username='student')
        Enrollment.objects.get_or_create(user=user, course=course)
        return redirect('onlinecourse:course_details', pk=course.id)
    return redirect('onlinecourse:index')

@csrf_exempt
def submit(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    
    if request.user.is_authenticated:
        user = request.user
    else:
        user, _ = User.objects.get_or_create(username='student', defaults={'first_name': 'Student'})

    enrollment, _ = Enrollment.objects.get_or_create(user=user, course=course)

    if request.method == 'POST':
        selected_choice_ids = []
        for key in request.POST:
            if key.startswith('choice'):
                for value in request.POST.getlist(key):
                    try:
                        selected_choice_ids.append(int(value))
                    except ValueError:
                        pass

        submission = Submission.objects.create(enrollment=enrollment)
        for choice_id in selected_choice_ids:
            choice = get_object_or_404(Choice, pk=choice_id)
            submission.choices.add(choice)
        submission.save()

        return redirect('onlinecourse:show_exam_result', course_id=course.id, submission_id=submission.id)

    return redirect('onlinecourse:course_details', pk=course.id)

def show_exam_result(request, course_id, submission_id):
    context = {}
    course = get_object_or_404(Course, pk=course_id)
    submission = get_object_or_404(Submission, pk=submission_id)
    selected_choices = submission.choices.all()

    total_score = 0
    total_grade = 0
    selected_ids = [choice.id for choice in selected_choices]

    for question in course.question_set.all():
        total_grade += question.grade
        if question.is_get_score(selected_ids):
            total_score += question.grade

    grade_percentage = int((total_score / total_grade) * 100) if total_grade > 0 else 0

    context['course'] = course
    context['submission'] = submission
    context['selected_ids'] = selected_ids
    context['grade'] = grade_percentage
    context['total_score'] = total_score
    context['total_grade'] = total_grade

    return render(request, 'onlinecourse/exam_result_bootstrap.html', context)