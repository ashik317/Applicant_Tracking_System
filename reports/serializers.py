from rest_framework import serializers


class OverviewSerializer(serializers.Serializer):
    applications = serializers.IntegerField()
    applications_by_status = serializers.DictField(child=serializers.IntegerField())
    applications_by_source = serializers.DictField(child=serializers.IntegerField())
    average_days_to_hire = serializers.FloatField(allow_null=True)
    jobs_by_status = serializers.DictField(child=serializers.IntegerField())
    upcoming_interviews = serializers.IntegerField()


class FunnelStageSerializer(serializers.Serializer):
    alias = serializers.UUIDField()
    name = serializers.CharField()
    stage_type = serializers.CharField()
    current = serializers.IntegerField(help_text="Active or hired applications in this stage now.")
    reached = serializers.IntegerField(help_text="Applications that were ever in this stage.")
    dropped = serializers.IntegerField(help_text="Rejected or withdrawn while in this stage.")


class JobFunnelSerializer(serializers.Serializer):
    job = serializers.UUIDField()
    title = serializers.CharField()
    applications = serializers.IntegerField()
    stages = FunnelStageSerializer(many=True)
