from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse


class Course(models.Model):
    LEVEL_CHOICES = [
        ("Beginner", "Beginner"),
        ("Intermediate", "Intermediate"),
        ("Advanced", "Advanced"),
    ]

    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    category = models.CharField(max_length=80)
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES)
    duration = models.CharField(max_length=40)
    summary = models.TextField()
    description = models.TextField()
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("course_detail", kwargs={"slug": self.slug})


class Lesson(models.Model):
    course = models.ForeignKey(Course, related_name="lessons", on_delete=models.CASCADE)
    title = models.CharField(max_length=140)
    order = models.PositiveIntegerField(default=1)
    duration_minutes = models.PositiveIntegerField(default=10)
    content = models.TextField()
    video_url = models.URLField(blank=True, null=True)
    video_title = models.CharField(max_length=140, blank=True, null=True)

    class Meta:
        ordering = ["course", "order"]
        unique_together = ["course", "order"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    @property
    def youtube_id(self):
        if not self.video_url:
            return None
        import re
        # matches youtube.com/watch?v=ID, youtu.be/ID, youtube.com/embed/ID
        match = re.search(r'(?:v=|/|embed/|youtu\.be/)([0-9A-Za-z_-]{11})', self.video_url)
        if match:
            return match.group(1)
        return None


class CourseMaterial(models.Model):
    course = models.ForeignKey(Course, related_name="materials", on_delete=models.CASCADE)
    title = models.CharField(max_length=140)
    material_url = models.URLField()
    material_type = models.CharField(max_length=60, default="Resource")
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["course", "order"]
        unique_together = ["course", "order"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Announcement(models.Model):
    course = models.ForeignKey(Course, related_name="announcements", on_delete=models.CASCADE)
    title = models.CharField(max_length=140)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class LiveSession(models.Model):
    course = models.ForeignKey(Course, related_name="live_sessions", on_delete=models.CASCADE)
    title = models.CharField(max_length=140)
    starts_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    zoom_url = models.URLField()
    meeting_id = models.CharField(max_length=80, blank=True)
    passcode = models.CharField(max_length=40, blank=True)
    host_name = models.CharField(max_length=120, default="Learnify mentor")

    class Meta:
        ordering = ["starts_at"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Enrollment(models.Model):
    user = models.ForeignKey(
        User,
        related_name="enrollments",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    course = models.ForeignKey(Course, related_name="enrollments", on_delete=models.CASCADE)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-enrolled_at"]
        unique_together = ["email", "course"]

    def __str__(self):
        return f"{self.full_name} - {self.course.title}"


class QuizQuestion(models.Model):
    ANSWER_CHOICES = [
        ("A", "Option A"),
        ("B", "Option B"),
        ("C", "Option C"),
        ("D", "Option D"),
    ]

    course = models.ForeignKey(Course, related_name="quiz_questions", on_delete=models.CASCADE)
    question = models.CharField(max_length=255)
    option_a = models.CharField(max_length=160)
    option_b = models.CharField(max_length=160)
    option_c = models.CharField(max_length=160)
    option_d = models.CharField(max_length=160)
    correct_answer = models.CharField(max_length=1, choices=ANSWER_CHOICES)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["course", "order"]
        unique_together = ["course", "order"]

    def __str__(self):
        return f"{self.course.title} - Question {self.order}"


class QuizAttempt(models.Model):
    user = models.ForeignKey(
        User,
        related_name="quiz_attempts",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    course = models.ForeignKey(Course, related_name="quiz_attempts", on_delete=models.CASCADE)
    score = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.full_name} - {self.course.title} ({self.score}/{self.total_questions})"

    @property
    def percentage(self):
        if not self.total_questions:
            return 0
        return round((self.score / self.total_questions) * 100)
