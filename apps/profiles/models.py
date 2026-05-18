from django.db import models
from django.conf import settings


class FitnessPhase(models.TextChoices):
    BULKING         = 'bulking',         'Bulking'
    CUTTING         = 'cutting',         'Cutting'
    RECOMPOSITION   = 'recomposition',   'Body Recomposition'
    MAINTENANCE     = 'maintenance',     'Maintenance'
    RECOVERY        = 'recovery',        'Recovery / Injury Healing'
    DELOAD          = 'deload',          'Deload Phase'


class ActivityLevel(models.TextChoices):
    SEDENTARY         = 'sedentary',         'Sedentary (little/no exercise)'
    LIGHTLY_ACTIVE    = 'lightly_active',    'Lightly Active (1-3 days/week)'
    MODERATELY_ACTIVE = 'moderately_active', 'Moderately Active (3-5 days/week)'
    VERY_ACTIVE       = 'very_active',       'Very Active (6-7 days/week)'
    ATHLETE           = 'athlete',           'Athlete (2x training/day)'


class DietaryPreference(models.TextChoices):
    NON_VEG     = 'non_veg',     'Non-Vegetarian'
    VEGETARIAN  = 'vegetarian',  'Vegetarian'
    PESCATARIAN = 'pescatarian', 'Pescatarian'
    NO_PREF     = 'no_pref',     'No Preference'


class Gender(models.TextChoices):
    MALE   = 'male',   'Male'
    FEMALE = 'female', 'Female'
    OTHER  = 'other',  'Other'


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    # Step 1 — Personal Info
    age      = models.PositiveSmallIntegerField()
    gender   = models.CharField(max_length=10, choices=Gender.choices)
    city     = models.CharField(max_length=100)

    # Step 2 — Body Metrics
    weight_kg         = models.FloatField(help_text='Weight in kilograms')
    height_cm         = models.FloatField(help_text='Height in centimetres')
    body_fat_percent  = models.FloatField(null=True, blank=True)
    bmi               = models.FloatField(editable=False, null=True)
    tdee              = models.FloatField(editable=False, null=True, help_text='Total Daily Energy Expenditure')

    # Step 3 — Medical Conditions (stored as list of strings)
    medical_conditions = models.JSONField(default=list, blank=True,
        help_text='e.g. ["diabetes", "hypertension"]')

    # Step 4 — Fitness Phase
    fitness_phase = models.CharField(max_length=20, choices=FitnessPhase.choices, default=FitnessPhase.MAINTENANCE)

    # Step 5 — Activity Level
    activity_level = models.CharField(max_length=20, choices=ActivityLevel.choices, default=ActivityLevel.MODERATELY_ACTIVE)

    # Step 6 — Dietary Preferences & Allergens
    dietary_preference = models.CharField(max_length=15, choices=DietaryPreference.choices, default=DietaryPreference.NO_PREF)
    allergens          = models.JSONField(default=list, blank=True,
        help_text='e.g. ["nuts", "dairy", "eggs"]')

    # Step 7 — Budget
    budget_pkr = models.PositiveIntegerField(help_text='Monthly food budget in PKR')

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profiles'

    def __str__(self):
        return f"Profile({self.user.email})"

    # ------------------------------------------------------------------ #
    # Computed fields                                                       #
    # ------------------------------------------------------------------ #
    def calculate_bmi(self):
        height_m = self.height_cm / 100
        return round(self.weight_kg / (height_m ** 2), 2)

    def calculate_tdee(self):
        """Mifflin-St Jeor BMR × activity multiplier."""
        if self.gender == Gender.MALE:
            bmr = 10 * self.weight_kg + 6.25 * self.height_cm - 5 * self.age + 5
        else:
            bmr = 10 * self.weight_kg + 6.25 * self.height_cm - 5 * self.age - 161

        multipliers = {
            ActivityLevel.SEDENTARY:         1.2,
            ActivityLevel.LIGHTLY_ACTIVE:    1.375,
            ActivityLevel.MODERATELY_ACTIVE: 1.55,
            ActivityLevel.VERY_ACTIVE:       1.725,
            ActivityLevel.ATHLETE:           1.9,
        }
        return round(bmr * multipliers.get(self.activity_level, 1.55))

    @property
    def daily_budget_pkr(self):
        """Per-day budget from monthly figure."""
        return round(self.budget_pkr / 30)

    @property
    def per_meal_budget_pkr(self):
        """Assume 3 meals per day."""
        return round(self.daily_budget_pkr / 3)

    def save(self, *args, **kwargs):
        self.bmi  = self.calculate_bmi()
        self.tdee = self.calculate_tdee()
        super().save(*args, **kwargs)


class PhaseHistory(models.Model):
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='phase_history')
    phase      = models.CharField(max_length=20, choices=FitnessPhase.choices)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at   = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table  = 'phase_history'
        ordering  = ['-started_at']
