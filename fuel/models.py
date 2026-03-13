from django.db import models

class FuelStation(models.Model):
    opis_truckstop_id = models.IntegerField(db_index=True)
    truckstop_name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=255)
    state = models.CharField(max_length=2, db_index=True)
    rack_id = models.IntegerField(db_index=True)
    retail_price = models.DecimalField(max_digits=7, decimal_places=4, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["state", "retail_price"]),
        ]

    def __str__(self) -> str:
        return f"{self.truckstop_name} ({self.city}, {self.state}) - {self.retail_price}"


class GeocodeCache(models.Model):
    """
    Stores responses from external geocoding APIs so repeated requests are fast
    and we avoid excessive external API calls.
    """

    key = models.CharField(max_length=512, unique=True, db_index=True)
    response_json = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.key
