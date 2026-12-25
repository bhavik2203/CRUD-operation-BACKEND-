from rest_framework import serializers
from .models import License


class LicenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = License
        fields = '__all__'
        read_only_fields = ['assigned_seats', 'created_by', 'updated_by',
                            'is_deleted', 'deleted_at', 'deleted_by']
        extra_kwargs = {'license_key': {'write_only': True}}

    def validate(self, data):
        purchase = data.get('purchase_date', getattr(self.instance, 'purchase_date', None))
        expiry = data.get('expiry_date', getattr(self.instance, 'expiry_date', None))
        if purchase and expiry and expiry < purchase:
            raise serializers.ValidationError(
                {'expiry_date': 'Expiry date cannot be earlier than purchase date.'})
        return data