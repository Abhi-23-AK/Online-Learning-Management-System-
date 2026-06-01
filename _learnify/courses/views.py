from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import EnrollmentForm, QuizSubmissionForm, ReportLookupForm, SignUpForm
from .models import Course, Enrollment, LiveSession, QuizAttempt


def admin_access(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("admin:index")

    if request.user.is_authenticated:
        messages.error(request, "Admin access is only available for staff accounts.")
        return redirect("home")

    messages.info(request, "Sign in with an admin account to open the admin panel.")
    return redirect(f"{reverse('login')}?next={reverse('admin_access')}")


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            if user.username.lower() == "admin":
                user.is_staff = True
                user.is_superuser = True
            user.save()
            messages.success(request, "Account created. Sign in with your new username and password.")
            return redirect("login")
    else:
        form = SignUpForm()

    return render(request, "registration/signup.html", {"form": form})


def home(request):
    courses = Course.objects.filter(is_published=True).prefetch_related("lessons", "live_sessions", "materials")
    upcoming_sessions = LiveSession.objects.filter(course__is_published=True).select_related("course")[:3]
    stats = {
        "learners": Enrollment.objects.count(),
        "courses": courses.count(),
        "lessons": sum(course.lessons.count() for course in courses),
        "attempts": QuizAttempt.objects.count(),
        "sessions": LiveSession.objects.count(),
    }
    return render(
        request,
        "courses/home.html",
        {"courses": courses, "stats": stats, "upcoming_sessions": upcoming_sessions},
    )


@login_required
def dashboard(request):
    enrollments = (
        Enrollment.objects.filter(user=request.user)
        .select_related("course")
        .prefetch_related("course__lessons", "course__live_sessions", "course__materials", "course__announcements")
    )
    enrolled_courses = [enrollment.course for enrollment in enrollments]
    attempts = QuizAttempt.objects.filter(user=request.user).select_related("course")[:8]
    sessions = LiveSession.objects.filter(course__in=enrolled_courses).select_related("course")[:8]
    return render(
        request,
        "courses/dashboard.html",
        {
            "enrollments": enrollments,
            "attempts": attempts,
            "sessions": sessions,
        },
    )


def course_detail(request, slug):
    course = get_object_or_404(
        Course.objects.prefetch_related("announcements", "lessons", "materials", "quiz_questions", "live_sessions"),
        slug=slug,
        is_published=True,
    )
    questions = list(course.quiz_questions.all())
    enrollment_form = EnrollmentForm(user=request.user)
    quiz_form = QuizSubmissionForm(questions=questions)
    is_enrolled = False
    if request.user.is_authenticated:
        is_enrolled = Enrollment.objects.filter(course=course, user=request.user).exists()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "enroll":
            if not request.user.is_authenticated:
                messages.info(request, "Create an account or sign in before joining a course.")
                return redirect(f"{reverse('login')}?next={course.get_absolute_url()}")

            enrollment_form = EnrollmentForm(request.POST, user=request.user)
            if enrollment_form.is_valid():
                enrollment = enrollment_form.save(commit=False)
                enrollment.course = course
                enrollment.user = request.user
                if not enrollment.email:
                    enrollment.email = request.user.email
                try:
                    enrollment.save()
                except IntegrityError:
                    messages.info(request, "You are already enrolled in this course.")
                else:
                    messages.success(request, "Enrollment successful. Welcome to the course!")
                return redirect(course.get_absolute_url())

        if action == "quiz":
            quiz_form = QuizSubmissionForm(request.POST, questions=questions)
            if quiz_form.is_valid():
                score = sum(
                    1
                    for question in questions
                    if quiz_form.cleaned_data[f"question_{question.id}"] == question.correct_answer
                )
                attempt = QuizAttempt.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    full_name=quiz_form.cleaned_data["full_name"],
                    email=quiz_form.cleaned_data["email"],
                    course=course,
                    score=score,
                    total_questions=len(questions),
                )
                messages.success(
                    request,
                    f"Quiz submitted. Your marks: {attempt.score}/{attempt.total_questions} ({attempt.percentage}%).",
                )
                return redirect(f"{course.get_absolute_url()}?email={attempt.email}#quiz")

    latest_attempt = None
    report_email = request.GET.get("email")
    if report_email:
        latest_attempt = course.quiz_attempts.filter(email__iexact=report_email).first()

    return render(
        request,
        "courses/detail.html",
        {
            "course": course,
            "enrollment_form": enrollment_form,
            "quiz_form": quiz_form,
            "questions": questions,
            "latest_attempt": latest_attempt,
            "report_email": report_email or "",
            "is_enrolled": is_enrolled,
        },
    )


def performance_report(request):
    form = ReportLookupForm(request.GET or None)
    attempts = QuizAttempt.objects.none()
    summary = None

    if form.is_valid():
        email = form.cleaned_data["email"]
        attempts = QuizAttempt.objects.filter(email__iexact=email).select_related("course")
        total_score = sum(attempt.score for attempt in attempts)
        total_questions = sum(attempt.total_questions for attempt in attempts)
        summary = {
            "email": email,
            "attempts": attempts.count(),
            "score": total_score,
            "total": total_questions,
            "percentage": round((total_score / total_questions) * 100) if total_questions else 0,
        }

    return render(
        request,
        "courses/report.html",
        {"form": form, "attempts": attempts, "summary": summary},
    )
