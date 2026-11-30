from django.db import models
import datetime
from django.utils import timezone
# Create your models here.


from django.contrib.auth.models import User

class RoomClass(models.TextChoices):
    DESKS = "Hot Desks", "Hot Desks"
    OFFICES = "Private Offices", "Private Offices"
    TEAM = "Team Suites", "Team Suites"
    MEETING = "Meeting and Conference Rooms", "Meeting and Conference Rooms"
    LOUNGE = "Lounge and Cafe Areas", "Lounge and Cafe Areas"
class Room(models.Model):


    room_name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    
    room_class = models.CharField(
        max_length=50,  # shortened max_length to fit choices safely
        choices=RoomClass.choices,
        default=RoomClass.DESKS,
    )

    def __str__(self):
        return f"{self.room_name} ({self.get_room_class_display()})"


class Booking(models.Model):
    # Link the booking to a specific room
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="bookings")
    booked_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    
    start_time = models.DateTimeField(blank=True, null=True)
    end_time = models.DateTimeField(blank=True, null=True)

    @property
    def is_active(self):
        """Returns True if the booking has a user assigned."""
        return self.booked_by is not None

    def __str__(self):
        if self.booked_by:
            return f"{self.room.room_name} - Booked by {self.booked_by.username}"
        return f"{self.room.room_name} - Available / Unassigned"




from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class PassType(models.TextChoices):
    NONE = "NONE", "No Active Pass"
    DAY = "DAY", "Day Pass (1 Day)"
    MONTH = "MONTH", "Month Pass (30 Days)"
    SIX_MONTHS = "SIX_MONTHS", "6-Month Pass (180 Days)"


class UserProfile(models.Model):
    PASS_DURATIONS = {
        PassType.NONE: timedelta(days=0),
        PassType.DAY: timedelta(days=1),
        PassType.MONTH: timedelta(days=30),
        PassType.SIX_MONTHS: timedelta(days=180),
    }

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        blank=True,
        null=True,
    )
    pass_type = models.CharField(
        max_length=20,
        choices=PassType.choices,
        default=PassType.NONE,
    )
    pass_started_at = models.DateTimeField(null=True, blank=True)
    pass_expires_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        duration = self.PASS_DURATIONS.get(self.pass_type)

        if self.pass_type == PassType.NONE:
            self.pass_started_at = None
            self.pass_expires_at = None
        else:
            if not self.pass_started_at:
                self.pass_started_at = timezone.now()

            self.pass_expires_at = self.pass_started_at + duration

        super().save(*args, **kwargs)

    @property
    def days_remaining(self):
        if self.pass_expires_at != None:
            return (self.pass_expires_at - timezone.now()).days
        return None

    def __str__(self):
        username = self.user.username if self.user else "No User"
        return f"{username} - {self.get_pass_type_display()}"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)