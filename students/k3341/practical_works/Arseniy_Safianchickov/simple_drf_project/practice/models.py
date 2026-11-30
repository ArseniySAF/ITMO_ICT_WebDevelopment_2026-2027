from django.db import models


class Car(models.Model):
    plate = models.CharField(max_length=15, unique=True)
    brand = models.CharField(max_length=20)
    model = models.CharField(max_length=20)
    color = models.CharField(max_length=30, blank=True)


class Owner(models.Model):
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    birth_date = models.DateField(null=True, blank=True)
    cars = models.ManyToManyField(Car, through="Ownership", related_name="owners")


class DriverLicense(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name="licenses")
    number = models.CharField(max_length=10, unique=True)
    category = models.CharField(max_length=10)
    issued_on = models.DateField()


class Ownership(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name="ownerships")
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="ownerships")
    starts_on = models.DateField()
    ends_on = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "car", "starts_on"], name="ownership_start_unique"),
        ]


class Profession(models.Model):
    title = models.CharField(max_length=120, unique=True)
    description = models.TextField()


class Skill(models.Model):
    title = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["id"]


class Warrior(models.Model):
    race = models.CharField(max_length=1, choices=[("s", "student"), ("d", "developer"), ("t", "teamlead")])
    name = models.CharField(max_length=120)
    level = models.PositiveIntegerField(default=0)
    profession = models.ForeignKey(
        Profession, on_delete=models.SET_NULL, null=True, blank=True, related_name="warriors"
    )
    skills = models.ManyToManyField(Skill, through="SkillOfWarrior", related_name="warriors")

    class Meta:
        ordering = ["id"]


class SkillOfWarrior(models.Model):
    warrior = models.ForeignKey(Warrior, on_delete=models.CASCADE, related_name="skill_entries")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="warrior_entries")
    level = models.PositiveIntegerField()

    class Meta:
        ordering = ["skill_id"]
        constraints = [
            models.UniqueConstraint(fields=["warrior", "skill"], name="warrior_skill_unique"),
        ]
