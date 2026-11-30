from rest_framework import serializers

from .models import Profession, Skill, SkillOfWarrior, Warrior


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "title")


class ProfessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profession
        fields = ("id", "title", "description")


class KnownSkillSerializer(serializers.ModelSerializer):
    skill = SkillSerializer(read_only=True)

    class Meta:
        model = SkillOfWarrior
        fields = ("skill", "level")


class WarriorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warrior
        fields = ("id", "name", "race", "level")


class WarriorProfessionSerializer(WarriorSerializer):
    profession = ProfessionSerializer(read_only=True)

    class Meta(WarriorSerializer.Meta):
        fields = (*WarriorSerializer.Meta.fields, "profession")


class WarriorSkillsSerializer(WarriorSerializer):
    skills = KnownSkillSerializer(source="skill_entries", many=True, read_only=True)

    class Meta(WarriorSerializer.Meta):
        fields = (*WarriorSerializer.Meta.fields, "skills")


class WarriorDetailSerializer(WarriorProfessionSerializer):
    skills = KnownSkillSerializer(source="skill_entries", many=True, read_only=True)

    class Meta(WarriorProfessionSerializer.Meta):
        fields = (*WarriorProfessionSerializer.Meta.fields, "skills")


class SkillEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = SkillOfWarrior
        fields = ("skill", "level")


class WarriorEditSerializer(WarriorSerializer):
    skills = SkillEntrySerializer(source="skill_entries", many=True, required=False)

    class Meta(WarriorSerializer.Meta):
        fields = (*WarriorSerializer.Meta.fields, "profession", "skills")

    def validate_skills(self, entries):
        skill_ids = {entry["skill"].pk for entry in entries}
        if len(skill_ids) != len(entries):
            raise serializers.ValidationError("Умение можно указать только один раз.")
        return entries

    def update(self, instance, validated_data):
        entries = validated_data.pop("skill_entries", None)
        instance = super().update(instance, validated_data)
        if entries is not None:
            instance.skill_entries.all().delete()
            SkillOfWarrior.objects.bulk_create(
                SkillOfWarrior(warrior=instance, **entry) for entry in entries
            )
        return instance
